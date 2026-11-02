"""GPU1.30 binds the corrected bootstrap module map and exact image gate."""
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,struct,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.30.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-management-session-1.30')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in inputs:inputs[key]=binding(p)
        value=inputs[key]
        if row:assert value['sha256']==row['sha256'] and ('bytes' not in row or value['bytes']==row['bytes']),str(p)
        return value
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.29.json');vm=read('hotspot-logging-vm-v1.json');image=read('java-logging-image-v1.json')
    assert vm['status']=='strict_linked_consistent_management_vm_candidate' and vm['realJmmCodeInFinalElf'] and vm['selected']==vm['compiled']==509
    assert vm['allVmMembersUseConsistentFeatures'] and not vm['oldFeatureDisabledVmObjectsRetained'] and vm['imageGateBytes']==image['runtimeImage']['bytes'] and vm['runtimeImage']==image['runtimeImage'] and vm['imageBuild']==bind(ROOT/'artifacts/java-logging-image-v1.json')
    library=read('minecraft-libraries-reference-v1.json');reference=read('minecraft-libraries-session-reference-v1.json')
    assert library['expectedMask']==255 and library['expectedChecks']==41 and library['libraryCount']==15 and reference['status']=='passed_actual_minecraft_library_jni_session_reference'
    for report in (old,vm,image,library,reference):
        for row in report['inputs']:bind(row['path'],row)
    payloads={'runtime/ps4-minecraft-libraries-probe.jar':library['probeJar'],'runtime/conf/logging.properties':image['loggingConfiguration']}
    library_paths=[]
    for entry in library['libraries']:
        name=Path(entry['file']['path']).name
        assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*\.jar',name)
        relative='runtime/minecraft-libs/'+name;assert relative not in payloads
        payloads[relative]=entry['file'];library_paths.append('/app0/'+relative)
    for row in payloads.values():bind(row['path'],row)
    old_actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual=dict(old_actual)
    primitive=next(u for u in vm['units'] if u['member']=='zero-hotspot-primitives.o');registry=next(u for u in vm['units'] if u['member']=='zero-builtin-registry.o')
    for key in ('preservedVmMemberHashes','preservedVmMemberHashesManifest','preservedVmMemberHashesManifest'):actual.pop(key,None)
    actual.update(status='compiled_consistent_management_gpu_registry_extension',hotspotArchive=vm['hotspotArchive'],registrySource=registry['source'],registryObject=registry['object'],
        imageGateSource=primitive['source'],imageGateObject=primitive['object'],runtimeImage=image['runtimeImage'],runtimeImageBuild=bind(ROOT/'artifacts/java-logging-image-v1.json'),preservedVmMembers=0,reusedEnabledVmMembers=508,vmMembersRecompiled=509,managementFeatureBuild=bind(ROOT/'artifacts/hotspot-logging-vm-v1.json'),
        tableSource=vm['tableSource'],tableObject=vm['tableObject'],nativeInitializationBuild=vm['nativeInitializationBuild'],nativeInitializationReference=vm['nativeInitializationReference'],nativeInitializationArchive=vm['nativeInitializationArchive'],addedNioBindings=vm['addedBindings'],baselineManagementBindingsPreserved=4340,baselineBindingsPreserved=4273,staticBindings=4347,scope='Actual VM rebuilt with management/services enabled in all509 members; no old disabled VM member retained. Historical STB/core provenance retained separately. Real JMM and exact four-module image gate compiled; optional attach disabled and CPU timing unsupported.',inputs=list(inputs.values()))
    actual_path=out/'management-enabled-runtime.json';actual_path.write_text(json.dumps(actual,indent=2)+'\n');actual_row=bind(actual_path)
    build_id=str(uuid.uuid4());identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    oldout=Path(old['outputDirectory'])
    header=(oldout/'zero_probe_inputs.h').read_text()
    assert header.count(old['runtimeImage']['sha256'])==1 and header.count(str(old['runtimeImage']['bytes'])+'ULL')==1
    header=header.replace(old['runtimeImage']['sha256'],image['runtimeImage']['sha256']).replace(str(old['runtimeImage']['bytes'])+'ULL',str(image['runtimeImage']['bytes'])+'ULL')
    (out/'zero_probe_inputs.h').write_text(header,encoding='utf-8');bind(out/'zero_probe_inputs.h')
    (out/'gpu_stb_core_inputs.h').write_bytes((oldout/'gpu_stb_core_inputs.h').read_bytes());bind(out/'gpu_stb_core_inputs.h')
    class_load_path='/data/ps4java/gpu-probe/v130-'+build_id+'-class-load.log'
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
    library_source=ROOT/'native/minecraft-libraries-v2/session.cpp';bind(library_source,reference['sessionSource'])
    library_obj=out/'minecraft_libraries_session.o'
    command=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(oldout/'zero_bootstrap_gpu.cpp')))
    command[command.index('-c')+1]=str(library_source);command[command.index('-o')+1]=str(library_obj)
    run(command,'compile-library-jni-session');bind(library_obj)
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        prior=oldout/name;bind(prior);source=out/name;text=prior.read_text().replace('1.29','1.30').replace('v129','v130')
        if name=='zero_bootstrap_gpu.cpp':
            previous_log=old['classLoadLogOption'].replace('v129','v130')
            assert text.count(previous_log)==1
            text=text.replace(previous_log,class_load_option)
            anchor='extern "C" int ps4java_gpu_java_management(struct JNIEnv_*,void (*)(const char*));'
            assert text.count(anchor)==1;text=text.replace(anchor,anchor+'\nextern "C" int ps4java_gpu_java_minecraft_libraries(struct JNIEnv_*,void (*)(const char*));')
            anchor='if(!r->code)r->code=ps4java_gpu_java_management(env,stage);'
            assert text.count(anchor)==1;text=text.replace(anchor,anchor+'\n    if(!r->code)r->code=ps4java_gpu_java_minecraft_libraries(env,stage);')
            match=re.findall(r'"-Djava.class.path=([^"\n]+)"',text);assert len(match)==1
            classpath=match[0]+':/app0/runtime/ps4-minecraft-libraries-probe.jar:'+':'.join(library_paths)
            text=text.replace('"-Djava.class.path='+match[0]+'"','"-Djava.class.path='+classpath+'"')
            anchor='"--add-modules=jdk.unsupported,java.management"';assert text.count(anchor)==1
            text=text.replace(anchor,'"--add-modules=jdk.unsupported,java.management,java.logging"')
            preflight='\n'.join('    if(check_file("/app0/'+rel+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;' for rel,row in payloads.items())
            anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';assert text.count(anchor)==1;text=text.replace(anchor,preflight+'\n'+anchor)
        elif name=='main.c':
            anchor='extern void ps4java_gpu_java_management_json(FILE*);';assert text.count(anchor)==1
            text=text.replace(anchor,anchor+'\nextern void ps4java_gpu_java_minecraft_libraries_json(FILE*);')
            anchor='if(joined){ps4java_gpu_java_management_json(out);';assert text.count(anchor)==1
            text=text.replace(anchor,anchor+'ps4java_gpu_java_minecraft_libraries_json(out);')
        source.write_text(text);bind(source)
        command=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(prior)))
        command=[str(out) if arg==str(oldout) else arg for arg in command];command[command.index('-c')+1]=str(source);previous_obj=command[command.index('-o')+1];obj=out/(source.stem+'.o');command[command.index('-o')+1]=str(obj)
        run(command,'compile-'+source.stem);objects[name]=bind(obj);replacements[previous_obj]=str(obj)
    elf=out/'gpu-management-session.elf';replacements.update({old['executable']['path']:str(elf),old['preservedJvmArchive']['path']:vm['hotspotArchive']['path'],old_actual['tableObject']['path']:vm['tableObject']['path']})
    command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    for a,b in replacements.items():
        assert command.count(a)==1,a
        command[command.index(a)]=b
    assert command.count(vm['nativeInitializationArchive']['path'])==1
    command.insert(command.index(vm['hotspotArchive']['path'])+1,str(library_obj))
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-consistent-management-session-link');bind(elf)
    disassembly=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=_ZN10Management17get_jmm_interfaceEi',elf],'final-real-jmm-disassembly');assert '20030000' in disassembly.lower() and 'lea' in disassembly
    raw=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw);tls=[struct.unpack_from('<IIQQQQQQ',raw,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',raw,h[5]+i*h[9])[0]==7];assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    report={k:v for k,v in old.items() if k not in ('commands','inputs')}
    report.update(appVersion='1.30',probe='native-java-gpu-window-v130',staticBindings=4347,nativeInitializationBuild=vm['nativeInitializationBuild'],nativeInitializationReference=vm['nativeInitializationReference'],nativeInitializationArchive=vm['nativeInitializationArchive'],nativeInitializationBindings=vm['addedBindings'],buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(library_obj)],actualAudioRuntimeBuild=actual_row,actualGlfwRuntimeBuild=actual_row,preservedJvmArchive=vm['hotspotArchive'],activeJvmArchive=vm['hotspotArchive'],
        managementFeatureBuild=bind(ROOT/'artifacts/hotspot-logging-vm-v1.json'),realJmmCodeInFinalElf=True,allVmMembersRecompiledWithManagement=True,vmMembers=509,imageGateBytes=vm['imageGateBytes'],
        attachMechanismAvailable=False,attachMechanismExplicitlyDisabled=True,threadCpuTimeSupported=False,baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.29.json'),runtimeImage=image['runtimeImage'],runtimeImageBuild=bind(ROOT/'artifacts/java-logging-image-v1.json'),classLoadLogPath=class_load_path,classLoadLogOption=class_load_option,classLoadLogCollectionLimit=2097152,
        minecraftLibraryReference=bind(ROOT/'artifacts/minecraft-libraries-reference-v1.json'),minecraftSessionReference=bind(ROOT/'artifacts/minecraft-libraries-session-reference-v1.json'),minecraftSessionSource=bind(library_source),minecraftSessionObject=bind(library_obj),minecraftPayloads=payloads,minecraftLibraryJar=library['probeJar'],minecraftLibraryCount=15,minecraftExpectedMask=255,minecraftExpectedChecks=41,
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='GPU1.30 adds source-built java.logging and 15 actual Minecraft dependency JARs, testing eight in-memory groups and41 assertions after management19 and before unchanged GPU/font/input/audio/destruction. Only the VM image-size gate changes; registry and all4347 bindings remain. No game JAR/assets, Minecraft startup, sockets/DNS/channel I/O/TLS, Fabric or performance result. Console validation pending.')
    for row in inputs.values():assert binding(row['path'])==row
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],appVersion='1.30',realJmm=True,vmMembers=509,report=str(target))))

if __name__=='__main__':main()
