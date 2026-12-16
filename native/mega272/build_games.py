"""AliLauncher - created and maintained by AliHashemYT. 2.72: the three game programs, on top of the 2.71 ones.

Two PS4 crashes of 2.71 had one cause. Anonymous memory is a small pool on the PS4 and held everything of Java except the
game heap:
- 26.4 with Fabric (run 2855019026) reached world creation, then the third 64 MiB block of class memory did not fit;
- 1.20.1 with Fabric (run 1797435220850970) ran out while C2 compiled Blocks.<clinit> (40041 bytes). With
  -XX:-TieredCompilation HotSpot 17 skips its own limit for huge methods. 2.58 died on the same method.
So: blocks of class memory come from direct memory, where the game heap already is (anonymous memory stays the fallback), and
C2 no longer compiles static initialisers, which run once anyway. Everything else is linked as in 2.71.
usage: python build_games.py"""
from pathlib import Path
import json, re, shutil, subprocess, sys
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'native/launcher-v251'))
from common import LLVM, bind, output, report, run
V182 = ROOT / 'native/minecraft-c1-v182'
MIB = 1 << 20
# Class memory blocks, with the padding HotSpot adds when it asks again for an aligned block: 64 (+16) MiB on Java 25, 32 (+4)
# MiB on Java 17. The code cache (96 and 64 MiB) must stay outside: direct memory cannot be executable.
WINDOW = {'game25': (32, 96), 'game263': (32, 96), 'c2': (32, 64)}
load = lambda n: json.loads((ROOT / 'artifacts' / n).read_text(encoding='utf8'))


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)


def sources(folder):
    """The memory sources of 1.82 with the new routing."""
    heap = once((V182 / 'orbis_heap.cpp').read_text(encoding='utf8'), '    if(bytes<large)return ps4j_reserve(bytes);\n',
                '    // 2.72: class memory. Direct memory first, anonymous memory if that fails.\n'
                '    if(bytes>=size_t(ALI_CLASS_FROM_MIB)<<20&&bytes<size_t(ALI_CLASS_BELOW_MIB)<<20&&!ensure()){\n'
                '        int code=0;void* block=ps4java_direct_reserve(bytes,&code);if(block)return block;\n    }\n'
                '    if(bytes<large)return ps4j_reserve(bytes);\n')
    direct = once((V182 / 'direct_heap.cpp').read_text(encoding='utf8'), 'budget=2112ULL*1024ULL*1024ULL', 'budget=2496ULL*1024ULL*1024ULL')
    direct = once(direct, 'constexpr unsigned slots=8;', 'constexpr unsigned slots=16;')
    (folder / 'orbis_heap.cpp').write_text(heap, encoding='utf8'); (folder / 'direct_heap.cpp').write_text(direct, encoding='utf8')


def test(out, steps):
    """The routing of every size on the PC, with a stand-in for the PS4 kernel."""
    for name, (low, high) in WINDOW.items():
        exe = out / f'heap_test_{name}.exe'
        steps.append(run([LLVM / 'clang++.exe', '-std=c++17', '-O1', '-static', f'-DALI_CLASS_FROM_MIB={low}', f'-DALI_CLASS_BELOW_MIB={high}', '-I', HERE / 'test/stub', '-I', V182,
                          '-o', exe, HERE / 'test/heap_test.cpp', out / 'orbis_heap.cpp', out / 'direct_heap.cpp'], out, 'compile-heap-test-' + name))
        row = run([exe], out, 'heap-test-' + name); steps.append(row); assert 'HEAP272_PASSED' in Path(row['log']['path']).read_text()


def recorded(o):
    if isinstance(o, list) and o and all(isinstance(x, str) for x in o): yield o
    elif isinstance(o, (list, dict)):
        for x in (o if isinstance(o, list) else o.values()): yield from recorded(x)


def objects(out, name, steps):
    commands = list(recorded(load('java25-bootstrap-link-v1.json'))); made = {}
    for source in ('orbis_heap.cpp', 'direct_heap.cpp'):
        c = list(next(c for c in commands if '-c' in c and c[c.index('-c') + 1].endswith('minecraft-c1-v182\\' + source)))
        obj = out / name / source.replace('.cpp', '.o'); obj.parent.mkdir(exist_ok=True)
        c[c.index('-c') + 1], c[c.index('-o') + 1] = str(out / source), str(obj)
        low, high = WINDOW[name]; c[1:1] = ['-I', str(V182), f'-DALI_CLASS_FROM_MIB={low}', f'-DALI_CLASS_BELOW_MIB={high}']
        steps.append(run(c, out, f'compile-{name}-{obj.stem}')); made[obj.name] = obj
    return made


def symbols(elf, out, label):
    text = Path(run([LLVM / 'llvm-nm.exe', '--defined-only', elf], out, label)['log']['path']).read_text()
    return sorted(re.findall(r'\b[TtWwDdBb] (\S+)$', text, re.M))


