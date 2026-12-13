"""AliLauncher by AliHashemYT. 2.61: four parallel GC threads for the C2 game.

2.60 PS4 run 1797179844368815 (Vanilla 1.20.1, C2 + Parallel GC): the game worked, but in play the young
collections ran about every 1.2 s and each stopped the world for ~100 ms (1139M -> 749M, 2 GC threads),
which is the stutter seen as poor FPS. The run allows 6 cores and the VM uses 4, so the stop-the-world
copy can use 4 threads: nothing else runs during the pause.

The option is a string literal in the C2 bootstrap object (written by native/mega253/c2_embed.py).
"-XX:ParallelGCThreads=2" and "-XX:ParallelGCThreads=4" have the same length, so the object is patched
in place, checked to contain the old string exactly once, and the executable is relinked from 2.59.
"""
from pathlib import Path
import sys, runpy, shutil
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent / 'mega254/build_games.py'))
receipt, swap = helpers['receipt'], helpers['swap']
OLD, NEW = b'-XX:ParallelGCThreads=2\0', b'-XX:ParallelGCThreads=4\0'


def checked(cmd, out, label):
    row = run(cmd, out, label)
    assert not row['exitCode'], row['log']['path']
    return row


def main():
    old = receipt('game-c2-259.json')
    assert bind(old['executable']['path']) == old['executable']
    out = output('alilauncher-c2-game261')
    link = list(old['link']['command'])
    original = next(s for s in link if s.endswith('bootstrap.o') and OLD in Path(s).read_bytes())
    data = Path(original).read_bytes()
    assert data.count(OLD) == 1 and data.count(b'ParallelGCThreads') == 1
    patched = out / 'bootstrap.o'
    patched.write_bytes(data.replace(OLD, NEW))
    swap(link, original, patched)
    # Control: the same link with the unpatched object. Linking is not byte-reproducible across output
    # directories, so the patched executable is compared with this control, not with the 2.59 file.
    control_link = list(link)
    swap(control_link, patched, original)
    control = out / 'control-game-c2.elf'
    swap(control_link, old['executable']['path'], control)
    elf = out / 'game-c2.elf'
    swap(link, old['executable']['path'], elf)
    checked(control_link, out, 'link-c2-control')
    step = checked(link, out, 'link-c2')
    image = elf.read_bytes()
    assert image.count(NEW) == 1 and OLD not in image
    old_image = control.read_bytes()
    # The option string sits in a merged-string section, so changing it moves merged strings and every
    # reference to them: a byte diff against the control is large by construction. What is checked is
    # that the control carries the old option once, the new link the new option once, and that the
    # executables have the same size.
    assert old_image.count(OLD) == 1 and NEW not in old_image
    assert len(image) == len(old_image), 'the patch changed the size'
    diff = []
    control.unlink()
    report('game-c2-261.json', dict(executable=bind(elf), link=step, commands=[step], base=old['executable'],
           bootstrap=bind(patched), originalBootstrap=bind(original), parallelGcThreads=4,
           controlLinkHasOldOption=True, physicalTested=False))


if __name__ == '__main__':
    main()
