"""AliLauncher - created and maintained by AliHashemYT. 2.78: game-c2.bin (Minecraft on Java 17) with the memory fix of memory/, the launcher objects and the jar of
front/, and the Java libraries of java17/ in its start options. usage: python build_c2.py"""
import json, sys
from pathlib import Path
from older import once, recipe
sys.path[:0] = [str(Path(__file__).resolve().parent / 'memory')]
import objects, real_code_test
ROOT = Path(__file__).resolve().parents[2]
BASE, MANAGEMENT, DESKTOP = ('/app0/runtime/ps4-libraries/' + n for n in ('base', 'management', 'desktop'))
EXPORTS = json.loads((ROOT / 'artifacts/java17-libraries277.json').read_text(encoding='utf8'))['exports']


def options(t):
    """Folders, as the older replacements are. They come last in each list, so that those keep winning; 1.8.9 runs well with the
    three shape classes it has, so its java.desktop stays as it is."""
    t = t.replace('ps4-zipfile-pool-classes":"--patch-module', f'ps4-zipfile-pool-classes:{BASE}":"--patch-module')
    t = once(t, ':"--patch-module=java.base=/app0/runtime/ps4-process-compat-classes")', f':"--patch-module=java.base=/app0/runtime/ps4-process-compat-classes:{BASE}")')
    t = once(t, '"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes":', f'"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes:{DESKTOP}":')
    line = '        {const_cast<char*>("%s"),nullptr},\n'; old = line % '--module-path=/app0/runtime/launcher-modules'
    more = [f'--patch-module=java.management={MANAGEMENT}', *(f'--add-exports={m}/{p}=ALL-UNNAMED' for m, l in EXPORTS.items() for p in l)]
    t = once(t, old, old + ''.join(line % m for m in more)); return once(t, 'java.net.http,java.scripting"', 'java.net.http,java.scripting,jdk.httpserver"')


def bootstrap(link, out, steps):
    """The recorded source first gives the recorded code; then the same command compiles the new options."""
    old = next(a for a in link if Path(a).name == 'bootstrap.o'); folder = Path(old).parents[1]; source = folder / 'zero_bootstrap_gpu.cpp'
    base = r['load']('game-c2-271.json'); command = list(next(s['command'] for s in base['commands'] if Path(s['log']['path']).stem == 'compile-bootstrap'))
    (out / 'control').mkdir(); new = out / source.name; text = source.read_text(encoding='utf8'); new.write_text(options(text), encoding='utf8')
    for name, src in (('control/bootstrap.o', source), ('bootstrap.o', new)):
        command[command.index('-c') + 1], command[command.index('-o') + 1] = str(src), str(out / name); steps.append(r['run'](command, out, 'compile-' + name.replace('/', '-')[:-2]))
    code = lambda p: r['run']([r['LLVM'] / 'llvm-objdump.exe', '-s', '-j', '.text', p], out, 'text-' + Path(p).parent.name)['log']
    body = lambda p: Path(code(p)['path']).read_text().split('Contents', 1)[1]
    assert body(old) == body(out / 'control/bootstrap.o'), 'the toolchain makes another bootstrap.o now'
    r['swap'](link, old, out / 'bootstrap.o')
    fix = objects.build(out, lambda c, o, l: steps.append(r['run'](c, o, l)), r['LLVM'] / 'clang.exe', ROOT / '.deps/openorbis-0.5.4', ('mremap278',)); at = link.index(str(out / 'bootstrap.o')); link[at:at] = map(str, fix)


r = recipe('build_games.py', [("load('game-c2-273.json'), load('frontend274.json'), load('frontend271.json')", "load('game-c2-273.json'), load('frontend278.json'), load('frontend271.json')"), ("b'Version 2.74\\0'", "b'Version 2.78\\0'"),
    ("    driver(link, 'opengl'); left", "    bootstrap278(link, out, steps); driver(link, 'opengl'); left"),
    # Other button texts: the compiler makes other copies of the string helpers of the C++ library and keeps ali_title apart.
    ("    assert not a - b and", "    assert not a - b - {'__vm_wait'} and"), # an empty function next to the old mremap
    (r"|^\$|^\.L', n)", r"|^\$|^\.L|^_ZNSt3__1(4pair|pl)', n)"), ("'ali_notice', 'ali_qr', 'ALI_'", "'ali_notice', 'ali_qr', 'ali_title', 'ALI_'")])
r['bootstrap278'] = bootstrap


def main():
    out = r['output']('alilauncher-c2-278'); steps = []; row = r['java17'](out, steps); data = Path(row['executable']['path']).read_bytes()
    for need in (BASE, MANAGEMENT, DESKTOP, '--add-exports=java.management/com.sun.management=ALL-UNNAMED', 'java.scripting,jdk.httpserver'): assert need.encode() in data, need
    result = real_code_test.check(out, row['executable']['path']); print(*result); assert not result[0] and 'GOOD: 0 of 20' in result[1]
    row['recipe'] = r['bind'](__file__); row['commands278'] = steps; r['report']('game-c2-278.json', row); print('C2_278_BUILT')


if __name__ == '__main__': main()
