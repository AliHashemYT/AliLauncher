"""AliLauncher by AliHashemYT. PC test of 2.77: the real 26.4 with Sodium, Iris and a shader pack enters a new world, and every
shader it hands to Vulkan is saved, so that the PS4's own shader compiler can be fed with them on the PC (compile_shaders.py).
usage: python save_shaders.py <iris jar> <shader pack zip> <work folder>"""
import json, shutil, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
iris, pack, work = map(Path, sys.argv[1:4])
sys.argv = [sys.argv[0], '26.4', 'pad', '600']
sys.path[:0] = [str(HERE.parents[1] / 'mega271/controller/test')]
import host as h
h.OUT = work / 'host'; h.OUT.mkdir(parents=True, exist_ok=True)
import run_host_game as game

made = h.OUT / 'agent'; jar = h.OUT / 'shader-save.jar'
h.javac(made, [], [HERE / 'ShaderSave.java'])
with zipfile.ZipFile(jar, 'w') as z:
    z.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\nPremain-Class: ali277.ShaderSave\n')
    for c in made.rglob('*.class'): z.write(c, c.relative_to(made).as_posix())


def console_java():
    """The Java classes of the 2.77 image of the PS4, and its list of modules."""
    row = json.loads((h.ROOT / 'artifacts/desktop277.json').read_text(encoding='utf8'))
    names = next(l for l in Path(row['release']['path']).read_text().splitlines() if l.startswith('MODULES=')).split('"')[1].split()
    return ['--patch-module=java.base=' + str(Path(row['outputDirectory']) / 'linked'), '--patch-module=jdk.management=' + str(Path(row['extracted']) / 'jdk.management'),
            '--limit-modules=' + ','.join(n for n in names if n != 'java.desktop'), '-Xbootclasspath/a:' + row['testDesktop'], f'-javaagent:{jar}={work / "spirv"}']


h.console_java = console_java


def test_mod(cp):
    src = h.OUT / 'mod-src'
    if src.exists(): shutil.rmtree(src)
    shutil.copytree(h.HERE / 'mod/src', src)
    p = src / 'ali269test/PadTest.java'; t = p.read_text(encoding='utf8')
    a = '        shot("pad-4-world.png");\n'; assert t.count(a) == 1
    p.write_text(t.replace(a, a + '        Thread.sleep(150000); shot("shaders-world.png");\n'), encoding='utf8')
    built, out = h.OUT / 'testmod', h.OUT / 'ali269padtest.jar'
    h.javac(built, cp + [h.DEPS / 'mods/controlify-4.1.0+mc26.4-universal.jar', h.DEPS / 'libs/fabric-loader-0.20.1.jar'], sorted(src.rglob('*.java')))
    with zipfile.ZipFile(out, 'w') as z:
        z.write(h.HERE / 'mod/fabric.mod.json', 'fabric.mod.json')
        for c in built.rglob('*.class'): z.write(c, c.relative_to(built).as_posix())
    return out


start = game.start
def with_shaders(name, cp, boot, folder, *rest):
    shutil.copyfile(iris, folder / 'mods' / iris.name)
    (folder / 'shaderpacks').mkdir(exist_ok=True); shutil.copyfile(pack, folder / 'shaderpacks' / pack.name)
    (folder / 'config').mkdir(exist_ok=True)
    (folder / 'config/iris.properties').write_text(f'enableShaders=true\nshaderPack={pack.name}\n', encoding='utf8')
    return start(name, cp, boot, folder, *rest)


game.test_mod, game.start = test_mod, with_shaders
code = game.main()
print('saved shaders:', len(list((work / 'spirv').glob('*.spv'))))
sys.exit(code)
