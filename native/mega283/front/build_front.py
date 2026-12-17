"""AliLauncher - created and maintained by AliHashemYT. 2.83 launcher: eboot.bin, and the objects game-c2.bin shares with it.
The 2.71 sources with changes.py, compiled with the recorded commands; jar.py makes the jar, session.o pins it. The OpenGL
driver is the one of driver/. usage: python build_front.py"""
import json, re, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251')); sys.path.insert(0, str(HERE.parent))
import disk
from common import ROOT, bind, output, report, run
sys.path.insert(0, str(HERE))
import changes, jar as launcher_jar
sys.path.insert(0, str(HERE.parent / 'memory'))
import objects, real_code_test
load = lambda n: json.loads((ROOT / 'artifacts' / n).read_text(encoding='utf8'))


def main():
    base = load('frontend271.json'); driver = load('driver274.json')['archives']['opengl']
    for row in (base['executable'], base['jar'], driver['old'], driver['new']): assert bind(row['path']) == row, row['path']
    last = Path(base['outputDirectory']); commands = {Path(c['log']['path']).stem: c['command'] for c in base['commands']}
    out = output('alilauncher-frontend283'); print(out, flush=True)
    shutil.copytree(last / 'frontend-source', out / 'frontend-source'); shutil.copytree(last / 'session', out / 'session')
    changes.edit(out / 'frontend-source')
    steps = []; jar, jar_changed = launcher_jar.build(base, out, steps)
    header = out / 'session/minecraft_inputs.h'; t = header.read_text(encoding='utf8')
    header.write_text(changes.once(t, f"{base['jar']['bytes']}ULL,\"{base['jar']['sha256']}\"", f"{jar['bytes']}ULL,\"{jar['sha256']}\""), encoding='utf8')
    link = list(commands['link-C1-271']); replacements = {}
    for label, cmd in commands.items():
        if not label.startswith('compile-') or 'jar' in label: continue
        cmd = [a.replace(str(last), str(out)) for a in cmd]; made = cmd[cmd.index('-o') + 1]
        steps.append(run(cmd, out, label.replace('271', '283'))); old = made.replace(str(out), str(last))
        assert link.count(old) == 1, old; link[link.index(old)] = made; replacements[old] = made
    assert link.count(driver['old']['path']) == 1; link[link.index(driver['old']['path'])] = driver['new']['path']; replacements[driver['old']['path']] = driver['new']['path']
    elf = out / 'launcher283.elf'; link[link.index('-o') + 1] = str(elf)
    assert not [a for a in link if str(last) in a], [a for a in link if str(last) in a]
    fix = objects.build(out, lambda c, o, l: steps.append(run(c, o, l)), ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang.exe', ROOT / '.deps/openorbis-0.5.4', ('mremap278',))
    at = next(i for i, a in enumerate(link) if a.endswith('.o') and i and link[i - 1] != '-o'); link[at:at] = map(str, fix)
    steps.append(run(link, out, 'link-C1-283')); data = elf.read_bytes()
    assert jar['sha256'].encode() in data and base['jar']['sha256'].encode() not in data and b'2.71' not in data.replace(b'Revision 2.71', b''), [m.start() for m in re.finditer(b'2\\.71', data)]
    for need in (b'Version 2.83', b'Report the last crash', b'crash.check', b'app.update', b'/app0/game25.bin', b'/app0/game-c2.bin'): assert need in data, need
    result = real_code_test.check(out, elf); print(*result); assert not result[0] and 'GOOD: 0 of 20' in result[1]
    sources = [HERE / n for n in ('changes.py', 'jar.py')] + sorted(launcher_jar.JAVA.rglob('*.java'))
    report('frontend283.json', dict(schema=1, outputDirectory=str(out), base=bind(ROOT / 'artifacts/frontend271.json'), executable=bind(elf), jar=jar, baseJar=base['jar'], jarChanged=jar_changed,
           replacements=replacements, added=[replacements[a] for a in base['added']], sources=[bind(p) for p in sources], recipe=bind(__file__), commands=steps, physicalPS4Tested=False))
    print('FRONT283_BUILT', jar_changed)


if __name__ == '__main__': main()
