"""AliLauncher by AliHashemYT. 2.58 native fixes found from the 2.57 PS4 runs.

26.3 (run j25-2955218747, code 92 at configure-java25, gate.image 92): the Java 25 VM's
validate_image() compares the runtime image with a hard-coded pinned_image_bytes
(41465544, the 2.55 image). 2.56/2.57 changed the image without rebuilding that unit.
Recompile only java25-hotspot-primitives.o with the real size, and fail the build if the
pinned value ever differs from the packaged image again.

C2 (run 1797145927846616): Minecraft Main threw "VerifyError: Could not link verifier".
HotSpot looks for libverify by file name, which the statically linked C2 runtime does
not have. Apply the static resolver the Java 17 C1 VM already uses (legacy-verifier-v1)
and link the same genuine OpenJDK 17 check_code object."""
from pathlib import Path
import json
import re
import runpy
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent/'mega254/build_games.py'))
receipt, swap, edit = (helpers[k] for k in ('receipt','swap','edit_once'))
extract_function = runpy.run_path(str(HERE.parent/'openjdk/prepare-source.py'))['extract_function']


def checked(cmd,out,label):
    row = run(cmd,out,label)
    assert not row['exitCode'], row['log']['path']
    return row


def game25():
    old = receipt('minecraft263-game257.json')
    desktop = receipt('desktop257.json')
    image = desktop['image']
    assert bind(image['path']) == image and old['preflight'][0]['file'] == image
    out = output('minecraft263-game258')
    steps = []
    # 1. The VM's own image gate.
    build = receipt('minecraft263-game-build-v1.json')
    compile_prim = next(c['command'] for c in build['commands'] if '-c' in c['command'] and
                        Path(c['command'][c['command'].index('-c')+1]).name == 'java25-hotspot-primitives.cpp')
    src = Path(compile_prim[compile_prim.index('-c')+1])
    text = src.read_text(encoding='utf8')
    pinned = re.findall(r'const uint64_t pinned_image_bytes = (\d+)ULL;', text)
    assert pinned == ['41465544'], pinned
    patched = out/'java25-hotspot-primitives.cpp'
    patched.write_text(edit(text,'const uint64_t pinned_image_bytes = 41465544ULL;',
                            f"const uint64_t pinned_image_bytes = {image['bytes']}ULL;"),encoding='utf8')
    prim = out/'java25-hotspot-primitives.o'
    cmd = list(compile_prim)
    cmd[cmd.index('-c')+1] = str(patched)
    cmd[cmd.index('-o')+1] = str(prim)
    steps.append(checked(cmd,out,'compile-image-gate-primitives'))
    link = list(old['commands'][-1]['command'])
    original = next(s for s in link if s.endswith('libhotspot25-game.a'))
    archive = out/'libhotspot25-game.a'
    shutil.copyfile(original,archive)
    members = checked([LLVM/'llvm-ar.exe','t',archive],out,'archive-members')
    assert 'java25-hotspot-primitives.o' in Path(members['log']['path']).read_text().split()
    steps.append(checked([LLVM/'llvm-ar.exe','r',archive,prim],out,'replace-primitives'))
    swap(link,original,archive)
    # 2. Identity headers and the two game units, as in 2.57.
    base = Path(old['outputDirectory'])
    identity = 'alilauncher-minecraft263-v258-' + image['sha256'][:16]
    for name in ('early.h','java25_identity.h','sdl_probe_identity.h'):
        (out/name).write_text((base/name).read_text(encoding='utf8').replace(old['buildId'],identity),encoding='utf8')
    units = 0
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
        steps.append(checked(cmd,out,'compile-'+obj.stem))
        swap(link,obj,out/obj.name)
        units += 1
    assert units == 2
    elf = out/'game263.elf'
    swap(link,old['executable']['path'],elf)
    steps.append(checked(link,out,'link-game263'))
    data = elf.read_bytes()
    assert identity.encode() in data and image['sha256'].encode() in data
    # 3. Predictive gate: the linked validate_image must compare against the packaged size.
    dis = checked([LLVM/'llvm-objdump.exe','-d','--no-show-raw-insn',
                   '--disassemble-symbols=_ZN12_GLOBAL__N_114validate_imageEPKcmPm',elf],out,'check-linked-image-gate')
    asm = Path(dis['log']['path']).read_text().lower()
    assert hex(image['bytes']) in asm and hex(41465544) not in asm, 'linked image gate does not match the packaged image'
    steps.append(dis)
    inputs = old['preflight']
    report('minecraft263-game258.json',dict(executable=bind(elf),outputDirectory=str(out),recipe=bind(__file__),
           preflight=inputs,buildId=identity,commands=steps,pinnedImageBytes=image['bytes'],physicalTested=False))


