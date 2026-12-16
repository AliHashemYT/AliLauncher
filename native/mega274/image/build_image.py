"""AliLauncher - created and maintained by AliHashemYT. 2.74: the Java 25 image with the libraries that mods missed.

New: pictures, shapes, fonts as data, java.beans and ImageIO (desktop25.py), java.prefs, java.datatransfer, java.sql.rowset,
jdk.dynalink, jdk.xml.dom, jdk.nio.mapmode, all from the OpenJDK 25 source of the rest. Classes of the 2.71 image outside java.desktop stay
byte-identical. The same classes replace the host's own java.desktop in a PC run that really uses them (Libraries.java).
Output: receipt artifacts/desktop274.json. usage: python build_image.py"""
import json, re, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'minecraft-263'), str(HERE)]
from common import ROOT, JDK, SOURCE, bind, output, report, run, verify_sources
from prepare_jlink_host import prepare
import desktop25
PURE = ('java.datatransfer', 'java.prefs', 'java.sql.rowset', 'jdk.dynalink', 'jdk.xml.dom', 'jdk.nio.mapmode')


def preferences(t):
    """File locks and permissions of the preferences came from a small C library: one program uses them here."""
    once = desktop25.once
    t = once(t, 'System.loadLibrary("prefs");', '')
    t = re.sub(r'private static native int\[\]\s*lockFile0\(([^)]*)\);', r'private static int[] lockFile0(\1) { return new int[] {1, 0}; }', t)
    t = once(t, 'private  static native int unlockFile0(int lockHandle);', 'private  static int unlockFile0(int lockHandle) { return 0; }')
    t = once(t, 'private static native int chmod(String fileName, int permission);', 'private static int chmod(String fileName, int permission) { return 0; }')
    assert not re.search(r'static native', t); return t


