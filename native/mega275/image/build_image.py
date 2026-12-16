"""AliLauncher - created and maintained by AliHashemYT. 2.75: the Java 25 image of 2.74 with a complete list of system modules.

2.74 never started 26.4 or 26.3 on the PS4 (run 2901879514): "Class loader (instance of): 'app' tried to define prohibited
package name: java.util.prefs". java.base holds a fixed list of the modules that belong to the boot and platform class loaders
(ModuleLoaderMap, filled when Java is built); every other module goes to the 'app' loader, which must not define java.*.
The list was that of the 15 modules of 2.42. Here it is made from the modules that are in the image, and boot_test() starts Java
on the PC with the list of an image: the 2.74 one must fail with the PS4's message, the new one must start.
Output: receipt artifacts/desktop275.json. usage: python build_image.py"""
import io, json, re, shutil, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'minecraft-263')]
from common import ROOT, JDK, SOURCE, bind, output, report, run, verify_sources
from prepare_jlink_host import prepare
MAP = 'jdk/internal/module/ModuleLoaderMap'


def wanted(modules):
    """The lists of OpenJDK itself (make/conf/module-loader-map.conf), cut down to the modules of this image."""
    text = (SOURCE / 'make/conf/module-loader-map.conf').read_text(encoding='utf8'); names = lambda key: re.search(r'^' + key + r'= \\\n((?:.*\\\n)*)', text, re.M)[1].replace('\\', ' ').split()
    boot, platform = ([m for m in names(k) if m in modules] for k in ('BOOT_MODULES', 'PLATFORM_MODULES'))
    left = sorted(set(modules) - set(boot) - set(platform)); assert not [m for m in left if m.startswith('java.') and m != 'java.compiler'], left
    if 'java.compiler' in left: platform.append('java.compiler'); left.remove('java.compiler')  # OpenJDK leaves it to 'app'; nothing depends on that
    assert not set(boot) & set(platform) and not left, left
    return boot, platform


