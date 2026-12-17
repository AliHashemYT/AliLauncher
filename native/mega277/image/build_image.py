"""AliLauncher - created and maintained by AliHashemYT. 2.77: the Java 25 image of 2.75 with the pieces that popular mods still missed.

New modules, plain Java only: jdk.management (Iris stopped in AdvancedShadowCullingFrustum without it, as soon as it drew shadows),
java.instrument and java.xml.crypto; in java.desktop the sound API and java.awt.Desktop. jdk.jfr stays out on purpose: Minecraft
switches its JFR profiler on when that module exists, and it needs native code.
Output: receipt artifacts/desktop277.json. usage: python build_image.py"""
import io, json, re, shutil, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'mega274/image'), str(HERE.parents[1] / 'minecraft-263')]
from common import ROOT, JDK, SOURCE, bind, output, report, run, verify_sources
from prepare_jlink_host import prepare
import desktop25, desktop27, importlib.util
spec = importlib.util.spec_from_file_location('image275', HERE.parents[1] / 'mega275/image/build_image.py'); image275 = importlib.util.module_from_spec(spec); spec.loader.exec_module(image275)
MAP = image275.MAP
PURE = ['java.instrument', 'java.xml.crypto', 'jdk.management']
FLAGS = ['-source', '25', '-target', '25', '-encoding', 'UTF-8', '-proc:none', '-nowarn']


