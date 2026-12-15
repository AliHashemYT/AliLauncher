"""AliLauncher by AliHashemYT. 2.69: game-c2.bin relinked with the 2.69 frontend objects, so it and eboot.bin
run the same launcher code. Only those objects change from the 2.67 link."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, bind, output, report, run


def main():
    old = json.loads((ROOT / 'artifacts/game-c2-267.json').read_text(encoding='utf8'))
    front = json.loads((ROOT / 'artifacts/frontend269.json').read_text(encoding='utf8'))
    assert bind(old['executable']['path']) == old['executable']
    out = output('alilauncher-c2-game269')
    print(out, flush=True)
    link = list(old['link']['command'])
    swapped = {}
    for old_front, new in front['replacements'].items():
        assert bind(new) == front['objects'][Path(new).name]
        # Several unrelated objects are called session.o, so that one is matched by its full path.
        mine = [a for a in link if (a == old_front if Path(new).name == 'session.o' else Path(a).name == Path(new).name)]
        assert len(mine) == 1, (new, mine)
        link[link.index(mine[0])] = new
        swapped[mine[0]] = new
    for new in front['added']:
        assert bind(new) == front['objects'][Path(new).name]
        link.insert(link.index(front['replacements'][[k for k in front['replacements'] if Path(k).name == 'frontend-ui.o'][0]]) + 1, new)
    elf = out / 'game-c2.elf'
    assert link.count(old['executable']['path']) == 1
    link[link.index(old['executable']['path'])] = str(elf)
    step = run(link, out, 'link-c2-269')
    data = elf.read_bytes()
    assert front['jar']['sha256'].encode() in data and b'runtime-c1.ini' in data
    assert b'-XX:ParallelGCThreads=4\0' in data and b'Which Minecraft do you want?' in data
    report('game-c2-269.json', dict(executable=bind(elf), link=step, commands=[step], base=old['executable'],
           replacements=swapped, physicalTested=False))


if __name__ == '__main__':
    main()
