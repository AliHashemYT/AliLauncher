"""AliLauncher by AliHashemYT. Relink the embedded C2 and Java 25 game targets."""
from pathlib import Path
import json
import runpy
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent/'mega254/build_games.py'))
receipt, swap, edit = (helpers[k] for k in ('receipt','swap','edit_once'))


def game25():
    old = receipt('minecraft263-game255.json')
    desktop = receipt('desktop256.json')
    out = output('minecraft263-game256')
    image = desktop['image']
    assert bind(image['path']) == image and old['preflight'][0]['file'] == desktop['base']
    base = Path(old['outputDirectory'])
    identity = 'alilauncher-minecraft263-v256-' + image['sha256'][:16]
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
    report('minecraft263-game256.json',dict(executable=bind(elf),outputDirectory=str(out),recipe=bind(__file__),
           preflight=inputs,buildId=identity,commands=steps,physicalTested=False))


def game17():
    old = receipt('game-c2-255.json')
    manifest = receipt('alilauncher-c2-runtime252.json')['patchedCore']
    assert bind(manifest['path']) == manifest
    core = json.loads(Path(manifest['path']).read_text())
    old_dir = Path(old['executable']['path']).parent
    first_dir = Path(receipt('game-c2-253.json')['executable']['path']).parent
    out = output('alilauncher-c2-game256')
    steps,objects = [],[]
    for member in ('os-posix-os_posix.o','os-orbis-os_orbis.o','share-runtime-arguments.o'):
        unit = next(u for u in core['units'] if u['member']==member)
        source = Path(unit['source']['path'])
        assert bind(source) == unit['source']
        cmd = list(unit['command'])
        if member=='os-posix-os_posix.o':
            # Keep the existing static native registration hooks from 2.53.
            source = first_dir/'os_posix.cpp'
            assert bind(source)['sha256']=='ef5b4506d1911a5a4101d642826097ed45db00f26fa81dcc20e8f495d9710307'
            cmd[1:1] = ['-I',str(HERE.parent/'openjdk')]
        elif member=='share-runtime-arguments.o':
            source = old_dir/'arguments.cpp'
            assert bind(source)['sha256']=='5c1dba0489bf7dfd59704227f70f248c76508fd8cada6564db44e7a83699d760'
        text = source.read_text(encoding='utf8')
        if member=='share-runtime-arguments.o':
            text = edit(text,'C2 255 options entered','C2 256 options entered')
            anchor = 'const JavaVMOption* option = args->options + index;'
            start = text.index('jint Arguments::parse_each_vm_init_arg(')
            end = text.index('\n}', start)
            body = edit(text[start:end],anchor,anchor+"""
    if (origin == JVMFlagOrigin::COMMAND_LINE) {
      char event[64];
      jio_snprintf(event, sizeof(event), "C2 option %d of %d", index + 1, args->nOptions);
      ali_c2_vm_phase(event);
    }""")
            text = text[:start]+body+text[end:]
            anchor = 'result = finalize_vm_init_args(patch_mod_javabase);'
            text = edit(text,anchor,'ali_c2_vm_phase("C2 finalizing VM options");\n  '+anchor)
        else:
            text = edit(text,'#include "orbis_stat.hpp"' if member.startswith('os-posix') else '# include "orbis_stat.hpp"',
                        '#include "embedded_stat.hpp"')
        generated = out/source.name
        generated.write_text(text,encoding='utf8')
        obj = out/member
        cmd[1:1] = ['-I',str(HERE),'-I',str(Path(unit['source']['path']).parent)]
        cmd[cmd.index('-c')+1] = str(generated)
        cmd[cmd.index('-o')+1] = str(obj)
        steps.append(run(cmd,out,'compile-'+obj.stem))
        objects.append(obj)
    link = list(old['link']['command'])
    original = next(s for s in link if s.endswith('embedded-c2.a'))
    archive = out/'embedded-c2.a'
    shutil.copyfile(original,archive)
    steps.append(run([LLVM/'llvm-ar.exe','r',archive,*objects],out,'update-archive'))
    swap(link,original,archive)
    elf = out/'game-c2.elf'
    swap(link,old['executable']['path'],elf)
    steps.append(run(link,out,'link-c2'))
    verify = run([LLVM/'llvm-objdump.exe','-d','--disassemble-symbols=_ZN2os4statEPKcP4stat',elf],out,'check-linked-stat-delegation')
    asm = Path(verify['log']['path']).read_text()
    assert '<stat>' in asm and 'jmp' in asm and '%rsi' not in asm and 'callq' not in asm
    steps.append(verify)
    report('game-c2-256.json',dict(executable=bind(elf),link=steps[-2],commands=steps,
           vmPolicyChanged=False,physicalTested=False,statContract=bind(HERE/'embedded_stat.hpp')))


if __name__=='__main__':
    {'c2':game17,'26.3':game25}[sys.argv[1]]()
