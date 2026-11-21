"""Build the Orbis desktop text subset from the pinned Java 25 source. AliLauncher by AliHashemYT."""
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
    game = json.loads((ROOT/'artifacts/minecraft263-game255.json').read_text())
    assert old['runtimeImage'] == game['preflight'][0]['file']
    out = output('java25-game-modules256')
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
    }
    descriptor = out/'module-info.java'
    descriptor.write_text('module java.desktop { exports java.beans; exports java.awt.font; }\n')
    sources = [src/pkg.replace('.','/')/(name+'.java') for pkg,names in packages.items() for name in names]
    classes = out/'classes'
    checked('compile-target-desktop',[JDK/'javac.exe','--system','none','--module-path',jmods,
            '-source','25','-target','25','-encoding','UTF-8','-d',classes,descriptor,*sources])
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
    for f in (classes/'java').rglob('*.class'):
        assert (extracted/'java.desktop'/f.relative_to(classes)).read_bytes() == f.read_bytes()
    before = entries(old['runtimeImage']['path'],'baseline-entries')
    after = entries(modules,'new-entries')
    assert before <= after
    for source in sources:
        assert source.relative_to(src).with_suffix('.class').as_posix() in after
    cp = os.pathsep.join(r['file']['path'] for r in game['preflight'] if r['target'].endswith('.jar') and r['target'].startswith('/data/'))
    test = out/'test'
    checked('compile-menu-test',[JDK/'javac.exe','-cp',cp,'-d',test,HERE/'MenuTextTest.java'])
    checked('run-real-client-menu-text',[JDK/'java.exe','-Xverify:all','--patch-module','java.desktop='+str(classes),
            '-cp',str(test)+os.pathsep+cp,'MenuTextTest',str(classes)])
    report('desktop256.json',dict(image=bind(modules),base=old['runtimeImage'],added=sorted(after-before),
           sources=[bind(f) for f in sources],commands=steps,physicalTested=False))


if __name__ == '__main__':
    main()