def main():
    verify_sources()
    prev = json.loads((ROOT / 'artifacts/desktop271.json').read_text()); assert bind(prev['image']['path']) == prev['image']
    old = Path(prev['outputDirectory']); out = output('java25-game-modules274'); print(out, flush=True); steps = []

    def checked(label, command):
        row = run(command, out, label, 600); steps.append(row)
        if row['exitCode']: raise RuntimeError(row['log']['path'])
        return Path(row['log']['path']).read_text(encoding='utf8')

    jmods = out / 'jmods'; jmods.mkdir(); trees = {}
    for p in sorted((old / 'jmods').glob('*.jmod')):
        if p.name != 'java.desktop.jmod': shutil.copyfile(p, jmods / p.name)
    legal = Path(json.loads((ROOT / 'artifacts/java25-game-modules-v2.json').read_text())['outputDirectory']) / 'legal'
    flags = ['-source', '25', '-target', '25', '-encoding', 'UTF-8', '-proc:none', '-nowarn']

    def pack(name, classes):
        checked('pack-' + name, [JDK / 'jmod.exe', 'create', '--class-path', classes, '--target-platform', 'bsd-amd64', '--legal-notices', legal, '--date', '2026-12-16T00:00:00Z', jmods / (name + '.jmod')])

    for name in PURE:
        work, classes = out / name / 'src', out / name / 'classes'; classes.mkdir(parents=True); files = []
        for kind in ('share', 'unix'):
            root = SOURCE / 'src' / name / kind / 'classes'
            for p in sorted(root.rglob('*')) if root.is_dir() else []:
                if not p.is_file() or p.name == 'package-info.java' or 'snippet-files' in p.parts or 'doc-files' in p.parts or p.suffix == '.html': continue
                dest = (work if p.suffix == '.java' else classes) / p.relative_to(root); dest.parent.mkdir(parents=True, exist_ok=True)
                if p.name == 'FileSystemPreferences.java': dest.write_text(preferences(p.read_text(encoding='utf8')), encoding='utf8')
                else: shutil.copyfile(p, dest)
                if p.suffix == '.java': files.append(dest)
        listing = out / name / 'sources.txt'; listing.write_text('\n'.join('"' + p.as_posix() + '"' for p in files))
        checked('compile-' + name, [JDK / 'javac.exe', '--system', 'none', '--module-path', jmods, *flags, '-d', classes, '@' + str(listing)]); pack(name, classes)

    # java.desktop compiles against the whole module of the host JDK, and only the chosen classes are kept.
    src, classes = out / 'java.desktop/src', out / 'java.desktop/classes'; files = desktop25.sources(SOURCE, src)
    sound = [p for p in (SOURCE / desktop25.SHARE / 'javax/sound/sampled').glob('AudioFormat*.java')]
    for p in sound: q = src / 'javax/sound/sampled' / p.name; q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, q); files.append(q)
    listing = out / 'java.desktop/sources.txt'; listing.write_text('\n'.join('"' + p.as_posix() + '"' for p in files))
    checked('compile-java.desktop', [JDK / 'javac.exe', *flags, '--patch-module', 'java.desktop=' + str(src), '-implicit:none', '-XDstringConcat=inline', '-d', classes, '@' + str(listing)])
    for name, p in desktop25.resources(SOURCE).items(): q = classes / name; q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, q)
    descriptor = out / 'module-info.java'
    descriptor.write_text('module java.desktop { requires java.prefs; requires transitive java.datatransfer; requires transitive java.xml; ' + ' '.join(f'exports {p};' for p in desktop25.PACKAGES) +
                          ' uses javax.imageio.spi.ImageReaderSpi; uses javax.imageio.spi.ImageWriterSpi; uses javax.imageio.spi.ImageInputStreamSpi; uses javax.imageio.spi.ImageOutputStreamSpi;'
                          ' uses javax.imageio.spi.ImageTranscoderSpi; }\n')
    checked('compile-descriptor', [JDK / 'javac.exe', '--system', 'none', '--module-path', jmods, *flags, '--patch-module', 'java.desktop=' + str(classes), '-d', classes, descriptor])
    before = {p.relative_to(old / 'desktop-classes').as_posix() for p in (old / 'desktop-classes').rglob('*.class')}
    now = {p.relative_to(classes).as_posix() for p in classes.rglob('*.class')}; assert before <= now, sorted(before - now)
    pack('java.desktop', classes)

    modules = [*json.loads((ROOT / 'artifacts/java25-game-modules-v2.json').read_text())['modules'], 'java.compiler', *PURE]
    # On this PC: java.desktop of the host is switched off, and exactly the classes of the PS4 take its place.
    exports = re.findall(r'^qualified exports (\S+) to (.*)$', checked('describe-java.base', [JDK / 'java.exe', '--describe-module', 'java.base']), re.M)
    checked('compile-test', [JDK / 'javac.exe', '-d', out / 'test', HERE / 'Libraries.java'])
    said = checked('test-libraries', [JDK / 'java.exe', '--limit-modules=' + ','.join(m for m in modules if m != 'java.desktop'), '-Xbootclasspath/a:' + str(classes),
                                      *(f'--patch-module={m}={out / m / "classes"}' for m in PURE), *(f'--add-exports=java.base/{p}=ALL-UNNAMED' for p, to in exports if 'java.desktop' in to.split()),
                                      '-cp', out / 'test', 'Libraries', out / 'test']); print(said); assert 'LIBRARIES_OK' in said

    patch = prepare(out, checked); image = out / 'image'
    checked('link-target-image', [JDK / 'jlink.exe', '-J--patch-module=java.base=' + str(patch), '--module-path', jmods, '--add-modules', ','.join(modules),
                                  '--output', image, '--endian', 'little', '--disable-plugin', 'generate-jli-classes', '--no-man-pages', '--no-header-files'])
    file = image / 'lib/modules'; checked('verify-image', [JDK / 'jimage.exe', 'verify', file])
    for label, path in (('old', prev['image']['path']), ('new', file)):
        trees[label] = out / ('extracted-' + label); checked('extract-' + label, [JDK / 'jimage.exe', 'extract', '--dir', trees[label], path])
    files = {k: {p.relative_to(t).as_posix(): p.read_bytes() for p in t.rglob('*') if p.is_file()} for k, t in trees.items()}
    lost = set(files['old']) - set(files['new']); added = sorted(set(files['new']) - set(files['old'])); assert not lost, sorted(lost)[:20]
    changed = sorted(n for n in files['old'] if files['old'][n] != files['new'][n]); print('changed', changed, 'added', len(added), 'bytes', file.stat().st_size)
    assert all(n.startswith(tuple(m + '/' for m in ('java.desktop', *PURE))) or n.startswith('java.base/jdk/internal/module/SystemModules') for n in added), [n for n in added if not n.startswith('java.desktop')][:20]
    assert all(n.startswith(('java.desktop/', 'java.base/jdk/internal/')) for n in changed), changed
    side = sorted(p.relative_to(image).as_posix() for p in image.rglob('*') if p.is_file() and 'legal' not in p.parts); print('side', side); assert side == prev['side'], set(side) ^ set(prev['side'])
    report('desktop274.json', dict(image=bind(file), release=bind(image / 'release'), base=prev['image'], added=added, changed=changed, side=side, extracted=str(trees['new']), outputDirectory=str(out),
                                   commands=steps, physicalTested=False)); print('IMAGE274_BUILT')


if __name__ == '__main__': main()
