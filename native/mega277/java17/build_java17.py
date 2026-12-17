"""AliLauncher - created and maintained by AliHashemYT. 2.77: the Java pieces that popular mods still missed in the Java 17 games.

Measured with ../libraries/scan_mods.py on 120 popular 1.20.1 mods: java.beans as a whole, javax.sound.sampled, java.awt.Desktop and
font data, java.util.prefs, java.awt.datatransfer, java.lang.instrument, com.sun.management, com.sun.net.httpserver. The Java image of
these games stays as it is. Three jars go behind --patch-module (java.base, java.management, java.desktop), which the game's start
options already use for other classes, and jdk.httpserver.jar goes next to the other modules in runtime/launcher-modules.
Output: receipt artifacts/java17-libraries277.json. usage: python build_java17.py <folder with the extracted Java 17 image>"""
import re, shutil, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'image'), str(HERE.parents[1] / 'mega274/image'), str(HERE.parents[1] / 'launcher-v251')]
from common import ROOT, JDK, bind, output, report, run
import desktop25, desktop27
TREE = ROOT / '.deps/openjdk17-bsd'
SHARE = desktop25.SHARE
EXPORTS = {'java.base': ['java.lang.instrument'], 'java.management': ['com.sun.management'],
           'java.desktop': ['javax.sound.sampled.spi', 'javax.sound.midi', 'javax.sound.midi.spi', 'java.awt.datatransfer', 'java.util.prefs', 'java.beans.beancontext', 'java.awt.image.renderable']}
once = desktop27.once


def imaging(t):
    """The native picture filters are an option of this class; the Java ones take over."""
    t, n = re.subn(r'        PrivilegedAction<Boolean> doMlibInitialization =.*?useLib = AccessController\.doPrivileged\(doMlibInitialization\);', '        useLib = false;', t, flags=re.S); assert n == 1; return t


