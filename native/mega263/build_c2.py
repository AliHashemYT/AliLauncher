"""AliLauncher by AliHashemYT. 2.63: game-c2.bin relinked with the 2.63 frontend objects.

game-c2.bin links the same frontend objects as eboot.bin. Two of them must match the 2.63 eboot.bin:
session.o pins the sha256 of /app0/runtime/ps4-real-minecraft-launch.jar (changed in 2.63), and the
platform object refuses port25 tickets in Java 17. store.o and handoff.o are swapped too, so both
binaries run identical launcher code. Nothing else changes.
"""
from pathlib import Path
import sys
import runpy
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent / 'mega254/build_games.py'))
receipt, swap = helpers['receipt'], helpers['swap']


def checked(cmd, out, label):
    row = run(cmd, out, label)
    assert not row['exitCode'], row['log']['path']
    return row


def main():
    old = receipt('game-c2-262.json')
    assert bind(old['executable']['path']) == old['executable']
    front = receipt('frontend263.json')
    out = output('alilauncher-c2-game263')
    print(out, flush=True)
    link = list(old['link']['command'])
    swapped = {}
    for old_obj, new_obj in front['replacements'].items():
        assert bind(new_obj) == front['objects'][Path(old_obj).name]
        assert link.count(old_obj) == 1, old_obj
        swap(link, old_obj, new_obj)
        swapped[Path(old_obj).name] = new_obj
    assert sorted(swapped) == sorted(['frontend-store.o', 'frontend-handoff.o', 'frontend-platform.o', 'session.o']), sorted(swapped)
    elf = out / 'game-c2.elf'
    swap(link, old['executable']['path'], elf)
    step = checked(link, out, 'link-c2-263')
    data = elf.read_bytes()
    assert front['jar']['sha256'].encode() in data and front['baseJar']['sha256'].encode() not in data
    assert b'runtime-c1.ini' in data and b'-XX:ParallelGCThreads=4\0' in data and b'port25-instance.ini' in data
    report('game-c2-263.json', dict(executable=bind(elf), link=step, commands=[step], base=old['executable'],
           objects={k: bind(v) for k, v in swapped.items()}, physicalTested=False))


if __name__ == '__main__':
    main()
