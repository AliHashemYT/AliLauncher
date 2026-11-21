"""AliLauncher by AliHashemYT. Relink only the two experimental game targets."""
import json
import shutil
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, LLVM, bind, output, run, report


def receipt(name):
    return json.loads((ROOT/'artifacts'/name).read_text(encoding='utf8'))


def swap(items, old, new):
    assert items.count(str(old))==1, str(old)
    items[items.index(str(old))]=str(new)


def edit_once(text, old, new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def game25():
    g=receipt('minecraft263-game253.json')
    fix=receipt('transient254.json')
    boot=fix['jar']
    for row in [boot,g['executable'],*fix['sources']]:
        assert bind(row['path'])==row
    out=output('minecraft263-game254')
    base=Path(g['executable']['path']).parent
    identity='alilauncher-minecraft263-v254-'+boot['sha256'][:16]
    inputs=[r.copy() for r in g['preflight']]
    item=next(r for r in inputs if r['target']=='/app0/game263/boot.jar')
    assert item['file']==fix['baseline']
    item['file']=boot
    for name in ['java25_identity.h','sdl_probe_identity.h','early.h']:
        text=(base/name).read_text(encoding='utf8').replace(g['buildId'],identity)
        if name=='java25_identity.h':
            prev=fix['baseline']
            text=edit_once(text,f"{prev['bytes']}ULL,\"{prev['sha256']}\"",f"{boot['bytes']}ULL,\"{boot['sha256']}\"")
        (out/name).write_text(text,encoding='utf8')
    link=list(g['commands'][-1]['command'])
    steps=[]
    for row in g['commands']:
        c=list(row['command'])
        if '-c' not in c:continue
        src=Path(c[c.index('-c')+1])
        if src.name not in ('game_main.cpp','game-graphics.c'):continue
        obj=Path(c[c.index('-o')+1])
        shutil.copyfile(src,out/src.name)
        swap(c,src,out/src.name);swap(c,obj,out/obj.name)
        c[1:1]=['-I',str(out)]
        steps.append(run(c,out,'compile-'+obj.stem))
        swap(link,obj,out/obj.name)
    assert len(steps)==2
    elf=out/'game263.elf'
    swap(link,g['executable']['path'],elf)
    steps.append(run(link,out,'link-game263'))
    data=elf.read_bytes()
    assert identity.encode() in data and boot['sha256'].encode() in data and g['buildId'].encode() not in data
    report('minecraft263-game254.json',dict(executable=bind(elf),preflight=inputs,buildId=identity,
        outputDirectory=str(out),recipe=bind(__file__),commands=steps,physicalTested=False))


def game17():
    old=receipt('game-c2-253.json')
    core_path=receipt('alilauncher-c2-runtime252.json')['patchedCore']
    assert bind(core_path['path'])==core_path and bind(old['executable']['path'])==old['executable']
    core=json.loads(Path(core_path['path']).read_text(encoding='utf8'))
    out=output('alilauncher-c2-game254')
    link=list(old['link']['command'])
    original=next(p for p in link if p.endswith('embedded-c2.a'))
    archive=out/'embedded-c2.a'
    shutil.copyfile(original,archive)
    probes=[
        ('share-prims-jni.o','static jint JNI_CreateJavaVM_inner(JavaVM **vm, void **penv, void *args) {',
         'ali_c2_vm_phase("JNI inner entered");'),
        ('share-runtime-thread.o','static void orbis_vm_phase(const char* text) {','ali_c2_vm_phase(text);')]
    steps=[]
    for member,anchor,body in probes:
        unit=next(u for u in core['units'] if u['member']==member)
        assert bind(unit['source']['path'])==unit['source']
        text=Path(unit['source']['path']).read_text(encoding='utf8')
        src=out/Path(unit['source']['path']).name
        src.write_text('extern "C" void ali_c2_vm_phase(const char*);\n'+edit_once(text,anchor,anchor+'\n  '+body),encoding='utf8')
        c=list(unit['command']);c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(out/member)
        steps.append(run(c,out,'compile-'+member))
    steps.append(run([LLVM/'llvm-ar.exe','r',archive,*[out/m for m,_,_ in probes]],out,'archive'))
    swap(link,original,archive)
    original=next(p for p in link if p.endswith('zero_bootstrap_gpu.o'))
    source=Path(original).with_suffix('.cpp')
    c=next(list(s['command']) for s in receipt('native-launcher-build-2.27-v8.json')['commands'] if any(x.endswith('zero_bootstrap_gpu.cpp') for x in s['command']))
    original_dir=Path(c[c.index('-c')+1]).parent
    text=source.read_text(encoding='utf8')
    text=edit_once(text,'mark("C1 JNI_CreateJavaVM begin");','mark("C2 JNI_CreateJavaVM begin");')
    text=edit_once(text,'mark("C1 JNI_CreateJavaVM returned");','mark("C2 JNI_CreateJavaVM returned");')
    text+='\nextern "C" void ali_c2_vm_phase(const char* stage) { mark(stage); }\n'
    src=out/source.name
    src.write_text(text,encoding='utf8')
    c[1:1]=['-I',str(source.parent),'-I',str(original_dir)]
    c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(out/'bootstrap.o')
    steps.append(run(c,out,'compile-bootstrap'))
    swap(link,original,out/'bootstrap.o')
    elf=out/'game-c2.elf';swap(link,old['executable']['path'],elf)
    steps.append(run(link,out,'link-c2-game'))
    report('game-c2-254.json',dict(executable=bind(elf),link=steps[-1],commands=steps,
                                 physicalTested=False,vmPolicyChanged=False))


if __name__=='__main__':
    {'c2':game17,'26.3':game25}[sys.argv[1]]()