def jar(path, classes):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(q for q in Path(classes).rglob('*') if q.is_file()):
            info = zipfile.ZipInfo(p.relative_to(classes).as_posix(), (2026, 12, 17, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16; z.writestr(info, p.read_bytes())


def services_by_name(provides):
    """The sound classes look their helpers up as services; a patch cannot add services to a module, so here is the list itself."""
    cases = ''.join(f'            case "{s}" -> new Object[] {{{", ".join("new " + n + "()" for n in names)}}};\n' for s, names in sorted(provides.items()))
    return '''package com.sun.media.sound;
final class Helpers277 {
    @SuppressWarnings("unchecked")
    static <T> java.util.Iterator<T> of(Class<T> kind) {
        Object[] all = switch (kind.getName()) {
''' + cases + '''            default -> new Object[0];
        };
        return (java.util.Iterator<T>) (java.util.Iterator<?>) java.util.List.of(all).iterator();
    }
}
'''


def main():
    image = Path(sys.argv[1]).resolve(); out = output('java17-libraries277'); print(out, flush=True); steps = []; jars = {}

    def checked(label, command):
        row = run(command, out, label); steps.append(row); return row
    old = {p.relative_to(image / 'java.desktop').as_posix()[:-6] for p in (image / 'java.desktop').rglob('*.class')}
    put = lambda base, name, text: ((base / name).parent.mkdir(parents=True, exist_ok=True), (base / name).write_text(text, encoding='utf8'), base / name)[2]

    def build(module, src, files):
        classes = out / module / 'classes'; classes.mkdir(parents=True); listing = out / module / 'sources.txt'; listing.write_text('\n'.join('"' + p.as_posix() + '"' for p in files))
        checked('compile-' + module, [JDK / 'javac.exe', '-nowarn', '-proc:none', '-encoding', 'UTF-8', '--patch-module', f'{module}={src}', '-implicit:none', '-XDstringConcat=inline', '-d', classes, '@' + str(listing)])
        return classes

    # java.lang.instrument: the interfaces; there is no agent on the PS4
    root = TREE / 'src/java.instrument/share/classes'; src = out / 'java.base/src'
    files = [put(src, p.relative_to(root).as_posix(), p.read_text(encoding='utf8')) for p in sorted((root / 'java/lang/instrument').glob('*.java')) if p.name != 'package-info.java']
    jars['java.base'] = build('java.base', src, files)

    # com.sun.management with the PS4's own answers
    root = TREE / 'src/jdk.management/share/classes'; src = out / 'java.management/src'; inner = 'com/sun/management/internal/'
    files = [put(src, p.relative_to(root).as_posix(), p.read_text(encoding='utf8')) for p in sorted((root / 'com/sun/management').glob('*.java')) if p.name != 'package-info.java']
    files += [put(src, inner + n, (root / inner / n).read_text(encoding='utf8')) for n in ('VMOptionCompositeData.java', 'GcInfoCompositeData.java', 'GcInfoBuilder.java', 'GarbageCollectionNotifInfoCompositeData.java')]
    files.append(put(src, inner + 'PlatformMBeanProviderImpl.java', (HERE.parent / 'image/java/management/PlatformMBeanProviderImpl.java').read_text(encoding='utf8')))
    t = (TREE / 'src/java.management/share/classes/java/lang/management/ManagementFactory.java').read_text(encoding='utf8')
    t = once(t, 'all.add(new DefaultPlatformMBeanProvider());', 'all.add(new com.sun.management.internal.PlatformMBeanProviderImpl());\n                        all.add(new DefaultPlatformMBeanProvider());')
    files.append(put(src, 'java/lang/management/ManagementFactory.java', t)); jars['java.management'] = build('java.management', src, files)

    # java.desktop: only classes that the image does not have. ImageIO stays out: the game's image turns it off on purpose.
    src = out / 'java.desktop/src'; root = TREE / SHARE; names = set()
    for f in desktop25.FOLDERS:
        if 'imageio' not in f: names |= {p.relative_to(root).as_posix()[:-5] for p in (root / f).rglob('*.java') if p.name != 'package-info.java'}
    names |= {'java/awt/' + n for n in desktop25.AWT} | set(desktop25.INTERNAL); files = []
    # In the image, but calling the native AWT library when they start, so that no picture (BufferedImage) could ever be made:
    replaced = {n for n in names & old if n != 'java/awt/Color' and desktop25.patch(n + '.java', (root / (n + '.java')).read_text(encoding='utf8')) != (root / (n + '.java')).read_text(encoding='utf8')}
    print('replaced', sorted(replaced))
    for n in sorted(names - old | replaced):
        p = root / (n + '.java')
        if p.is_file(): files.append(put(src, n + '.java', imaging(p.read_text(encoding='utf8')) if n.endswith('/ImagingLib') else desktop25.patch(n + '.java', p.read_text(encoding='utf8'))))
    _, provides = desktop27.services(TREE, SHARE)
    for p in desktop27.sound(TREE, SHARE, src):
        if p.relative_to(src).as_posix()[:-5] in old: p.unlink(); continue
        if p.name == 'JSSecurityManager.java': p.write_text(once(p.read_text(encoding='utf8'), 'ServiceLoader.load(providerClass).iterator()', 'Helpers277.of(providerClass)'), encoding='utf8')
        files.append(p)
    files.append(put(src, 'com/sun/media/sound/Helpers277.java', services_by_name(provides)))
    jars['java.desktop'] = build('java.desktop', src, files)
    for n, p in desktop25.resources(TREE).items():
        if 'imageio' not in n and not (image / 'java.desktop' / n).exists(): d = jars['java.desktop'] / n; d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, d)
    # The compiler knows these packages as modules of their own; in the game they are packages of java.desktop.
    def joined(module, change):
        src = out / module / 'src'; files = []
        for system in ('share', 'unix'):
            root = TREE / 'src' / module / system / 'classes'
            for p in sorted(root.rglob('*.java')) if root.is_dir() else ():
                if p.name not in ('package-info.java', 'module-info.java'): files.append(put(src, p.relative_to(root).as_posix(), change(p.name, p.read_text(encoding='utf8'))))
        shutil.copytree(build(module, src, files), jars['java.desktop'], dirs_exist_ok=True)

    def transfer(name, t):
        if name != 'DataFlavorUtil.java': return t
        t, n = re.subn(r'ServiceLoader<DesktopDatatransferService> loader =.*?return new DefaultDesktopDatatransferService\(\);\s*\}', 'return new DefaultDesktopDatatransferService();', t, flags=re.S); assert n == 1; return t
    spec = {'re': re, 'desktop25': desktop25}; exec(re.search(r'^def preferences\(t\):.*?(?=^def main)', (HERE.parents[1] / 'mega274/image/build_image.py').read_text(encoding='utf8'), re.S | re.M).group(), spec)

    def prefs(name, t):
        if name == 'FileSystemPreferences.java': return spec['preferences'](t)
        if name != 'Preferences.java': return t
        t, n = re.subn(r'Iterator<PreferencesFactory> itr = ServiceLoader.*?throw sce;\s*\}\s*\}', '', t, flags=re.S); assert n == 1; return t
    joined('java.datatransfer', transfer); joined('java.prefs', prefs)
    for base in (TREE / 'src/java.datatransfer/share/classes', TREE / 'src/java.prefs/share/classes'):
        for p in base.rglob('*'):
            if p.is_file() and p.suffix not in ('.java', '.html'): d = jars['java.desktop'] / p.relative_to(base); d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, d)

    # com.sun.net.httpserver: a module of its own
    root = TREE / 'src/jdk.httpserver/share/classes'; classes = out / 'jdk.httpserver/classes'; classes.mkdir(parents=True)
    checked('compile-jdk.httpserver', [JDK / 'javac.exe', '--limit-modules', 'java.base,java.logging', '-nowarn', '-proc:none', '-encoding', 'UTF-8', '-XDstringConcat=inline', '-d', classes, *sorted(p for p in root.rglob('*.java') if p.name != 'package-info.java')])
    made = {}
    for module, classes in [*jars.items(), ('jdk.httpserver', classes)]:
        p = out / ('jdk.httpserver.jar' if module == 'jdk.httpserver' else module.replace('java.', '') + '277.jar'); jar(p, classes); made[module] = p
    doubled = {p.relative_to(jars['java.desktop']).as_posix()[:-6] for p in jars['java.desktop'].rglob('*.class')} & old; assert {n.split('$')[0] for n in doubled} == replaced, sorted(doubled)[:9]

    # On this PC: Java 17 without its own java.desktop and jdk.management, with the classes of the game's image and these jars.
    desktop = out / 'test-desktop'; shutil.copytree(image / 'java.desktop', desktop); (desktop / 'module-info.class').unlink(); shutil.copytree(jars['java.desktop'], desktop, dirs_exist_ok=True)
    test = out / 'test'; checked('compile-test', [JDK / 'javac.exe', '-d', test, HERE / 'Libraries17.java'])
    exports = [f'--add-exports={m}/{p}=ALL-UNNAMED' for m in ('java.base', 'java.management') for p in EXPORTS[m]]
    internal = [f'--add-exports=java.base/{p}=ALL-UNNAMED' for p in ('sun.security.action', 'sun.reflect.misc', 'sun.reflect.generics.reflectiveObjects', 'jdk.internal.access', 'jdk.internal.misc', 'jdk.internal.ref', 'sun.security.util', 'sun.util.logging', 'jdk.internal.util', 'sun.net.util')]
    row = checked('test', [JDK / 'java.exe', '--limit-modules=java.base,java.logging,java.xml,java.management,jdk.unsupported,jdk.zipfs', '-Djava.awt.headless=true',
                           *exports, *internal, '--patch-module', f'java.base={made["java.base"]}', '--patch-module', f'java.management={made["java.management"]}', '-Xbootclasspath/a:' + str(desktop), '-cp', f'{test};{made["jdk.httpserver"]}', 'Libraries17', out / 'prefs'])
    said = Path(row['log']['path']).read_text(encoding='utf8', errors='replace'); print(said); assert 'LIBRARIES17_OK' in said
    report('java17-libraries277.json', dict(jars={m: bind(p) for m, p in made.items()}, exports=EXPORTS, packagePaths={m: ('runtime/launcher-modules/' if m == 'jdk.httpserver' else 'runtime/ps4-libraries/') + p.name for m, p in made.items()},
                                            commands=steps, physicalTested=False)); print('JAVA17_LIBRARIES_BUILT')


if __name__ == '__main__': main()
