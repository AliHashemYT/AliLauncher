"""AliLauncher by AliHashemYT. 2.71: game-c2.bin (Java 17 games on C2).

From the 2.69 link change only:
  - the frontend objects and the ones it added (artifacts/frontend271.json), so eboot.bin and this run the same code
  - bootstrap.o: a generic17 game (Minecraft 1.13 to 1.20.4 except 1.20.1) starts with -Dps4java.generic17=true, the
    archive pool and headless classes of the Fabric route, 64 MiB class space and 192 MiB metaspace. Every other game
    gets the options it had.
  - budget.o: the memory check before such a game counts the larger class memory (as it does for Fabric)
  - the GLFW platform file (platform_profile.py): old versions get the compatibility profile

eboot.bin links none of these three. The front must export
  int orbiscraft_selected_generic17(void)           1 = the chosen game is a listed generic17 game
  const char* orbiscraft_selected_version(void)     its Minecraft version, "" before a game is chosen

usage: python build_c2.py          the real link; writes artifacts/game-c2-271.json
       python build_c2.py --stub   link test with the 2.69 frontend and a small stand-in for the two exports; the
                                   program is deleted again and no receipt is written"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import LLVM, ROOT, bind, output, report, run  # noqa: E402
import platform_profile  # noqa: E402
from platform_profile import code, once  # noqa: E402

FABRIC = '!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?'
SOURCE254 = Path('G:/OrbisCraft-Builds/alilauncher-c2-game254/run-20261121T184421498856Z/zero_bootstrap_gpu.cpp')
STUB = '/* Link test only. */\nint orbiscraft_selected_generic17(void){return 0;}\nconst char* orbiscraft_selected_version(void){return "";}\n'


def receipt(name):
    return json.loads((ROOT / 'artifacts' / name).read_text(encoding='utf8'))


def recompile(command, source, dest, out, label, include):
    c = list(command)
    c[c.index('-c') + 1], c[c.index('-o') + 1] = str(source), str(dest)
    c[1:1] = ['-I', str(include)]
    return run(c, out, label)


def bootstrap_text(text):
    """The 2.61 options (four collector threads) and the generic17 ones."""
    text = once(text, '-XX:ParallelGCThreads=2', '-XX:ParallelGCThreads=4')
    control = text
    text = 'extern "C" int orbiscraft_selected_generic17(void);\nextern "C" const char* orbiscraft_selected_version(void);\n' + text
    text = once(text, 'if(!r || !ali_c2_game_profile())return EINVAL;',
                'const bool generic17=!orbiscraft_services_mode()&&orbiscraft_selected_generic17();\n    if(!r || !(ali_c2_game_profile()||generic17))return EINVAL;')
    # zipfs pool, java.base pool, pool property, headless colour classes
    assert text.count(FABRIC) == 4
    text = text.replace(FABRIC, '(generic17||(!orbiscraft_services_mode()&&orbiscraft_selected_fabric()))?')
    limits = '(orbiscraft_selected_fabric()||orbiscraft_selected_forge189())?"-XX:'
    assert text.count(limits) == 2
    text = text.replace(limits, '(generic17||orbiscraft_selected_fabric()||orbiscraft_selected_forge189())?"-XX:')
    text = once(text, 'jdk.naming.dns,java.compiler,java.net.http"', 'jdk.naming.dns,java.compiler,java.net.http,java.scripting"')
    text = once(text, '        {const_cast<char*>("--module-path=/app0/runtime/launcher-modules"),nullptr},\n',
                '        {const_cast<char*>("--module-path=/app0/runtime/launcher-modules"),nullptr},\n'
                '        {const_cast<char*>(generic17?"-Dps4java.generic17=true":"-Dps4java.generic17=false"),nullptr},\n')
    text = once(text, 'mark("Explicit Java directory policy configured");',
                'mark("Explicit Java directory policy configured");if(generic17){char line[96];snprintf(line,sizeof(line),"Generic Java 17 game, Minecraft %s",orbiscraft_selected_version());mark(line);}')
    return control, text


def budget_text(text):
    old = '(orbiscraft_selected_fabric()||orbiscraft_selected_forge189())'
    assert text.count(old) == 4, text.count(old)
    return 'extern "C" int orbiscraft_selected_generic17(void);\n' + text.replace(old, '(orbiscraft_selected_fabric()||orbiscraft_selected_forge189()||orbiscraft_selected_generic17())')


def game_objects(out, link, steps):
    """bootstrap.o, budget.o and the GLFW archive. Each unchanged source must first give the code that 2.69 ships."""
    control = out / 'controls'
    control.mkdir()
    boot = next(a for a in link if Path(a).name == 'bootstrap.o')
    command = next(s['command'] for s in receipt('game-c2-254.json')['commands'] if str(SOURCE254) in s['command'])
    same, changed = bootstrap_text(SOURCE254.read_text(encoding='utf8'))
    (control / 'zero_bootstrap_gpu.cpp').write_text(same, encoding='utf8')
    (out / 'zero_bootstrap_gpu.cpp').write_text(changed, encoding='utf8')
    steps.append(recompile(command, control / 'zero_bootstrap_gpu.cpp', control / 'bootstrap.o', out, 'control-bootstrap', SOURCE254.parent))
    assert code(control / 'bootstrap.o') == code(boot), 'the toolchain makes another bootstrap.o now'
    steps.append(recompile(command, out / 'zero_bootstrap_gpu.cpp', out / 'bootstrap.o', out, 'compile-bootstrap', SOURCE254.parent))

    budget = next(a for a in link if Path(a).name == 'budget.o')
    source = Path(budget).with_suffix('.cpp')
    command = next(s['command'] for s in receipt('native-launcher-build-2.27-v8.json')['commands'] if str(source) in s['command'])
    steps.append(recompile(command, source, control / 'budget.o', out, 'control-budget', source.parent))
    assert code(control / 'budget.o') == code(budget), 'the toolchain makes another budget.o now'
    (out / 'budget.cpp').write_text(budget_text(source.read_text(encoding='utf8')), encoding='utf8')
    steps.append(recompile(command, out / 'budget.cpp', out / 'budget.o', out, 'compile-budget', source.parent))

    glfw = out / 'glfw'
    glfw.mkdir()
    old, new, requests = platform_profile.build(glfw, steps)
    return {boot: str(out / 'bootstrap.o'), budget: str(out / 'budget.o'), str(old): str(new)}, requests


def main():
    stub = '--stub' in sys.argv
    old = receipt('game-c2-269.json')
    out = output('alilauncher-c2-game271' + ('-linktest' if stub else ''))
    print(out, flush=True)
    link, steps, swapped, front = list(old['link']['command']), [], {}, None
    if stub:
        (out / 'stub.c').write_text(STUB, encoding='ascii')
        steps.append(run([LLVM / 'clang.exe', '--target=x86_64-pc-freebsd12-elf', '-fPIC', '-c', out / 'stub.c', '-o', out / 'stub.o'], out, 'compile-stub'))
        link.insert(next(i for i, a in enumerate(link) if Path(a).name == 'frontend-platform.o') + 1, str(out / 'stub.o'))
    else:
        assert bind(old['executable']['path']) == old['executable']
        front = receipt('frontend271.json')
        last = receipt('frontend269.json')['replacements']  # both frontends replace the same 2.67 objects; this link holds the 2.69 ones
        for old_front, new in front['replacements'].items():
            assert bind(new) == front['objects'][Path(new).name]
            # Several unrelated objects are called session.o, so that one is matched by its full path.
            mine = [a for a in link if (a == last[old_front] if Path(new).name == 'session.o' else Path(a).name == Path(new).name)]
            assert len(mine) == 1, (new, mine)
            link[link.index(mine[0])] = new
            swapped[mine[0]] = new
        at = next(i for i, a in enumerate(link) if Path(a).name == 'frontend-ui.o') + 1
        for new in front['added']:
            assert bind(new) == front['objects'][Path(new).name]
            mine = [a for a in link if Path(a).name == Path(new).name]
            assert len(mine) <= 1, mine
            if mine:  # added by the 2.69 frontend already
                link[link.index(mine[0])] = new
                swapped[mine[0]] = new
            else:
                link.insert(at, new)
    assert stub or not [a for a in link if 'alilauncher-frontend269' in a]
    game, requests = game_objects(out, link, steps)
    for a, b in game.items():
        assert link.count(a) == 1, a
        link[link.index(a)] = b
        swapped[a] = b
    elf = out / 'game-c2.elf'
    assert link.count(old['executable']['path']) == 1
    link[link.index(old['executable']['path'])] = str(elf)
    step = run(link, out, 'link-c2-271')
    steps.append(step)
    data = elf.read_bytes()
    for text in (b'-Dps4java.generic17=true\0', b'-Dps4java.generic17=false\0', b'-XX:ParallelGCThreads=4\0', b'-XX:CompressedClassSpaceSize=64m\0',
                 b'-XX:CompressedClassSpaceSize=16m\0', b'-XX:MaxMetaspaceSize=192m\0', b'-Dps4java.legacy189=true\0', b'runtime-c1.ini'):
        assert text in data, text
    assert b'-XX:ParallelGCThreads=2\0' not in data
    size = len(data)
    if stub:
        elf.unlink()
        print('link test passed,', size, 'bytes (2.69:', old['executable']['bytes'], '); nothing kept but logs and objects')
        return
    assert front['jar']['sha256'].encode() in data and b'port17-instance.ini' in data and b'/app0/runtime/generic17/versions.ini' in data
    shutil.rmtree(out / 'controls')
    report('game-c2-271.json', dict(executable=bind(elf), link=step, commands=steps, base=old['executable'], replacements=swapped,
           gameObjects=[bind(b) for b in game.values()], glfwRequests=requests, recipe=bind(__file__), physicalTested=False))


if __name__ == '__main__':
    main()
