"""AliLauncher by AliHashemYT. 2.62: game-c2.bin accepts every Java 17 instance.

The C2 game bootstrap (native/mega253/c2_embed.py) starts the VM only `if ali_c2_game_profile()`, and that
function lives in the frontend's core/platform.cpp object linked into game-c2.bin itself. In 2.61 it only
accepted i-c2-1201, so the 2.62 launcher routing alone would have made game-c2.bin refuse every other
instance with EINVAL (found by the pre-delivery review). game-c2.elf is relinked from the 2.61 link with
the 2.53 platform object replaced by the 2.62 one (build_front.py). Nothing else changes.
"""
from pathlib import Path
import re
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


def profile_code(out, label, elf):
    log = checked([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn',
                   '--disassemble-symbols=ali_c2_game_profile', elf], out, label)['log']['path']
    return Path(log).read_text().lower()


def main():
    old = receipt('game-c2-261.json')
    assert bind(old['executable']['path']) == old['executable']
    front = receipt('frontend262.json')
    front253 = receipt('frontend253.json')
    new_platform = front['platformObject']
    assert bind(new_platform['path']) == new_platform
    out = output('alilauncher-c2-game262')
    print(out, flush=True)
    link = list(old['link']['command'])
    old_platform = str(Path(front253['outputDirectory']) / 'frontend-platform.o')
    assert link.count(old_platform) == 1, old_platform
    swap(link, old_platform, new_platform['path'])
    elf = out / 'game-c2.elf'
    swap(link, old['executable']['path'], elf)
    step = checked(link, out, 'link-c2-262')
    before = profile_code(out, 'old-profile', old['executable']['path'])
    after = profile_code(out, 'new-profile', elf)
    # 0x3032312d32632d69 is "i-c2-120" as an immediate: the old profile compared the id with it.
    assert '0x3032312d32632d69' in before and '0x3032312d32632d69' not in after
    data = elf.read_bytes()
    assert b'runtime-c1.ini' in data and b'-XX:ParallelGCThreads=4\0' in data
    report('game-c2-262.json', dict(executable=bind(elf), link=step, commands=[step], base=old['executable'],
           platformObject=new_platform, replacedPlatformObject=bind(old_platform), parallelGcThreads=4,
           acceptsEveryJava17Instance=True, physicalTested=False))


if __name__ == '__main__':
    main()
