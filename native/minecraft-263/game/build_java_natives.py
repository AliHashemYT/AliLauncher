"""Compile matching Java25 management JNI, never reuse Java17 JMM layouts.

AliLauncher — created and maintained by AliHashemYT. Native registration and
target execution are separate checks; compiled archives alone prove neither.
"""
import json,sys,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('java25-game-management');commands=[];units=[]
    modules=json.loads((ROOT/'artifacts/java25-game-modules-v1.json').read_text(encoding='utf8'))
    headers=Path(modules['outputDirectory'])/'headers/java.management'
    base=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
    generated=out/'include';generated.mkdir()
    text=(SOURCE/'src/java.base/share/native/include/classfile_constants.h.template').read_text(encoding='utf8')
    for a,b in [('MAJOR','69'),('MINOR','0')]:text=text.replace('@@VERSION_CLASSFILE_'+a+'@@',b)
    assert '@@' not in text;(generated/'classfile_constants.h').write_text(text,encoding='utf8')
    flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections','-fno-stack-protector','-D__ORBIS__=1','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-DLIBRARY_NAME=management','-isysroot',SDK,'-isystem',SDK/'include']
    for p in [generated,headers,Path(base['directory'])/'native-headers',SOURCE/'src/java.base/share/native/include',SOURCE/'src/java.base/unix/native/include',SOURCE/'src/hotspot/share/include',SOURCE/'src/hotspot/os/posix/include',SOURCE/'src/java.base/share/native/libjava',SOURCE/'src/java.base/unix/native/libjava',SOURCE/'src/java.management/share/native/libmanagement']:flags+=['-I',p]
    for p in sorted((SOURCE/'src/java.management/share/native/libmanagement').glob('*.c')):
        obj=out/(p.stem+'.o');r=run([LLVM/'clang.exe',*flags,'-c',p,'-o',obj],out,p.stem,180);commands.append(r)
        if r['exitCode']:raise RuntimeError(r['log']['path'])
        units.append(dict(source=bind(p),object=bind(obj)))
    archive=out/'libjava25-management.a';r=run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units]],out,'archive-management');commands.append(r);assert not r['exitCode']
    r=run([LLVM/'llvm-nm.exe','--defined-only','--extern-only','--format=posix',archive],out,'actual-exports');commands.append(r);assert not r['exitCode']
    names=sorted({x.split()[0] for x in Path(r['log']['path']).read_text(encoding='utf8').splitlines() if len(x.split())>=3 and x.split()[1]=='T' and x.split()[0].startswith(('Java_','JNI_OnLoad_')) and 'dynamic_management' not in x})
    required=set()
    for p in headers.glob('*.h'):required.update(re.findall(r'JNICALL\s+(Java_\w+)\s*\(',p.read_text(encoding='utf8')))
    assert not required-set(names),required-set(names)
    report('java25-game-management-v1.json',dict(schema=1,status='matching_Java25_management_JNI_compiled',sourceCommit=modules['sourceCommit'],outputDirectory=str(out),archive=bind(archive),symbols=names,units=units,commands=commands,allGeneratedHeaderBindingsPresent=True,jmmVersionFromJava25=True,consoleExecuted=False))
if __name__=='__main__':main()
