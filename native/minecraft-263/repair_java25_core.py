"""Repair only actual failed Java25 units; keep the complete first inventory."""
from common import *
import subprocess,re
base=json.loads((ROOT/'artifacts/java25-orbis-core-v1.json').read_text(encoding='utf8'))
out=output('java25-orbis-core-repair');rows=[];excluded=[];commands=[]
for row in base['units']:
    src=Path(row['source']['path']);normalized=src.as_posix()
    if src.name=='jvmciCodeInstaller_x86.cpp' or '/gc/shared/c2/' in normalized:
        assert row['exitCode']!=0;excluded.append(dict(source=row['source'],reason='Explicit upstream JvmFeatures.gmk exclusion for no-JVMCI/no-C2'));continue
    if row['exitCode']==0:
        assert bind(row['object']['path'])==row['object'];rows.append(row);continue
    text=src.read_text(encoding='utf8');target=out/src.name
    if src.name=='osThread_bsd.cpp':
        assert text.count('_pthread_id(nullptr)')==1;text=text.replace('_pthread_id(nullptr)','_pthread_id(0)')
    elif src.name=='attachListener_posix.cpp':
        # Do not accept debugger peer credentials without a native credential API.
        # Missing optional attach support is explicit, not an auth bypass.
        text='#include <errno.h>\n#include <sys/types.h>\nstatic int ali263_getpeereid(int,uid_t*,gid_t*) { errno=ENOTSUP; return -1; }\n'+text
        assert text.count('::getpeereid(')==1;text=text.replace('::getpeereid(','ali263_getpeereid(')
    elif src.name=='os_perf_bsd.cpp':text=(HERE/'java25_optional_perf.cpp').read_text(encoding='utf8')
    elif src.name!='abstract_vm_version.cpp':raise AssertionError('Unreviewed failure '+str(src))
    target.write_text(text,encoding='utf8');obj=out/(src.stem+'.o');cmd=list(row['command'])
    if src.name=='abstract_vm_version.cpp':cmd[1:1]=['-DJVM_VARIANT="client"']
    cmd[cmd.index('-c')+1]=str(target);cmd[cmd.index('-o')+1]=str(obj)
    new=run(cmd,out,src.stem,240);new.update(source=bind(target),upstreamSource=row['source'])
    if not new['exitCode']:new['object']=bind(obj)
    rows.append(new)
archive=None;combined=None
if all(r['exitCode']==0 for r in rows):
    platform=json.loads((ROOT/'artifacts/java25-orbis-platform-v5.json').read_text(encoding='utf8'))
    objects=[x['object'] for x in rows]+[platform['commands'][2]['object']]
    rsp=out/'archive.rsp';rsp.write_text('\n'.join('"'+r['path'].replace('\\','/')+'"' for r in objects),encoding='utf8')
    ar=out/'libhotspot25-orbis-core.a';c=run([LLVM/'llvm-ar.exe','rcs',ar,'@'+str(rsp)],out,'archive-core');commands.append(c)
    if not c['exitCode']:
        archive=bind(ar);dest=out/'combined-hotspot25.o'
        c=run([LLVM/'ld.lld.exe','-m','elf_x86_64','-r','--whole-archive',ar,'--no-whole-archive','-o',dest],out,'coalesce-real-JDK25-core',600);commands.append(c)
        if not c['exitCode']:
            combined=bind(dest);c=run([LLVM/'llvm-nm.exe','-u',dest],out,'remaining-native-link-requirements');commands.append(c)
report('java25-orbis-core-v2.json',dict(schema=1,status='compiled_JDK25_core_inventory_not_a_runnable_VM',outputDirectory=str(out),
    baseline=bind(ROOT/'artifacts/java25-orbis-core-v1.json'),units=rows,excludedUnits=excluded,commands=commands,
    successfulUnits=sum(r['exitCode']==0 for r in rows),failedUnits=sum(r['exitCode']!=0 for r in rows),archive=archive,combinedRelocatable=combined,
    unsupportedSystemWidePerfCountersReturnErrors=True,externalDebuggerAttachUnavailable=True,java17VmObjectsReused=0,
    linkedRunnableJvm=False,java25ClassLibraryPorted=False,consoleJava25Executed=False,minecraft263Executed=False))