def main():
    verify_sources()
    prev = json.loads((ROOT / 'artifacts/desktop274.json').read_text()); assert bind(prev['image']['path']) == prev['image']
    old = Path(prev['outputDirectory']); out = output('java25-game-modules275'); print(out, flush=True); steps = []

    def checked(label, command, code=0):
        row = run(command, out, label, 600); steps.append(row); text = Path(row['log']['path']).read_text(encoding='utf8')
        assert row['exitCode'] == code, (label, row['exitCode'], text[-800:]); return text
    modules = next(l for l in Path(prev['release']['path']).read_text().splitlines() if l.startswith('MODULES=')).split('"')[1].split()
    boot, platform = wanted(modules); print('boot', boot, 'platform', platform)
    quoted = lambda l: ', '.join('"' + m + '"' for m in l)
    t = (SOURCE / 'src/java.base/share/classes' / (MAP + '.java')).read_text(encoding='utf8')
    for mark, names in (('"@@BOOT_MODULE_NAMES@@"', boot), ('"@@PLATFORM_MODULE_NAMES@@"', platform)): assert t.count(mark) == 1, mark; t = t.replace(mark, quoted(names))
    src = out / 'src' / (MAP + '.java'); src.parent.mkdir(parents=True); src.write_text(t, encoding='utf8'); classes = out / 'classes'
    checked('compile-module-list', [JDK / 'javac.exe', '-source', '25', '-target', '25', '-nowarn', '-XDstringConcat=inline', '--patch-module', 'java.base=' + str(out / 'src'), '-d', classes, src])
    made = {p.relative_to(classes).as_posix(): p.read_bytes() for p in classes.rglob('*.class')}; assert made and all(n.startswith(MAP) for n in made), list(made)

    def boot_test(label, folder, code):
        (out / 'Hello.java').write_text('public class Hello { public static void main(String[] a) throws Exception { for (Module m : ModuleLayer.boot().modules()) { ClassLoader c = m.getClassLoader(); System.out.println("MODULE " + m.getName() + " " + (c == null ? "boot" : c.getClass().getSimpleName())); }'
                                        ' Class.forName("java.util.prefs.Preferences"); Class.forName("javax.sql.rowset.RowSetProvider"); System.out.println("BOOT_OK"); } }', encoding='utf8')
        if not (out / 'Hello.class').exists(): checked('compile-hello', [JDK / 'javac.exe', '-d', out, out / 'Hello.java'])
        return checked(label, [JDK / 'java.exe', '--patch-module=java.base=' + str(folder), '--limit-modules=' + ','.join(modules), '--add-modules=' + ','.join(modules), '-cp', out, 'Hello'], code)
    shipped = out / 'shipped'
    for p in (Path(prev['extracted']) / 'java.base/jdk/internal/module').glob('ModuleLoaderMap*.class'): d = shipped / 'jdk/internal/module' / p.name; d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, d)
    said = boot_test('boot-with-list-of-274', shipped, 1); assert "tried to define prohibited package name: java." in said, said; print('2.74 fails here too:', said.strip().splitlines()[-1])

    # The list goes into the java.base that jlink reads: a jmod is four bytes and a zip.
    jmods = out / 'jmods'; shutil.copytree(old / 'jmods', jmods); base = jmods / 'java.base.jmod'; data = base.read_bytes(); assert data[:2] == b'JM'
    buffer = io.BytesIO(); left = {'classes/' + n: b for n, b in made.items()}
    with zipfile.ZipFile(io.BytesIO(data[4:])) as a, zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as z:
        assert set(left) == {n for n in a.namelist() if n.startswith('classes/' + MAP)}
        for info in a.infolist(): body = left.get(info.filename) or a.read(info.filename); z.writestr(info, body)
    base.chmod(0o666); base.write_bytes(data[:4] + buffer.getvalue())
    patch = prepare(out, checked); image = out / 'image'
    checked('link-target-image', [JDK / 'jlink.exe', '-J--patch-module=java.base=' + str(patch), '--module-path', jmods, '--add-modules', ','.join(modules),
                                  '--output', image, '--endian', 'little', '--disable-plugin', 'generate-jli-classes', '--no-man-pages', '--no-header-files'])
    file = image / 'lib/modules'; checked('verify-image', [JDK / 'jimage.exe', 'verify', file]); new = out / 'extracted-new'; checked('extract-new', [JDK / 'jimage.exe', 'extract', '--dir', new, file])
    read = lambda t: {p.relative_to(t).as_posix(): p.read_bytes() for p in Path(t).rglob('*') if p.is_file()}
    a, b = read(prev['extracted']), read(new); changed = sorted(n for n in a if a[n] != b.get(n)); print('changed', changed, 'bytes', file.stat().st_size)
    assert set(a) == set(b) and changed and all(n.startswith('java.base/' + MAP) for n in changed), (sorted(set(a) ^ set(b))[:9], changed)
    linked = out / 'linked'
    for p in (new / 'java.base/jdk/internal/module').glob('ModuleLoaderMap*.class'): d = linked / 'jdk/internal/module' / p.name; d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, d)
    said = boot_test('boot-with-new-list', linked, 0); assert 'BOOT_OK' in said
    where = dict(l.split()[1:] for l in said.splitlines() if l.startswith('MODULE ')); assert set(where) == set(modules), set(where) ^ set(modules)
    assert all(where[m] == 'boot' for m in boot) and all(where[m] == 'PlatformClassLoader' for m in platform), where; print('new list: Java starts,', len(where), 'modules')
    # Every class of the image lies where the loader of its module may define it.
    assert not [m for m in modules if m not in boot + platform]
    side = sorted(p.relative_to(image).as_posix() for p in image.rglob('*') if p.is_file() and 'legal' not in p.parts); assert side == prev['side']
    report('desktop275.json', dict(prev, image=bind(file), release=bind(image / 'release'), base=prev['image'], changed=changed, side=side, extracted=str(new), outputDirectory=str(out), commands=steps, physicalTested=False)); print('IMAGE275_BUILT')


if __name__ == '__main__': main()