def c2():
    old = receipt('game-c2-256.json')
    assert bind(old['executable']['path']) == old['executable']
    manifest = receipt('alilauncher-c2-runtime252.json')['patchedCore']
    assert bind(manifest['path']) == manifest
    core = json.loads(Path(manifest['path']).read_text())
    unit = next(u for u in core['units'] if u['member']=='share-classfile-verifier.o')
    source = Path(unit['source']['path'])
    assert bind(source) == unit['source']
    out = output('alilauncher-c2-game258')
    steps = []
    text = source.read_text(encoding='utf8')
    signature = 'static verify_byte_codes_fn_t verify_byte_codes_fn()'
    original = extract_function(text,signature)
    assert 'dll_locate_lib' in original and text.count(original) == 1
    prototype = 'extern "C" jboolean VerifyClassForMajorVersion(JNIEnv*, jclass, char*, jint, jint);\n'
    replacement = signature+' {\n  return &VerifyClassForMajorVersion;\n}'
    generated = out/'verifier.cpp'
    generated.write_text(text.replace(original,prototype+replacement),encoding='utf8')
    obj = out/unit['member']
    cmd = list(unit['command'])
    cmd[1:1] = ['-I',str(source.parent)]
    cmd[cmd.index('-c')+1] = str(generated)
    cmd[cmd.index('-o')+1] = str(obj)
    steps.append(checked(cmd,out,'compile-static-verifier-hook'))
    verifier = receipt('legacy-verifier-reference-v1.json')['targetObject']
    assert bind(verifier['path']) == verifier  # genuine OpenJDK 17 check_code.c for Orbis (C1 uses it)
    link = list(old['link']['command'])
    original_archive = next(s for s in link if s.endswith('embedded-c2.a'))
    archive = out/'embedded-c2.a'
    shutil.copyfile(original_archive,archive)
    shutil.copyfile(verifier['path'],out/'check_code-orbis.o')
    steps.append(checked([LLVM/'llvm-ar.exe','r',archive,obj,out/'check_code-orbis.o'],out,'update-archive'))
    swap(link,original_archive,archive)
    elf = out/'game-c2.elf'
    swap(link,old['executable']['path'],elf)
    steps.append(checked(link,out,'link-c2'))
    symbols = checked([LLVM/'llvm-nm.exe','--defined-only',elf],out,'final-symbols')
    names = Path(symbols['log']['path']).read_text()
    assert re.search(r'\bT VerifyClassForMajorVersion$',names,re.M) and 'JVM_GetMethodIxByteCode' in names
    steps.append(symbols)
    # The 2.56 stat repair must survive the relink.
    stat = checked([LLVM/'llvm-objdump.exe','-d','--disassemble-symbols=_ZN2os4statEPKcP4stat',elf],out,'check-linked-stat-delegation')
    asm = Path(stat['log']['path']).read_text()
    assert '<stat>' in asm and 'jmp' in asm and 'callq' not in asm
    report('game-c2-258.json',dict(executable=bind(elf),link=steps[2],commands=steps,legacyVerifier=verifier,
           base=old['executable'],vmPolicyChanged=False,physicalTested=False))


if __name__=='__main__':
    {'26.3':game25,'c2':c2}[sys.argv[1]]()
