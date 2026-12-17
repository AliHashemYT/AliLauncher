"""AliLauncher - created and maintained by AliHashemYT. 2.77: game25.bin and game263.bin.

- Both: the Java 25 image of image/ (management, instrument, crypto, sound, Desktop) and the native memory of memory/ (shader crash).
- game25.bin (26.4 and newer): Java sees the 6 processors of the PS4 again. 2.65 had that and 2.66 took it back after "unable to
  create native thread", which was the fault of two thread pools without a limit; 2.67 gave them one. Sodium builds chunks on two
  threads instead of one, Java's first compiler inlines more, and the heap has its full size from the start (it is reserved anyway).
usage: python build_java25.py"""
import importlib.util, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; NATIVE = HERE.parent
spec = importlib.util.spec_from_file_location('older275', NATIVE / 'mega275/older.py'); older = importlib.util.module_from_spec(spec); spec.loader.exec_module(older)
sys.path[:0] = [str(HERE / 'memory')]
import build_memory
FASTER = [('"-Xms256m"', '"-Xms1536m","-Xmn480m"'), ('"-XX:ActiveProcessorCount=4"', '"-XX:ActiveProcessorCount=6"'),
          ('"-XX:CompileThreshold=500"', '"-XX:CompileThreshold=500","-XX:C1MaxInlineSize=70","-XX:C1MaxInlineLevel=12","-XX:C1InlineStackLimit=10"')]


def change(folder, name):
    """Called by the recipe after it has copied the sources of the last build."""
    if name != 'game25': return
    p = Path(folder) / 'game_main.cpp'; t = p.read_text(encoding='utf8')
    for a, b in FASTER: t = older.once(t, a, b)
    p.write_text(t, encoding='utf8')


r = older.recipe('build_games.py', [("load('desktop274.json')", "load('desktop277.json')"), ("'v274-', base['buildId'])", "'v277-', base['buildId'])"), ("assert 'v274' in identity", "assert 'v277' in identity"),
                                    ("    driver(link, 'vulkan')\n", ''), ("    ident = once((before / 'java25_identity.h')", "    change277(out, name)\n    ident = once((before / 'java25_identity.h')"),
                                    ("name, ('orbis_stream', 'orbis_ib_', 'orbis_copy')); vm.linked", "name, ('ali277_', 'orbis', 'GLOBAL__N_1', 'mapOwned', 'mapOnce')); vm.linked")])
r['change277'] = change
bind, output, report, command, load, run, LLVM, ROOT = (r[n] for n in ('bind', 'output', 'report', 'command', 'load', 'run', 'LLVM', 'ROOT'))


def main():
    out = output('alilauncher-java25-277'); print(out, flush=True); (out / 'memory').mkdir(); steps = []
    objects = build_memory.build(out / 'memory', lambda c, o, l: steps.append(run(c, o, l)), LLVM / 'clang++.exe', ROOT / '.deps/openorbis-0.5.4')
    for name, receipt, labels in (('game25', 'game25-275.json', (('compile-game-main-25', 'game-main.o'), ('compile-game-graphics-25', 'game-graphics.o'))),
                                  ('game263', 'minecraft263-game275.json', (('compile-game-main', 'game-main.o'), ('compile-game-graphics', 'game-graphics.o')))):
        own = list(steps); link = command(load(receipt)['commands'], 'link-' + name); at = [i for i, a in enumerate(link) if a.endswith('liborbis-compat.a')]; assert len(at) == 1
        link[at[0]:at[0]] = map(str, objects)
        row = r['java25'](out, name, receipt, link, labels, own); row['recipe'] = bind(__file__); row['memory'] = [bind(o) for o in objects]
        data = Path(row['executable']['path']).read_bytes(); assert b'native-memory.log' in data
        if name == 'game25':
            for _, b in FASTER:
                for s in b.replace('"', '').split(','): assert s.encode() + b'\0' in data, s
            nm = run([LLVM / 'llvm-nm.exe', '--defined-only', row['executable']['path']], out / 'game25', 'final-symbols')
            contract = r['build_contract'].main(row, Path(nm['log']['path']), row['shadercScope']['path'], write=False)
            row['contract'] = dict(contractId=contract['contractId'], files=contract['files']); report('game25-contract277.json', contract)
        report(receipt.replace('275', '277'), row)
    print('JAVA25_277_BUILT')


if __name__ == '__main__': main()
