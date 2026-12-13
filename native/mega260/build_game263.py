"""AliLauncher by AliHashemYT. 2.60: Minecraft 26.3 with a driver that splits oversized GPU submissions.

2.58 PS4 run (sdl-26141883767 driver log): after the red Mojang screen every frame was refused with
"submission does not fit the 524288 dword staging buffer"; RADV reported the lost device and the game
ended with VK_ERROR_DEVICE_LOST in vkQueuePresentKHR.

Steps, each checked:
1. Reproduce the delivered 2.14 driver object from native/launcher-v214 byte for byte.
2. Derive the 2.60 source (patch_drm.py) and compile it with the identical command.
3. Replace only ac_orbis_drm.c.o in a copy of the 2.14 libvulkan_radeon.a; all other members unchanged.
4. Rebuild the two identity units as 2.58 did, with a v260 identity, and relink game263 from the 2.58
   link command with only the driver archive, the identity objects and the output changed.
5. Check the linked executable: the split path, the whole-submission wrapper and the 2.58 image gate.
"""
from pathlib import Path
import hashlib
import json
import re
import runpy
import shlex
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent / 'mega254/build_games.py'))
receipt, swap = helpers['receipt'], helpers['swap']


def checked(cmd, out, label, cwd=None):
    row = run(cmd, out, label, cwd=cwd)
    assert not row['exitCode'], row['log']['path']
    return row


def main():
    out = output('minecraft263-game260')
    print(out, flush=True)
    steps = []
    drv = receipt('launcher-gpu-demand-2.14-v1.json')
    old_archive = Path(drv['archive']['path'])
    assert bind(old_archive) == drv['archive']
    tree = Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target')
    template = list(drv['commands'][1]['command'])  # the command that compiled the delivered 2.14 object

    def compile_drm(source, include, obj, label):
        cmd = list(template)
        cmd[cmd.index('-o') + 1] = str(obj)
        cmd[cmd.index('-c') + 1] = str(source)
        assert cmd[1] == '-I'
        cmd[2] = str(include)
        if include != HERE.parent / 'launcher-v214':
            cmd[3:3] = ['-I', str(HERE.parent / 'launcher-v214')]
        steps.append(checked(cmd, out, label, cwd=tree))

    # 1. The frozen 2.14 object must reproduce exactly, or the toolchain differs from the delivered one.
    reproduced = out / 'reproduced-214-ac_orbis_drm.c.o'
    compile_drm(HERE.parent / 'launcher-v214/ac_orbis_drm.c', HERE.parent / 'launcher-v214', reproduced,
                'reproduce-delivered-214-driver-object')
    delivered = subprocess.check_output([LLVM / 'llvm-ar.exe', 'p', old_archive, 'ac_orbis_drm.c.o'])
    assert reproduced.read_bytes() == delivered, 'the 2.14 driver object does not reproduce'

    # 2. The 2.60 source.
    steps.append(checked([sys.executable, HERE / 'patch_drm.py'], out, 'derive-260-driver-source'))
    source = HERE / 'ac_orbis_drm.c'
    new_obj = out / 'ac_orbis_drm.c.o'
    compile_drm(source, HERE, new_obj, 'compile-260-split-driver')

    # 3. Archive with one member replaced.
    archive = out / 'libvulkan_radeon.a'
    shutil.copyfile(old_archive, archive)
    archive.chmod(0o666)
    steps.append(checked([LLVM / 'llvm-ar.exe', 'r', archive, new_obj], out, 'replace-driver-member'))
    members = subprocess.check_output([LLVM / 'llvm-ar.exe', 't', old_archive], text=True).splitlines()
    assert members == subprocess.check_output([LLVM / 'llvm-ar.exe', 't', archive], text=True).splitlines()
    kept = [m for m in members if m != 'ac_orbis_drm.c.o']
    for i in range(0, len(kept), 64):
        group = kept[i:i + 64]
        assert subprocess.check_output([LLVM / 'llvm-ar.exe', 'p', old_archive, *group]) == \
            subprocess.check_output([LLVM / 'llvm-ar.exe', 'p', archive, *group])
    nm = checked([LLVM / 'llvm-nm.exe', new_obj], out, 'driver-object-symbols')
    names = Path(nm['log']['path']).read_text()
    assert re.search(r'\bT ac_drm_cs_submit_raw2$', names, re.M)
    assert re.search(r'\bt orbis_submit_one$', names, re.M) or 'orbis_submit_one' not in names  # may inline
    assert 'orbis_whole_submit_lock' in names and 'orbis_split_state' in names

    # 4. Identity units and the relink, from 2.58.
    old = receipt('minecraft263-game258.json')
    assert bind(old['executable']['path']) == old['executable']
    base = Path(old['outputDirectory'])
    identity = 'alilauncher-minecraft263-v260-' + hashlib.sha256(new_obj.read_bytes()).hexdigest()[:16]
    for name in ('early.h', 'java25_identity.h', 'sdl_probe_identity.h'):
        text = (base / name).read_text(encoding='utf8')
        assert (old['buildId'] in text) == (name != 'early.h'), name
        (out / name).write_text(text.replace(old['buildId'], identity), encoding='utf8')
    by_label = {Path(c['log']['path']).stem: c['command'] for c in old['commands']}
    link = list(by_label['link-game263'])
    for label in ('compile-game-main', 'compile-game-graphics'):
        cmd = [a.replace(str(base), str(out)) for a in by_label[label]]
        src = Path(by_label[label][by_label[label].index('-c') + 1])
        shutil.copyfile(src, out / src.name)
        steps.append(checked(cmd, out, label))
        swap(link, by_label[label][by_label[label].index('-o') + 1], cmd[cmd.index('-o') + 1])
    swap(link, str(old_archive), archive)
    elf = out / 'game263.elf'
    swap(link, old['executable']['path'], elf)
    steps.append(checked(link, out, 'link-game263'))
    data = elf.read_bytes()
    assert identity.encode() in data and old['buildId'].encode() not in data
    assert b'orbis-drm: split: %' in data and b'-E2BIG marks' not in data

    # 5. The linked image gate from 2.58 must still match the packaged image.
    image = next(r['file'] for r in old['preflight'] if r['target'] == '/app0/jre25/lib/modules')
    dis = checked([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn',
                   '--disassemble-symbols=_ZN12_GLOBAL__N_114validate_imageEPKcmPm', elf], out, 'check-linked-image-gate')
    assert hex(image['bytes']) in Path(dis['log']['path']).read_text().lower()
    steps.append(dis)
    report('minecraft263-game260.json', dict(executable=bind(elf), outputDirectory=str(out), recipe=bind(__file__),
           preflight=old['preflight'], buildId=identity, base=old['executable'], driverArchive=bind(archive),
           driverSource=bind(source), splitHeader=bind(HERE / 'orbis_split.h'), baseDriverArchive=drv['archive'],
           delivered214ObjectReproduced=True, commands=steps, physicalTested=False))


if __name__ == '__main__':
    main()
