"""AliLauncher - created and maintained by AliHashemYT. 2.78: game25.bin and game263.bin of 2.77, linked again with the two objects of
memory/ (shrinking a large buffer no longer writes into memory of others; the heap grows in smaller steps). Every other input is the same
file, so the build id stays. usage: python build_java25.py"""
import hashlib, importlib.util, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; NATIVE = HERE.parent
spec = importlib.util.spec_from_file_location('older275', NATIVE / 'mega275/older.py'); older = importlib.util.module_from_spec(spec); spec.loader.exec_module(older)
# __vm_wait was an empty function next to the old mremap.
r = older.recipe('build_games.py', [("    assert not a - b and", "    assert not a - b - {'__vm_wait'} and")]); bind, output, report, command, load, run, LLVM, ROOT = (r[n] for n in ('bind', 'output', 'report', 'command', 'load', 'run', 'LLVM', 'ROOT'))
sys.path[:0] = [str(HERE / 'memory')]
import objects, real_code_test


def main():
    out = output('alilauncher-java25-278'); print(out, flush=True)
    for name, receipt in (('game25', 'game25-277.json'), ('game263', 'minecraft263-game277.json')):
        base = load(receipt); assert bind(base['executable']['path']) == base['executable']; top = out / name; top.mkdir(); steps = list(base['commands'])
        link = command(steps, 'link-' + name); made = objects.build(top, lambda c, o, l: steps.append(run(c, o, l)), LLVM / 'clang.exe', ROOT / '.deps/openorbis-0.5.4', ('mremap278', 'expand_heap278'))
        at = next(i for i, a in enumerate(link) if a.endswith('orbis_mmap277.o')); link[at:at] = map(str, made); elf = top / (name + '.elf'); r['swap'](link, base['executable']['path'], elf)
        steps = [s for s in steps if Path(s['log']['path']).stem != 'link-' + name]; steps.append(run(link, top, 'link-' + name))
        r['same'](base['executable']['path'], elf, top, name, ()); result = real_code_test.check(top, elf); print(name, *result); assert not result[0] and 'GOOD: 0 of 20' in result[1]
        row = dict(base, executable=bind(elf), base=base['executable'], commands=steps, recipe=bind(__file__), memory278=[bind(o) for o in made], physicalTested=False)
        if name == 'game25':
            nm = run([LLVM / 'llvm-nm.exe', '--defined-only', elf], top, 'final-symbols')
            contract = r['build_contract'].main(row, Path(nm['log']['path']), row['shadercScope']['path'], write=False); row['contract'] = dict(contractId=contract['contractId'], files=contract['files']); report('game25-contract278.json', contract)
        report(receipt.replace('277', '278'), row)
    print('JAVA25_278_BUILT')


if __name__ == '__main__': main()
