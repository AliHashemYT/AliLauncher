"""AliLauncher by AliHashemYT. Add the sampled-audio format types Minecraft 26.3's sound
engine uses (JOrbisAudioStream, SoundBuffer, Channel, OpenAlUtil) to the 2.56 desktop subset."""
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'minecraft-263'))
from common import ROOT, JDK, SOURCE, bind, output, report, run, verify_sources
from prepare_jlink_host import prepare


def main():
    verify_sources()
    old = json.loads((ROOT/'artifacts/java25-game-modules-v2.json').read_text())
    prev = json.loads((ROOT/'artifacts/desktop256.json').read_text())
    game = json.loads((ROOT/'artifacts/minecraft263-game256.json').read_text())
    shipped = game['preflight'][0]['file']  # the image actually packaged in 2.56
    assert bind(shipped['path']) == shipped and (prev['image']['bytes'],prev['image']['sha256']) == (shipped['bytes'],shipped['sha256'])
    prev = dict(prev, image=shipped)
    out = output('java25-game-modules257')
    steps = []

    def checked(label, command):
        row = run(command, out, label, 300)
        steps.append(row)
        if row['exitCode']:
            raise RuntimeError(row['log']['path'])
        return Path(row['log']['path']).read_text(encoding='utf8')

    jmods = out/'jmods'
    jmods.mkdir()
    for row in [old['baseJmod'], *[m['jmod'] for m in old['moduleRows'] if m['name']!='java.desktop']]:
        assert bind(row['path']) == row
        shutil.copyfile(row['path'], jmods/Path(row['path']).name)
    src = SOURCE/'src/java.desktop/share/classes'
    packages = {
        'java.beans': ['PropertyChangeEvent','PropertyChangeListener','PropertyChangeListenerProxy',
                       'ChangeListenerMap','IndexedPropertyChangeEvent','PropertyChangeSupport','Transient'],
        'java.awt.font': ['TextAttribute','NumericShaper','JavaAWTFontAccessImpl'],
        'javax.sound.sampled': ['AudioFormat'],
    }
    descriptor = out/'module-info.java'
    descriptor.write_text('module java.desktop { exports java.beans; exports java.awt.font; exports javax.sound.sampled; }\n')
    sources = [src/pkg.replace('.','/')/(name+'.java') for pkg,names in packages.items() for name in names]
    # AudioFormat only reads the compile-time constant AudioSystem.NOT_SPECIFIED (-1), which javac
    # inlines. Compile against a one-constant stub; the stub's class file is never packaged.
    real = (src/'javax/sound/sampled/AudioSystem.java').read_text(encoding='utf8')
    assert 'public static final int NOT_SPECIFIED = -1;' in real
    stub_dir = out/'compile-only-stub/javax/sound/sampled'
    stub_dir.mkdir(parents=True)
    stub = stub_dir/'AudioSystem.java'
    stub.write_text('package javax.sound.sampled;\npublic class AudioSystem { public static final int NOT_SPECIFIED = -1; }\n')
    classes = out/'classes'
    checked('compile-target-desktop',[JDK/'javac.exe','--system','none','--module-path',jmods,
            '-source','25','-target','25','-encoding','UTF-8','-d',classes,descriptor,*sources,stub])
    (classes/'javax/sound/sampled/AudioSystem.class').unlink()
    for f in (classes/'javax/sound/sampled').glob('*.class'):
        listing = checked('inspect-'+f.stem,[JDK/'javap.exe','-c','-p',f])
        assert 'AudioSystem' not in listing, f  # no instruction may reach the absent class
    legal = Path(old['outputDirectory'])/'legal'
    checked('pack-desktop',[JDK/'jmod.exe','create','--class-path',classes,'--target-platform','bsd-amd64',
            '--legal-notices',legal,'--date','2026-11-02T00:00:00Z',jmods/'java.desktop.jmod'])
    patch = prepare(out,checked)
    image = out/'image'
    checked('link-target-image',[JDK/'jlink.exe','-J--patch-module=java.base='+str(patch),'--module-path',jmods,
            '--add-modules',','.join(old['modules']),'--output',image,'--endian','little','--disable-plugin',
            'generate-jli-classes','--no-man-pages','--no-header-files'])
    modules = image/'lib/modules'
    checked('verify-image',[JDK/'jimage.exe','verify',modules])
    def entries(file,label):
        return {l.strip() for l in checked(label,[JDK/'jimage.exe','list',file]).splitlines() if l.strip() and not l.startswith("jimage:")}
    extracted = out/'extracted'
    checked('extract-target-desktop',[JDK/'jimage.exe','extract','--dir',extracted,'--include','glob:/java.desktop/**',modules])
    for f in classes.rglob('*.class'):
        if f.name == 'module-info.class': continue
        assert (extracted/'java.desktop'/f.relative_to(classes)).read_bytes() == f.read_bytes()
    before = entries(prev['image']['path'],'baseline-entries')
    after = entries(modules,'new-entries')
    assert before <= after, sorted(before-after)[:20]
    added = sorted(after-before)
    assert {a.strip() for a in added if a.endswith('.class')} >= {'javax/sound/sampled/AudioFormat.class','javax/sound/sampled/AudioFormat$Encoding.class'}, added
    # Every class 2.56 shipped in java.desktop must be byte-identical (no silent drift).
    old_extract = out/'extracted256'
    checked('extract-256-desktop',[JDK/'jimage.exe','extract','--dir',old_extract,'--include','glob:/java.desktop/**',prev['image']['path']])
    for f in (old_extract/'java.desktop').rglob('*.class'):
        if f.name == 'module-info.class': continue
        assert (extracted/'java.desktop'/f.relative_to(old_extract/'java.desktop')).read_bytes() == f.read_bytes(), f
    cp = os.pathsep.join(r['file']['path'] for r in game['preflight'] if r['target'].endswith('.jar') and r['target'].startswith('/data/'))
    test = out/'test'
    for name in ('SoundFormatTest','MenuTextTest'):
        checked('compile-'+name,[JDK/'javac.exe','-cp',cp,'-d',test,HERE/(name+'.java')])
        checked('run-real-client-'+name,[JDK/'java.exe','-Xverify:all','--patch-module','java.desktop='+str(classes),
                '-cp',str(test)+os.pathsep+cp,name,str(classes)])
    report('desktop257.json',dict(image=bind(modules),base=prev['image'],added=added,
           sources=[bind(f) for f in sources],commands=steps,physicalTested=False))


if __name__ == '__main__':
    main()
