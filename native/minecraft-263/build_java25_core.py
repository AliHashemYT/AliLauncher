"""Full selected C1/Serial VM compilation inventory with actual Java25 sources.

An archive of components is not a runnable JVM. No Java17 VM objects are reused.
Source filtering follows the pinned JvmFeatures/CompileJvm exclusions for an
x86_64 C1, SerialGC, no-CDS/JFR/JVMTI/C2 configuration.
"""
from common import *
from concurrent.futures import ThreadPoolExecutor
import subprocess
base=json.loads((ROOT/'artifacts/java25-orbis-extended-v1.json').read_text(encoding='utf8'))
platform=json.loads((ROOT/'artifacts/java25-orbis-platform-v5.json').read_text(encoding='utf8'))
assert all(x['exitCode']==0 for x in platform['commands'])
out=output('java25-orbis-core');flags=base['units'][0]['command'];flags=flags[:flags.index('-c')]
excluded_dirs={'opto','libadt','jvmci','cds','jfr','zero','adlc'}
excluded_files={'bcEscapeAnalyzer.cpp','ciTypeFlow.cpp','vmStructs.cpp','jniCheck.cpp','classLoaderDataShared.cpp','classLoaderExt.cpp','systemDictionaryShared.cpp','trainingData.cpp','aotCodeCache.cpp','compilerEvent.cpp'}
excluded_files.update('jvmtiGetLoadedClasses.cpp jvmtiThreadState.cpp jvmtiExtensions.cpp jvmtiImpl.cpp jvmtiManageCapabilities.cpp jvmtiRawMonitor.cpp jvmtiUtil.cpp jvmtiTrace.cpp jvmtiCodeBlobEvents.cpp jvmtiEnv.cpp jvmtiRedefineClasses.cpp jvmtiEnvBase.cpp jvmtiEnvThreadState.cpp jvmtiTagMap.cpp jvmtiEventController.cpp evmCompat.cpp jvmtiExport.cpp jvmtiClassFileReconstituter.cpp jvmtiTagMapTable.cpp jvmtiAgent.cpp jvmtiAgentList.cpp'.split())
disabled_gc={'g1','parallel','z','shenandoah','epsilon'}
src=SOURCE/'src/hotspot';candidates=[]
for directory in ['share','cpu/x86','os/bsd','os/posix','os_cpu/bsd_x86']:
    for p in (src/directory).rglob('*.cpp'):
        rel=p.relative_to(src);parts=set(rel.parts)
        if parts&excluded_dirs or p.name in excluded_files:continue
        if p.name.startswith(('c2_','runtime_')) or 'x86_32' in p.name:continue
        if 'gc' in parts and parts&disabled_gc:continue
        candidates.append(p)
known={}
for row in base['units']:
    if row['exitCode']==0:
        rel=Path(row['source']['path'])
        if rel.is_relative_to(src):known[rel.as_posix()]=row
        elif rel.name=='os_bsd_x86.cpp':known[(src/'os_cpu/bsd_x86/os_bsd_x86.cpp').as_posix()]=row
known[(src/'os/bsd/os_bsd.cpp').as_posix()]=platform['commands'][0]
known[(src/'os/posix/os_posix.cpp').as_posix()]=platform['commands'][1]
def compile_one(p):
    if p.as_posix() in known:
        row=dict(known[p.as_posix()]);assert bind(row['object']['path'])==row['object'];row['reusedActualJdk25Object']=True;return row
    relative=p.relative_to(src).as_posix();obj=out/(relative.replace('/','-')[:-4]+'.o')
    command=list(map(str,[*flags,'-c',p,'-o',obj]));log=obj.with_suffix('.log')
    try:
        r=subprocess.run(command,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=240);code=r.returncode;text=r.stdout+r.stderr
    except subprocess.TimeoutExpired as e:code=124;text='Compiler timeout: '+str(e)
    log.write_text(text,encoding='utf8');row=dict(command=command,exitCode=code,source=bind(p),log=bind(log))
    if code==0:row['object']=bind(obj)
    return row
rows=[]
with ThreadPoolExecutor(max_workers=3) as pool:
    for row in pool.map(compile_one,sorted(set(candidates))):
        rows.append(row)
        if len(rows)%25==0:print('JDK25 units',len(rows),'/',len(candidates),'failed',sum(x['exitCode']!=0 for x in rows),flush=True)
objects=[r['object'] for r in rows if not r['exitCode']]+[platform['commands'][2]['object']]
rsp=out/'archive.rsp';archive=out/'libhotspot25-orbis-components.a'
rsp.write_text('\n'.join('"'+x['path'].replace('\\','/')+'"' for x in objects),encoding='utf8')
ar=run([LLVM/'llvm-ar.exe','rcs',archive,'@'+str(rsp)],out,'archive-compiled-components');assert not ar['exitCode']
report('java25-orbis-core-v1.json',dict(schema=1,status='actual_full_selected_JDK25_compile_inventory_not_linked_VM',
    outputDirectory=str(out),sourceCommit=base['sourceCommit'],units=rows,archive=bind(archive),archiveCommand=ar,
    sourceFilter=dict(excludedDirs=sorted(excluded_dirs),excludedFiles=sorted(excluded_files),disabledCollectors=sorted(disabled_gc),x86_32Excluded=True),
    successfulUnits=sum(r['exitCode']==0 for r in rows),failedUnits=sum(r['exitCode']!=0 for r in rows),
    java17VmObjectsReused=0,linkedJvm=False,java25ClassLibraryPorted=False,jniCreateJavaVM25Executed=False,
    consoleTested=False,minecraft263Executed=False,existingRuntimeChanged=False))