def main():
    verify_sources()
    prev = json.loads((ROOT / 'artifacts/desktop275.json').read_text()); assert bind(prev['image']['path']) == prev['image']
    old = Path(prev['outputDirectory']); out = output('java25-game-modules277'); print(out, flush=True); steps = []

    def checked(label, command, code=0):
        row = run(command, out, label, 600); steps.append(row); text = Path(row['log']['path']).read_text(encoding='utf8', errors='replace')
        assert row['exitCode'] == code, (label, row['exitCode'], text[-1500:]); return text
    read = lambda t: {p.relative_to(t).as_posix(): p.read_bytes() for p in Path(t).rglob('*') if p.is_file()}
    modules = next(l for l in Path(prev['release']['path']).read_text().splitlines() if l.startswith('MODULES=')).split('"')[1].split() + PURE
    jmods = out / 'jmods'; jmods.mkdir()
    for p in sorted((old / 'jmods').glob('*.jmod')):
        if p.name != 'java.desktop.jmod': shutil.copyfile(p, jmods / p.name)
    legal = Path(json.loads((ROOT / 'artifacts/java25-game-modules-v2.json').read_text())['outputDirectory']) / 'legal'

    def pack(name, classes):
        checked('pack-' + name, [JDK / 'jmod.exe', 'create', '--class-path', classes, '--target-platform', 'bsd-amd64', '--legal-notices', legal, '--date', '2026-12-17T00:00:00Z', jmods / (name + '.jmod')])

    for name in PURE:
        work, classes = out / name / 'src', out / name / 'classes'; classes.mkdir(parents=True); files = []; root = SOURCE / 'src' / name / 'share/classes'
        for p in sorted(root.rglob('*')):
            if not p.is_file() or p.name == 'package-info.java' or 'snippet-files' in p.parts or 'doc-files' in p.parts or p.suffix == '.html': continue
            # The provider of the PS4 takes the place of everything in jdk.management that calls native code.
            if name == 'jdk.management' and 'internal' in p.parts and p.name not in ('VMOptionCompositeData.java', 'GcInfoCompositeData.java', 'GarbageCollectionNotifInfoCompositeData.java'): continue
            dest = (work if p.suffix == '.java' else classes) / p.relative_to(root); dest.parent.mkdir(parents=True, exist_ok=True)
            t = p.read_text(encoding='utf8') if p.suffix == '.java' else None
            if p.name == 'GcInfoCompositeData.java':  # its builder asks the VM; here a GcInfo only comes from a notification
                shutil.copyfile(root / 'com/sun/management/internal/GcInfoBuilder.java', dest.with_name('GcInfoBuilder.java')); files.append(dest.with_name('GcInfoBuilder.java'))
            shutil.copyfile(p, dest)
            if p.suffix == '.java': files.append(dest)
        if name == 'jdk.management':
            p = work / 'com/sun/management/internal/PlatformMBeanProviderImpl.java'; shutil.copyfile(HERE / 'java/management/PlatformMBeanProviderImpl.java', p); files.append(p)
        listing = out / name / 'sources.txt'; listing.write_text('\n'.join('"' + p.as_posix() + '"' for p in files))
        checked('compile-' + name, [JDK / 'javac.exe', '--system', 'none', '--module-path', jmods, *FLAGS, '-d', classes, '@' + str(listing)]); pack(name, classes)

    # java.desktop: the classes of 2.74 stay as they are, byte for byte; sound and Desktop are added.
    src, classes = out / 'java.desktop/src', out / 'java.desktop/classes'; shutil.copytree(Path(prev['extracted']) / 'java.desktop', classes); (classes / 'module-info.class').unlink(); before = read(classes)
    files = desktop27.sound(SOURCE, desktop25.SHARE, src); made = out / 'java.desktop/made'; made.mkdir()
    listing = out / 'java.desktop/sources.txt'; listing.write_text('\n'.join('"' + p.as_posix() + '"' for p in files))
    checked('compile-java.desktop', [JDK / 'javac.exe', *FLAGS, '--patch-module', 'java.desktop=' + str(src), '-implicit:none', '-XDstringConcat=inline', '-d', made, '@' + str(listing)])
    for n, b in read(made).items():
        q = classes / n
        if not q.exists(): q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(b)
        else: assert n.startswith('javax/sound/sampled/AudioFormat'), n
    assert {n: b for n, b in read(classes).items() if n in before} == before
    uses, provides = desktop27.services(SOURCE, desktop25.SHARE); text = (HERE.parents[1] / 'mega274/image/build_image.py').read_text(encoding='utf8')
    imageio = re.findall(r'uses (javax\.imageio\.spi\.\w+);', text); assert len(imageio) == 5
    descriptor = out / 'module-info.java'
    descriptor.write_text('module java.desktop { requires java.prefs; requires transitive java.datatransfer; requires transitive java.xml; ' + ' '.join(f'exports {p};' for p in desktop27.PACKAGES) +
                          ' '.join(f' uses {s};' for s in [*imageio, *uses]) + ' '.join(f' provides {s} with {", ".join(n)};' for s, n in provides.items()) + ' }\n')
    checked('compile-descriptor', [JDK / 'javac.exe', '--system', 'none', '--module-path', jmods, *FLAGS, '--patch-module', 'java.desktop=' + str(classes), '-d', classes, descriptor]); pack('java.desktop', classes)

    # The list of system modules again (2.75), and the proof that Java starts with it.
    boot, platform = image275.wanted(modules); quoted = lambda l: ', '.join('"' + m + '"' for m in l); t = (SOURCE / 'src/java.base/share/classes' / (MAP + '.java')).read_text(encoding='utf8')
    for mark, names in (('"@@BOOT_MODULE_NAMES@@"', boot), ('"@@PLATFORM_MODULE_NAMES@@"', platform)): assert t.count(mark) == 1, mark; t = t.replace(mark, quoted(names))
    p = out / 'src' / (MAP + '.java'); p.parent.mkdir(parents=True); p.write_text(t, encoding='utf8'); lists = out / 'lists'
    checked('compile-module-list', [JDK / 'javac.exe', '-source', '25', '-target', '25', '-nowarn', '-XDstringConcat=inline', '--patch-module', 'java.base=' + str(out / 'src'), '-d', lists, p])
    base = jmods / 'java.base.jmod'; data = base.read_bytes(); assert data[:2] == b'JM'; buffer = io.BytesIO(); left = {'classes/' + n: b for n, b in read(lists).items()}
    with zipfile.ZipFile(io.BytesIO(data[4:])) as a, zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as z:
        assert set(left) == {n for n in a.namelist() if n.startswith('classes/' + MAP)}
        for info in a.infolist(): body = left.get(info.filename) or a.read(info.filename); z.writestr(info, body)
    base.chmod(0o666); base.write_bytes(data[:4] + buffer.getvalue())
    patch = prepare(out, checked); image = out / 'image'
    checked('link-target-image', [JDK / 'jlink.exe', '-J--patch-module=java.base=' + str(patch), '--module-path', jmods, '--add-modules', ','.join(modules),
                                  '--output', image, '--endian', 'little', '--disable-plugin', 'generate-jli-classes', '--no-man-pages', '--no-header-files'])
    file = image / 'lib/modules'; checked('verify-image', [JDK / 'jimage.exe', 'verify', file]); new = out / 'extracted-new'; checked('extract-new', [JDK / 'jimage.exe', 'extract', '--dir', new, file])
    a, b = read(prev['extracted']), read(new); changed = sorted(n for n in a if a[n] != b.get(n)); added = sorted(set(b) - set(a)); print('changed', changed, 'added', len(added), 'bytes', file.stat().st_size)
    assert not set(a) - set(b) and all(n.startswith(('java.base/jdk/internal/module/', 'java.desktop/module-info')) for n in changed), changed
    assert all(n.startswith(('java.base/jdk/internal/module/SystemModules', 'java.desktop/javax/sound/', 'java.desktop/com/sun/media/sound/', 'java.desktop/java/awt/Desktop', *(m + '/' for m in PURE))) for n in added), added[:20]
    linked = out / 'linked'
    for p in (new / 'java.base/jdk/internal/module').glob('ModuleLoaderMap*.class'): d = linked / 'jdk/internal/module' / p.name; d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, d)

    # On this PC: the classes of the PS4 in place of the PC's own. Sound providers are found through META-INF/services there.
    desktop = out / 'test-desktop'; shutil.copytree(new / 'java.desktop', desktop); (desktop / 'module-info.class').unlink()
    for s, n in provides.items(): q = desktop / 'META-INF/services' / s; q.parent.mkdir(parents=True, exist_ok=True); q.write_text('\n'.join(n) + '\n')
    exports = re.findall(r'^qualified exports (\S+) to (.*)$', checked('describe-java.base', [JDK / 'java.exe', '--describe-module', 'java.base']), re.M)
    common = [JDK / 'java.exe', '--patch-module=java.base=' + str(linked), *(f'--patch-module={m}={new / m}' for m in ('jdk.management', 'java.prefs')), '--limit-modules=' + ','.join(m for m in modules if m != 'java.desktop'),
              '-Xbootclasspath/a:' + str(desktop), *(f'--add-exports=java.base/{p}=ALL-UNNAMED' for p, to in exports if 'java.desktop' in to.split())]
    checked('compile-test', [JDK / 'javac.exe', '-d', out / 'test', HERE / 'Libraries277.java', HERE.parents[1] / 'mega274/image/Libraries.java'])
    for name in ('Libraries277', 'Libraries'):
        said = checked('test-' + name, [*common, '-cp', out / 'test', name, out / 'test']); print(said); assert ('LIBRARIES277_OK' if '277' in name else 'LIBRARIES_OK') in said
    side = sorted(p.relative_to(image).as_posix() for p in image.rglob('*') if p.is_file() and 'legal' not in p.parts); assert side == prev['side'], set(side) ^ set(prev['side'])
    report('desktop277.json', dict(image=bind(file), release=bind(image / 'release'), base=prev['image'], changed=changed, added=added, side=side, extracted=str(new), outputDirectory=str(out), testDesktop=str(desktop),
                                   commands=steps, physicalTested=False)); print('IMAGE277_BUILT')


if __name__ == '__main__': main()
