"""Build GPU1.26: actual management probe before the preserved GPU/input/audio tests."""
from datetime import datetime, timezone
import json, os, re, shlex, struct, subprocess, uuid
from pathlib import Path
from build import ROOT, HERE, LLVM, JDK, binding

def main():
    target = ROOT / 'artifacts/gpu-java-window-build-1.26.json'; assert not target.exists()
    out = Path('D:/PS4-Java-Builds/gpu-management-session-1.26') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True)
    inputs, commands = {}, []
    def bind(path, expected=None):
        key=str(Path(path).resolve())
        if key not in inputs: inputs[key]=binding(path)
        row=inputs[key]
        if expected: assert row['sha256']==expected['sha256'] and ('bytes' not in expected or row['bytes']==expected['bytes']),str(path)
        return row
    def read(name):
        path=ROOT/'artifacts'/name;bind(path);return json.loads(path.read_text())
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command
        if '-pie' in command:
            rsp=out/(name+'.rsp');args=[s.replace('\\','/') for s in command[1:]]
            rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(rsp.read_text())==args;bind(rsp);execution=[command[0],'@'+str(rsp)]
        env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
        for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
        result=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr);commands.append(dict(command=command,executionCommand=execution,exitCode=result.returncode,log=bind(log)))
        assert result.returncode==0,str(log)
        for line in result.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match:bind(match[1])
        return result.stdout
    bind(__file__)
    old=read('gpu-java-window-build-1.25.json');extension=read('java-management-runtime-v1.json');management=read('java-management-build-v1.json')
    native_test=read('java-management-native-reference-v1.json');integration_test=read('java-management-integration-reference-v1.json')
    assert native_test['result']['registered']==66 and integration_test['actualJniPointersVerified']==4340
    for report in (old,extension,management,native_test,integration_test):
        for row in report['inputs']:bind(row['path'],row)
    for key in ('hotspotArchive','tableSource','tableObject','registrySource','registryObject','managementArchive'):bind(extension[key]['path'],extension[key])
    # Preserve the old detailed STB/core provenance while naming the actual new
    # VM/table used by this session. The dedicated extension report records
    # all67 additions and the503 unchanged VM members independently.
    original_actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text())
    actual=dict(original_actual)
    actual.update(status='compiled_management_gpu_registry_extension',staticBindings=4340,baselineBindingsPreserved=4273,
        hotspotArchive=extension['hotspotArchive'],registrySource=extension['registrySource'],registryObject=extension['registryObject'],
        tableSource=extension['tableSource'],tableObject=extension['tableObject'],runtimeImage=management['runtimeImage'],
        managementBuild=bind(ROOT/'artifacts/java-management-build-v1.json'),managementRuntime=bind(ROOT/'artifacts/java-management-runtime-v1.json'),
        addedManagementBindings=extension['addedBindings'],scope='Actual GPU/STB/OpenAL runtime with67 management additions. Earlier STB provenance fields retained; new extension and member proof are separately bound.',inputs=list(inputs.values()))
    actual_path=out/'management-runtime.json';actual_path.write_text(json.dumps(actual,indent=2)+'\n');actual_row=bind(actual_path)
    jar=out/'ps4-java-management-probe.jar'
    run([JDK/'bin/jar.exe','--create','--file',jar,'--date','2026-07-21T00:00:00Z','-C',Path(management['outputDirectory'])/'probe','.'],'package-management-probe');jar_row=bind(jar)
    build_id=str(uuid.uuid4());identity=out/'identity.h'
    identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    oldout=Path(old['outputDirectory']);(out/'gpu_stb_core_inputs.h').write_bytes((oldout/'gpu_stb_core_inputs.h').read_bytes());bind(out/'gpu_stb_core_inputs.h')
    original_header=next(Path(row['path']) for row in old['inputs'] if Path(row['path']).name=='zero_probe_inputs.h' and 'java-input-runner' in row['path'])
    header=original_header.read_text();assert old['runtimeImage']['sha256'] in header
    header=header.replace(old['runtimeImage']['sha256'],management['runtimeImage']['sha256']).replace(str(old['runtimeImage']['bytes'])+'ULL',str(management['runtimeImage']['bytes'])+'ULL')
    (out/'zero_probe_inputs.h').write_text(header);bind(out/'zero_probe_inputs.h')
    replacements={};objects={}
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        prior=oldout/name;bind(prior);source=out/name;text=prior.read_text().replace('1.25','1.26').replace('v125','v126')
        if name=='main.c':
            text=text.replace('extern void ps4java_gpu_input_json(FILE*);','extern void ps4java_gpu_input_json(FILE*);\nextern void ps4java_gpu_java_management_json(FILE*);')
            assert text.count('if(joined){ps4java_gpu_java_json(out);')==1
            text=text.replace('if(joined){ps4java_gpu_java_json(out);','if(joined){ps4java_gpu_java_management_json(out);ps4java_gpu_java_json(out);')
        if name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_management(struct JNIEnv_*,void (*)(const char*));\n'+text
            before='if(!r->code)r->code=ps4java_gpu_java_window(env);';assert text.count(before)==1
            text=text.replace(before,'if(!r->code)r->code=ps4java_gpu_java_management(env,stage);\n    '+before)
            text=text.replace(':/app0/runtime/ps4-java-gpu-stb.jar"',':/app0/runtime/ps4-java-gpu-stb.jar:/app0/runtime/ps4-java-management-probe.jar"')
            text=text.replace('--add-modules=jdk.unsupported','--add-modules=jdk.unsupported,java.management')
            before='    if(ps4java_gpu_input_configure_orbis())';assert text.count(before)==1
            text=text.replace(before,'    if(check_file("/app0/runtime/ps4-java-management-probe.jar",'+str(jar_row['bytes'])+',"'+jar_row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+before)
        source.write_text(text);bind(source)
        command=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(prior)))
        command=[str(out) if arg==str(oldout) else arg for arg in command];command[command.index('-c')+1]=str(source)
        original_object=command[command.index('-o')+1];obj=out/(source.stem+'.o');command[command.index('-o')+1]=str(obj)
        run(command,'compile-'+source.stem);objects[name]=bind(obj);replacements[original_object]=str(obj)
    source=HERE/'session.cpp';bind(source);command=list(next(c['command'] for c in commands if '-c' in c['command'] and c['command'][c['command'].index('-c')+1].endswith('zero_bootstrap_gpu.cpp')))
    command[command.index('-c')+1]=str(source);obj=out/'management_session.o';command[command.index('-o')+1]=str(obj);run(command,'compile-management-session');management_object=bind(obj)
    elf=out/'gpu-management-session.elf';replacements.update({old['executable']['path']:str(elf),old['preservedJvmArchive']['path']:extension['hotspotArchive']['path'],original_actual['tableObject']['path']:extension['tableObject']['path']})
    command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    for a,b in replacements.items():assert command.count(a)==1,a;command[command.index(a)]=b
    for arg in (extension['managementArchive']['path'],str(obj)):command.insert(command.index('--end-group'),arg)
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-management-session-link');bind(elf)
    text=run([LLVM/'llvm-nm.exe','--defined-only','--format=posix',elf],'linked-defined-symbols');names={line.split()[0] for line in text.splitlines() if len(line.split())>=2}
    assert set(extension['addedBindings'])<=names and set(old['nativeEntrypointRetention']['symbols'])<=names
    raw=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw);tls=[struct.unpack_from('<IIQQQQQQ',raw,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',raw,h[5]+i*h[9])[0]==7]
    assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    report={k:v for k,v in old.items() if k not in ('inputs','commands')}
    report.update(appVersion='1.26',probe='native-java-gpu-window-v126',buildId=build_id,outputDirectory=str(out),executable=binding(elf),identityHeader=binding(identity),mainObject=objects['main.c'],bootstrapSource=binding(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[management_object],
        runtimeImage=management['runtimeImage'],preservedJvmArchive=extension['hotspotArchive'],actualAudioRuntimeBuild=actual_row,actualGlfwRuntimeBuild=actual_row,
        staticBindings=4340,managementBuild=bind(ROOT/'artifacts/java-management-build-v1.json'),managementRuntimeBuild=bind(ROOT/'artifacts/java-management-runtime-v1.json'),
        managementNativeReference=bind(ROOT/'artifacts/java-management-native-reference-v1.json'),managementIntegrationReference=bind(ROOT/'artifacts/java-management-integration-reference-v1.json'),
        managementJar=jar_row,managementExpectedChecks=19,managementSessionSource=bind(source),managementSessionObject=management_object,
        baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.25.json'),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='GPU1.26 adds actual source-built java.management and67 JNI bindings, automatic19-check management probe and guarded JNI result/exception observation, then preserves1.25 graphics/font/input/audio and destruction. New image/JAR preflights. Console validation pending.')
    for row in inputs.values():assert binding(row['path'])==row
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],appVersion='1.26',report=str(target))))

if __name__=='__main__':main()
