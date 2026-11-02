"""Compile real enabled HotSpot management service units in an isolated profile.

This is component bring-up, not a compatible VM rebuild. Never mix these objects
into the old feature-disabled VM or upload the held GPU1.26 package.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];SOURCE=ROOT/'.deps/openjdk17-bsd';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as file:sha=hashlib.file_digest(file,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/hotspot-management-services-v3.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-management-services-v3')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    profile_path=ROOT/'artifacts/openjdk-native-compile.json';profile=json.loads(profile_path.read_text())
    unit=next(row for row in profile['hotspot'] if row['source']=='src/hotspot/share/services/management.cpp')
    command=unit['command'];assert command.count('-DINCLUDE_MANAGEMENT=0')==command.count('-DINCLUDE_SERVICES=0')==1
    assert profile['sourceCommit']==PIN
    tree=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'ls-tree','-r',PIN],text=True)
    blobs={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2] for line in tree.splitlines()}
    sources=['management','classLoadingService','threadService','runtimeService','memoryService','memoryManager','memoryPool','lowMemoryDetector','gcNotifier','diagnosticFramework','diagnosticCommand','diagnosticArgument','writeableFlags','heapDumper','attachListener']
    records=[]
    def compile_one(name):
        source=SOURCE/'src/hotspot/share/services'/(name+'.cpp');relative=source.relative_to(SOURCE).as_posix()
        raw=source.read_bytes().replace(b'\r\n',b'\n');blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert blobs[relative]==blob
        compiled_source=source
        if name=='management':
            text=source.read_text()
            registration='  DCmdFactory::register_DCmdFactory(new DCmdFactoryImpl<NMTDCmd>(full_export, true, false));'
            assert text.count(registration)==1
            text=text.replace(registration,'#if INCLUDE_NMT\n'+registration+'\n#endif // INCLUDE_NMT')
            compiled_source=out/'management-nmt-guard.cpp';compiled_source.write_text(text)
        obj=out/(name+'.o');cmd=[arg.replace('-DINCLUDE_MANAGEMENT=0','-DINCLUDE_MANAGEMENT=1').replace('-DINCLUDE_SERVICES=0','-DINCLUDE_SERVICES=1') for arg in command]
        cmd[cmd.index('-c')+1]=str(compiled_source);cmd[cmd.index('-o')+1]=str(obj);cmd.insert(1,'-H')
        env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
        result=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr)
        inputs=[binding(source),binding(compiled_source),binding(cmd[0])]
        for line in result.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match:
                dep=Path(match[1]).resolve();inputs.append(binding(dep))
                if dep.is_relative_to(SOURCE):
                    data=dep.read_bytes().replace(b'\r\n',b'\n');actual=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
                    assert blobs[dep.relative_to(SOURCE).as_posix()]==actual,str(dep)
        return dict(name=name,source=binding(source),sourceGitBlob=blob,compiledSource=binding(compiled_source),nmtRegistrationGuardAdded=(name=='management'),command=cmd,exitCode=result.returncode,log=binding(log),object=binding(obj) if result.returncode==0 else None,inputs=inputs,errors=[line for line in result.stderr.splitlines() if 'error:' in line][:8])
    with ThreadPoolExecutor(max_workers=4) as pool:
        for record in pool.map(compile_one,sources):
            records.append(record);print(record['name']+': '+('compiled' if record['exitCode']==0 else 'blocked'),flush=True)
    management=next(row for row in records if row['name']=='management');backend=False;inspection={}
    if management['object']:
        tool=LLVM/'llvm-objdump.exe';symbol='_ZN10Management17get_jmm_interfaceEi'
        text=subprocess.check_output([str(tool),'--disassemble-symbols='+symbol,management['object']['path']],text=True);log=out/'enabled-jmm-disassembly.txt';log.write_text(text)
        # Unlike the old unconditional NULL return, enabled upstream code tests
        # JMM_VERSION3 and selects its real interface table on the matching path.
        backend='20030000' in text.lower() and 'lea' in text and symbol in text
        inspection=dict(disassembly=binding(log),tool=binding(tool),version3ConditionalInterfaceReturnObserved=backend)
    inputs={}
    for record in records:
        for row in record['inputs']:inputs[row['path']]=row
    for path in (__file__,profile_path,ROOT/'artifacts/gpu-management-1.26-held.json',ROOT/'artifacts/gpu-management-1.26-withdrawal.json'):
        row=binding(path);inputs[row['path']]=row
    report=dict(schema=1,status='management_service_components_compiled_vm_rebuild_required' if all(row['exitCode']==0 for row in records) and backend else 'management_service_component_compile_blockers',
        sourceCommit=PIN,outputDirectory=str(out),featureProfile=dict(INCLUDE_MANAGEMENT=1,INCLUDE_SERVICES=1),units=records,
        compiled=sum(row['exitCode']==0 for row in records),selected=len(records),realManagementInterfaceCodeCompiled=backend,inspection=inspection,
        inputs=list(inputs.values()),completeVmRebuilt=False,oldFeatureDisabledObjectsMixed=False,strictLinked=False,packaged=False,consoleTested=False,nativePlay=False,
        nextGate='Rebuild the full VM and existing Orbis overlays under one consistent enabled feature profile; resolve platform/service dependencies, strict-link and validate initialization/GC/thread accounting before creating a new console package.',
        scope='Pinned upstream HotSpot services compiled with management/services enabled; management.cpp privately guards registration of the disabled NMT diagnostic command. This does not enable the existing VM, prove feature-profile ABI consistency, initialize counters or establish console compatibility.')
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],compiled=report['compiled'],selected=report['selected'],realJmmCode=backend,report=str(target))))

if __name__=='__main__':main()
