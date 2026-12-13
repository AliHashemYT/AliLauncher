"""AliLauncher by AliHashemYT. Relink the Java 25 game target against the 2.57 image (C2 unchanged from 2.56)."""
from pathlib import Path
import runpy
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent/'mega254/build_games.py'))
receipt, swap, edit = (helpers[k] for k in ('receipt','swap','edit_once'))


def game25():
    old = receipt('minecraft263-game256.json')
    desktop = receipt('desktop257.json')
    out = output('minecraft263-game257')
    image = desktop['image']
    assert bind(image['path']) == image and old['preflight'][0]['file'] == desktop['base']
    base = Path(old['outputDirectory'])
    identity = 'alilauncher-minecraft263-v257-' + image['sha256'][:16]
    for name in ('early.h','java25_identity.h','sdl_probe_identity.h'):
        text = (base/name).read_text(encoding='utf8').replace(old['buildId'],identity)
        if name == 'java25_identity.h':
            def pair(r): return f"{r['bytes']}ULL,\"{r['sha256']}\""
            text = edit(text,pair(desktop['base']),pair(image))
        (out/name).write_text(text,encoding='utf8')
    link = list(old['commands'][-1]['command'])
    steps = []
    for step in old['commands']:
        cmd = list(step['command'])
        if '-c' not in cmd: continue
        src = Path(cmd[cmd.index('-c')+1])
        if src.name not in ('game_main.cpp','game-graphics.c'): continue
        obj = Path(cmd[cmd.index('-o')+1])
        shutil.copyfile(src,out/src.name)
        cmd[1:1] = ['-I',str(out)]
        swap(cmd,src,out/src.name)
        swap(cmd,obj,out/obj.name)
        steps.append(run(cmd,out,'compile-'+obj.stem))
        swap(link,obj,out/obj.name)
    assert len(steps)==2
    elf = out/'game263.elf'
    swap(link,old['executable']['path'],elf)
    steps.append(run(link,out,'link-game263'))
    data = elf.read_bytes()
    assert identity.encode() in data and image['sha256'].encode() in data and desktop['base']['sha256'].encode() not in data
    inputs = old['preflight']
    inputs[0]['file'] = image
    report('minecraft263-game257.json',dict(executable=bind(elf),outputDirectory=str(out),recipe=bind(__file__),
           preflight=inputs,buildId=identity,commands=steps,physicalTested=False))


if __name__=='__main__':
    game25()
