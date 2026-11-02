"""GPU1.29 binds the corrected bootstrap module map and exact image gate."""
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,struct,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.29.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-management-session-1.29')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in inputs:inputs[key]=binding(p)
        value=inputs[key]
        if row:assert value['sha256']==row['sha256'] and ('bytes' not in row or value['bytes']==row['bytes']),str(p)
        return value
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.28.json');vm=read('hotspot-nio-init-v1.json');image=read('java-management-image-v2.json')
    assert vm['status']=='strict_linked_consistent_management_vm_candidate' and vm['realJmmCodeInFinalElf'] and vm['selected']==vm['compiled']==509
    assert vm['allVmMembersUseConsistentFeatures'] and not vm['oldFeatureDisabledVmObjectsRetained'] and vm['imageGateBytes']==image['runtimeImage']['bytes'] and vm['runtimeImage']==image['runtimeImage'] and vm['imageBuild']==bind(ROOT/'artifacts/java-management-image-v2.json')
    for report in (old,vm,image):
        for row in report['inputs']:bind(row['path'],row)
    old_actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual=dict(old_actual)
    primitive=next(u for u in vm['units'] if u['member']=='zero-hotspot-primitives.o');registry=next(u for u in vm['units'] if u['member']=='zero-builtin-registry.o')
    for key in ('preservedVmMemberHashes','preservedVmMemberHashesManifest','preservedVmMemberHashesManifest'):actual.pop(key,None)
    actual.update(status='compiled_consistent_management_gpu_registry_extension',hotspotArchive=vm['hotspotArchive'],registrySource=registry['source'],registryObject=registry['object'],
        imageGateSource=primitive['source'],imageGateObject=primitive['object'],runtimeImage=image['runtimeImage'],managementImageBuild=bind(ROOT/'artifacts/java-management-image-v2.json'),preservedVmMembers=0,reusedEnabledVmMembers=508,vmMembersRecompiled=509,managementFeatureBuild=bind(ROOT/'artifacts/hotspot-nio-init-v1.json'),
        tableSource=vm['tableSource'],tableObject=vm['tableObject'],nativeInitializationBuild=vm['nativeInitializationBuild'],nativeInitializationReference=vm['nativeInitializationReference'],nativeInitializationArchive=vm['nativeInitializationArchive'],addedNioBindings=vm['addedBindings'],baselineManagementBindingsPreserved=4340,baselineBindingsPreserved=4273,staticBindings=4347,scope='Actual VM rebuilt with management/services enabled in all509 members; no old disabled VM member retained. Historical STB/core provenance retained separately. Real JMM and exact three-module image gate compiled; optional attach disabled and CPU timing unsupported.',inputs=list(inputs.values()))
    actual_path=out/'management-enabled-runtime.json';actual_path.write_text(json.dumps(actual,indent=2)+'\n');actual_row=bind(actual_path)
    build_id=str(uuid.uuid4());identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    oldout=Path(old['outputDirectory'])
    header=(oldout/'zero_probe_inputs.h').read_text()
    assert header.count(old['runtimeImage']['sha256'])==1 and header.count(str(old['runtimeImage']['bytes'])+'ULL')==1
    header=header.replace(old['runtimeImage']['sha256'],image['runtimeImage']['sha256']).replace(str(old['runtimeImage']['bytes'])+'ULL',str(image['runtimeImage']['bytes'])+'ULL')
    (out/'zero_probe_inputs.h').write_text(header,encoding='utf-8');bind(out/'zero_probe_inputs.h')
    (out/'gpu_stb_core_inputs.h').write_bytes((oldout/'gpu_stb_core_inputs.h').read_bytes());bind(out/'gpu_stb_core_inputs.h')
    class_load_path='/data/ps4java/gpu-probe/v129-'+build_id+'-class-load.log'
    class_load_option='-Xlog:class+load=info:file='+class_load_path+'::filecount=0'
    replacements={};objects={}
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command;response=None
        if '-pie' in command:
            response=out/(name+'.rsp');args=[s.replace('\\','/') for s in command[1:]];response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[command[0],'@'+str(response)]
        env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
        r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=command,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
        for line in r.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match:bind(match[1])
        return r.stdout
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        prior=oldout/name;bind(prior);source=out/name;text=prior.read_text().replace('1.28','1.29').replace('v128','v129')
        if name=='zero_bootstrap_gpu.cpp':
            previous_log=old['classLoadLogOption'].replace('v128','v129')
            assert text.count(previous_log)==1
            text=text.replace(previous_log,class_load_option)
        source.write_text(text);bind(source)
        command=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(prior)))
        command=[str(out) if arg==str(oldout) else arg for arg in command];command[command.index('-c')+1]=str(source);previous_obj=command[command.index('-o')+1];obj=out/(source.stem+'.o');command[command.index('-o')+1]=str(obj)
        run(command,'compile-'+source.stem);objects[name]=bind(obj);replacements[previous_obj]=str(obj)
    elf=out/'gpu-management-session.elf';replacements.update({old['executable']['path']:str(elf),old['preservedJvmArchive']['path']:vm['hotspotArchive']['path'],old_actual['tableObject']['path']:vm['tableObject']['path']})
    command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    for a,b in replacements.items():assert command.count(a)==1,a;command[command.index(a)]=b
    assert vm['nativeInitializationArchive']['path'] not in command
    command.insert(command.index(vm['hotspotArchive']['path'])+1,vm['nativeInitializationArchive']['path'])
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-consistent-management-session-link');bind(elf)
    disassembly=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=_ZN10Management17get_jmm_interfaceEi',elf],'final-real-jmm-disassembly');assert '20030000' in disassembly.lower() and 'lea' in disassembly
    raw=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw);tls=[struct.unpack_from('<IIQQQQQQ',raw,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',raw,h[5]+i*h[9])[0]==7];assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    report={k:v for k,v in old.items() if k not in ('commands','inputs')}
    report.update(appVersion='1.29',probe='native-java-gpu-window-v129',staticBindings=4347,nativeInitializationBuild=vm['nativeInitializationBuild'],nativeInitializationReference=vm['nativeInitializationReference'],nativeInitializationArchive=vm['nativeInitializationArchive'],nativeInitializationBindings=vm['addedBindings'],buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],actualAudioRuntimeBuild=actual_row,actualGlfwRuntimeBuild=actual_row,preservedJvmArchive=vm['hotspotArchive'],activeJvmArchive=vm['hotspotArchive'],
        managementFeatureBuild=bind(ROOT/'artifacts/hotspot-nio-init-v1.json'),realJmmCodeInFinalElf=True,allVmMembersRecompiledWithManagement=True,vmMembers=509,imageGateBytes=vm['imageGateBytes'],
        attachMechanismAvailable=False,attachMechanismExplicitlyDisabled=True,threadCpuTimeSupported=False,baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.28.json'),runtimeImage=image['runtimeImage'],managementImageBuild=bind(ROOT/'artifacts/java-management-image-v2.json'),classLoadLogPath=class_load_path,classLoadLogOption=class_load_option,classLoadLogCollectionLimit=2097152,
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='GPU1.29 adds seven actual net/NIO initialization bindings for the management buffer-pool dependency. The fixed three-module image and enabled VM remain; only the registry VM member changes, plus its external table and initializer archive. IPv6 explicitly disabled; Java sockets/DNS/channel I/O/mapping/TLS remain unported or unverified. Original19 management checks and GPU/font/input/audio/destruction gates retained. Console validation pending.')
    for row in inputs.values():assert binding(row['path'])==row
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],appVersion='1.29',realJmm=True,vmMembers=509,report=str(target))))

if __name__=='__main__':main()