def finish(out, name, link, old, steps):
    """Link, then compare with the 2.71 program: same symbols, and the new code really is inside."""
    elf = out / f'{name}.elf'; assert link.count(old['path']) == 1, name; link[link.index(old['path'])] = str(elf)
    step = run(link, out, 'link-' + name); steps.append(step)
    before, now = symbols(old['path'], out, name + '-symbols-271'), symbols(elf, out, name + '-symbols')
    clean = lambda s: {n for n in s if not re.search(r'cold|\.llvm\.|lambda|^\$|^\.L', n)}
    assert clean(before) == clean(now), sorted(clean(before) ^ clean(now))[:20]
    for symbol in ('ps4java_game_reserve', 'ps4java_direct_reserve_at'): assert now.count(symbol) == 1
    code = lambda s: Path(run([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn', '--disassemble-symbols=' + s, elf], out, f'{name}-check-{s}')['log']['path']).read_text().lower()
    low, high = WINDOW['c2' if name == 'game-c2' else name]; routed, bounded = code('ps4java_game_reserve'), code('ps4java_direct_reserve_at')
    window = [f'-{low * MIB:#x}(%rdi)', f'${(high - low) * MIB - 1:#x},'] if high != 2 * low else [f'$-{low * MIB:#x},', f'${low * MIB:#x},']  # clang tests [n, 2n) with a mask
    assert all(w in routed for w in window) and '$0x18000000,' in bounded, 'the linked program has the old memory code'  # 2112 + 384 MiB
    return elf, step


def java25(out, name, receipt, label, steps):
    base = load(receipt); assert bind(base['executable']['path']) == base['executable']
    link = list(next(c['command'] for c in base['commands'] if Path(c['log']['path']).stem == label))
    mine = [i for i, a in enumerate(link) if a.endswith('libhotspot25-game.a')]; assert len(mine) == 1
    made = objects(out, name, steps); archive = out / name / 'libhotspot25-game.a'; shutil.copyfile(link[mine[0]], archive)
    members = lambda when: Path(run([LLVM / 'llvm-ar.exe', 't', archive], out, f'{name}-members-{when}')['log']['path']).read_text().split()
    before = members('before'); assert all(before.count(n) == 1 for n in made)
    steps.append(run([LLVM / 'llvm-ar.exe', 'r', archive, *made.values()], out, name + '-replace')); assert members('after') == before
    link[mine[0]] = str(archive)
    elf, _ = finish(out, name, link, base['executable'], steps)
    # outputDirectory stays the 2.71 one: its identity header describes this program too (same inputs, same options).
    report(receipt.replace('271', '272'), dict(base, executable=bind(elf), base=base['executable'], recipe=bind(__file__), physicalTested=False))


def java17(out, steps):
    base = load('game-c2-271.json'); assert bind(base['executable']['path']) == base['executable']
    link = list(base['link']['command']); made = objects(out, 'c2', steps); swapped = {}
    command = list(next(s['command'] for s in base['commands'] if Path(s['log']['path']).stem == 'compile-bootstrap'))
    source = Path(command[command.index('-c') + 1]); text = source.read_text(encoding='utf8')
    old = '        {const_cast<char*>("-XX:-TieredCompilation"),nullptr},\n'
    text = once(text, old, old + '        {const_cast<char*>("-XX:CompileCommand=quiet"),nullptr},\n        {const_cast<char*>("-XX:CompileCommand=exclude,*::<clinit>"),nullptr},\n')
    (out / source.name).write_text(text, encoding='utf8'); made['bootstrap.o'] = out / 'c2/bootstrap.o'
    command[command.index('-c') + 1], command[command.index('-o') + 1] = str(out / source.name), str(made['bootstrap.o'])
    steps.append(run(command, out, 'compile-bootstrap'))
    for name, obj in made.items():
        mine = [i for i, a in enumerate(link) if re.split(r'[\\/]', a)[-1] == name]; assert len(mine) == 1, (name, mine)
        swapped[link[mine[0]]] = str(obj); link[mine[0]] = str(obj)
    elf, step = finish(out, 'game-c2', link, base['executable'], steps)
    data = elf.read_bytes(); assert b'-XX:CompileCommand=exclude,*::<clinit>\0' in data and b'-XX:CompileCommand=quiet\0' in data
    return elf, dict(base, base=base['executable'], link=step, swapped272=swapped, recipe=bind(__file__), physicalTested=False)


def version(path, dest):
    """The version the launcher shows: the only two places with it, same length."""
    data = Path(path).read_bytes(); assert data.count(b'2.71') == 2 and data.count(b'Version 2.71\0') == 1, data.count(b'2.71')
    dest.write_bytes(data.replace(b'2.71', b'2.72')); return bind(dest)


def main():
    out = output('alilauncher-games272'); print(out, flush=True); steps = []
    sources(out); test(out, steps)
    java25(out, 'game25', 'game25-271.json', 'link-game25', steps)
    java25(out, 'game263', 'minecraft263-game271.json', 'link-game263', steps)
    elf, row = java17(out, steps)
    (out / 'front').mkdir()
    report('game-c2-272.json', dict(row, executable=version(elf, out / 'front/game-c2.elf')))
    front = load('frontend271.json'); assert bind(front['executable']['path']) == front['executable']
    report('frontend272.json', dict(front, executable=version(front['executable']['path'], out / 'front/eboot.elf'), base=front['executable'], recipe=bind(__file__)))
    report('games272.json', dict(commands=steps, recipe=bind(__file__), physicalTested=False)); print('GAMES272_BUILT')


if __name__ == '__main__': main()
