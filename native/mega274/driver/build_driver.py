"""AliLauncher - created and maintained by AliHashemYT. 2.74: the graphics driver object with the fast command list copy,
put into private copies of the two driver archives (Vulkan games of 26.x; the OpenGL games on Java 17).
Receipt: artifacts/driver274.json. usage: python build_driver.py"""
from pathlib import Path
import json, shutil, subprocess, sys
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / 'native/launcher-v251'), str(HERE)]
from common import LLVM, bind, output, report, run
import patch_drm
load = lambda n: json.loads((ROOT / 'artifacts' / n).read_text(encoding='utf8'))
TREE = Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target')
MEMBER = 'ac_orbis_drm.c.o'


def recorded(o):
    if isinstance(o, list) and o and all(isinstance(x, str) for x in o): yield o
    elif isinstance(o, (list, dict)):
        for x in (o if isinstance(o, list) else o.values()): yield from recorded(x)


def main():
    out = output('driver274'); print(out, flush=True); steps = []
    two = next(c for c in recorded(load('launcher-gpu-demand-2.14-v1.json')) if '-c' in c and 'launcher-v214' in c[c.index('-c') + 1])
    split = next(c['command'] for c in load('minecraft263-game260.json')['commands'] if Path(c['log']['path']).stem == 'compile-260-split-driver')
    ar = lambda a: subprocess.check_output([LLVM / 'llvm-ar.exe', 'p', a, MEMBER]); archives = {}
    for name, cmd, old in (('vulkan', split, load('minecraft263-game261.json')['driverArchive']['path']), ('opengl', two, load('launcher-gpu-demand-2.14-v1.json')['archive']['path'])):
        old = Path(old); folder = out / name; folder.mkdir(); original = patch_drm.SOURCE[name][0]
        def compile_(source, obj, label, extra=()):
            c = list(cmd); c[c.index('-c') + 1] = str(source); c[c.index('-o') + 1] = str(obj); c[1:1] = list(extra)
            row = run(c, out, label + '-' + name, cwd=TREE); assert not row['exitCode'], row['log']['path']; steps.append(row)
        # The toolchain is still the one of the delivered driver: the old object comes out byte for byte.
        same = folder / 'reproduced.o'; compile_(original, same, 'reproduce'); assert same.read_bytes() == ar(old), name
        source = folder / 'ac_orbis_drm.c'; source.write_text(patch_drm.source(name), encoding='utf8', newline='\n')
        obj = folder / MEMBER; compile_(source, obj, 'compile-274', ['-I', str(HERE), '-I', str(original.parent)])
        dis = run([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn', obj], out, 'driver-code-' + name); steps.append(dis)
        assert 'movntdqa' in Path(dis['log']['path']).read_text(), 'no streaming load in the object'
        new = folder / 'libvulkan_radeon.a'; shutil.copyfile(old, new); new.chmod(0o666)
        row = run([LLVM / 'llvm-ar.exe', 'r', new, obj], out, 'replace-' + name); assert not row['exitCode']; steps.append(row)
        members = [subprocess.check_output([LLVM / 'llvm-ar.exe', 't', a], text=True) for a in (old, new)]; assert members[0] == members[1]
        assert ar(new) == obj.read_bytes(); archives[name] = dict(old=bind(old), new=bind(new), source=bind(source), object=bind(obj))
    report('driver274.json', dict(archives=archives, outputDirectory=str(out), recipe=bind(__file__), commands=steps, physicalTested=False)); print('DRIVER274_BUILT')


if __name__ == '__main__': main()
