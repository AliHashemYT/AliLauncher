"""Build JDK25's real AMD64 copy/safe-fetch assembly and Orbis OS additions."""
from common import *
core=json.loads((ROOT/'artifacts/java25-orbis-core-v3.json').read_text(encoding='utf8'))
base=json.loads((ROOT/'artifacts/java25-orbis-extended-v1.json').read_text(encoding='utf8'))
out=output('java25-orbis-assembly');flags=base['units'][0]['command'];flags=flags[:flags.index('-c')];commands=[];objects=[]
for source in [HERE/'java25_platform_extras.cpp',ROOT/'native/openjdk/orbis_os_bridge.cpp']:
    obj=out/(source.stem+'.o');r=run([*flags,'-c',source,'-o',obj],out,source.stem,240);commands.append(r)
    if r['exitCode']==0:objects.append(bind(obj))
for name in ['bsd_x86_64.S','safefetch_bsd_x86_64.S']:
    source=SOURCE/'src/hotspot/os_cpu/bsd_x86'/name;obj=out/(name+'.o')
    r=run([LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-g','-fPIC','-DAMD64','-D_LP64','-I',SOURCE/'src/hotspot/os/bsd',
        '-c',source,'-o',obj],out,name);commands.append(r)
    if r['exitCode']==0:objects.append(bind(obj))
combined=None
if all(x['exitCode']==0 for x in commands):
    dest=out/'hotspot25-platform-combined.o'
    r=run([LLVM/'ld.lld.exe','-m','elf_x86_64','-r',core['combined']['path'],*[r['path'] for r in objects],'-o',dest],out,'link-core-assembly-and-platform',600);commands.append(r)
    if not r['exitCode']:
        combined=bind(dest);commands.append(run([LLVM/'llvm-nm.exe','-C','-u',dest],out,'remaining-native-dependencies'))
report('java25-orbis-assembly-v1.json',dict(schema=1,status='Java25_assembly_and_platform_link_not_a_running_VM',
    outputDirectory=str(out),baseline=bind(ROOT/'artifacts/java25-orbis-core-v3.json'),commands=commands,objects=objects,combined=combined,
    threadCpuClocksSupported=False,rssMeasured=False,pretouchDelegatesToGeneric=True,
    java17VmObjectsReused=0,linkedRunnableJvm=False,java25ClassLibraryPorted=False,consoleJava25Executed=False))
