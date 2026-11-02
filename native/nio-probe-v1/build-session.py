"""GPU1.34: add the automatic filesystem/crypto test after all existing sessions."""
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.34.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-nio-session-1.34')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,expected=None):
        key=str(Path(p).resolve())
        if key not in verified:
            value=binding(p)
            if key in inputs:assert value==inputs[key],str(p)
            inputs[key]=value;verified.add(key)
        if expected:assert inputs[key]==expected,str(p)
        return inputs[key]
    def read(name):p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.33.json');vm=read('hotspot-nio-fs-stream-v1.json')
    reference=read('nio-java-probe-reference-v1.json');session_ref=read('nio-java-session-reference-v1.json');baseline=read('gpu-window-console-1.33-success.json')
    assert reference['expectedMask']==7 and session_ref['expectedCounts']==[7,20,8] and len(session_ref['cases'])==8
    assert vm['staticBindings']==4371 and vm['preservedHotspotMembers']==510 and not vm['hotspotSourceChanged']
    assert baseline['status']=='passed_native_support_libraries_timezone_management_gpu_input_audio_and_shutdown'
    for report in (old,vm):
        for row in report['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,str(key)
            else:inputs[key]=row
    for report in (reference,session_ref):
        for row in report['inputs']:bind(row['path'],row)
    for key in ('tableObject','tableSource','hotspotArchive'):
        bind(vm[key]['path'],vm[key])
    for row in vm['nativeArchives']:bind(row['path'],row)
    build_id=str(uuid.uuid4());oldout=Path(old['outputDirectory'])
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command;response=None
        if '-pie' in command:
            response=out/(name+'.rsp');args=[s.replace('\\','/') for s in command[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execution=[command[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=command,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log)
        for line in p.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',line)
            if m and Path(m[1]).is_file():bind(m[1])
    payloads={'runtime/ps4-nio-filesystem-probe.jar':reference['probeJar']}
    payloads.update({'runtime/'+key:row for key,row in reference['runtimePayloads'].items()})
    for row in payloads.values():bind(row['path'],row)
    nio_source=ROOT/'native/nio-probe-v1/session.cpp';bind(nio_source,session_ref['source'])
    template=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==old['bootstrapSource']['path']))
    nio_obj=out/'nio_filesystem_session.o';command=list(template);command[command.index('-c')+1]=str(nio_source);command[command.index('-o')+1]=str(nio_obj)
    run(command,'compile-checked-nio-session');bind(nio_obj)
    log_path='/data/ps4java/gpu-probe/v134-'+build_id+'-class-load.log';log_option='-Xlog:class+load=info:file='+log_path+'::filecount=0'
    replacements={};objects={};patches=[]
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        original=oldout/name;before=original.read_text();bind(original)
        text=before.replace('1.33','1.34').replace('v133','v134')
        if name=='main.c':
            anchor='static unsigned long long native_run;';assert text.count(anchor)==1
            text=text.replace(anchor,anchor+'\nunsigned long long ps4java_gpu_nio_run_id(void){return native_run;}')
            anchor='extern void ps4java_gpu_java_minecraft_support_json(FILE*);';assert text.count(anchor)==1
            text=text.replace(anchor,anchor+'\nextern void ps4java_gpu_java_nio_filesystem_json(FILE*);')
            anchor='ps4java_gpu_java_minecraft_support_json(out);';assert text.count(anchor)==1
            text=text.replace(anchor,anchor+'ps4java_gpu_java_nio_filesystem_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            old_log=old['classLoadLogOption'].replace('v133','v134');assert text.count(old_log)==1;text=text.replace(old_log,log_option)
            text='extern "C" int ps4java_gpu_java_nio_filesystem(struct JNIEnv_*,const char*,const char*,void (*)(const char*));\nextern "C" unsigned long long ps4java_gpu_nio_run_id(void);\n'+text
            anchor='/app0/runtime/minecraft-libs/commons-logging-1.2.jar"),nullptr},';assert text.count(anchor)==1
            text=text.replace(anchor,anchor.replace('.jar"','.jar:/app0/runtime/ps4-nio-filesystem-probe.jar"'))
            preflights=[]
            for relative,row in payloads.items():
                preflights.append('    if(check_file("/app0/'+relative+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;')
            anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';assert text.count(anchor)==1;text=text.replace(anchor,'\n'.join(preflights)+'\n'+anchor)
            anchor='    if(!r->code)r->code=ps4java_gpu_java_audio(env);';assert text.count(anchor)==1
            addition='''
    if(!r->code) {
        char nio_output[256];
        int length=snprintf(nio_output,sizeof(nio_output),"/data/ps4java/gpu-probe/v134-BUILD_ID-%llu-nio.dat",ps4java_gpu_nio_run_id());
        if(length<0||static_cast<size_t>(length)>=sizeof(nio_output))r->code=EOVERFLOW;
        else r->code=ps4java_gpu_java_nio_filesystem(env,"/app0/runtime",nio_output,stage);
    }'''.replace('BUILD_ID',build_id)
            text=text.replace(anchor,anchor+addition)
        source=out/name;source.write_text(text,encoding='utf-8');bind(source)
        command=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(original)))
        command=[str(out) if a==str(oldout) else a for a in command];command[command.index('-c')+1]=str(source)
        previous=command[command.index('-o')+1];obj=out/(source.stem+'.o');command[command.index('-o')+1]=str(obj)
        run(command,'compile-'+source.stem);objects[name]=bind(obj);replacements[previous]=str(obj)
        patches.append(dict(previous=bind(original),current=bind(source),scope='Version/log identity plus explicit NIO classpath/hash-preflight/session/summary/run-ID hooks only'))
    command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    actual_old=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    replacements[actual_old['tableObject']['path']]=vm['tableObject']['path']
    elf=out/'gpu-nio-session.elf';replacements[old['executable']['path']]=str(elf)
    for a,new in replacements.items():assert command.count(a)==1,a;command[command.index(a)]=new
    for row in vm['nativeArchives']:command.insert(command.index(old['activeJvmArchive']['path'])+1,row['path'])
    command.insert(command.index(old['activeJvmArchive']['path']),str(nio_obj))
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-nio-session-link');bind(elf)
    actual=dict(actual_old);actual.update(status='compiled_current_vm_registry_with_nio_filesystem_stream_extension',
        staticBindings=4371,baselineBindingsPreserved=4347,tableSource=vm['tableSource'],tableObject=vm['tableObject'],
        strictLink=bind(elf),nioRuntimeBuild=bind(ROOT/'artifacts/hotspot-nio-fs-stream-v1.json'),scope='All prior4347 bindings preserved;24 NIO implementations added. HotSpot510-member archive and image unchanged. Console execution pending.')
    actual_path=out/'nio-expanded-runtime.json';actual_path.write_text(json.dumps(actual,indent=2)+'\n');bind(actual_path)
    patch_path=out/'source-patches.json';patch_path.write_text(json.dumps(patches,indent=2)+'\n');bind(patch_path)
    report={k:v for k,v in old.items() if k not in ('inputs','commands')}
    report.update(appVersion='1.34',probe='native-java-gpu-window-v134',staticBindings=4371,buildId=build_id,outputDirectory=str(out),
        identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(nio_obj)],
        baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.33.json'),actualAudioRuntimeBuild=bind(actual_path),actualGlfwRuntimeBuild=bind(actual_path),
        classLoadLogPath=log_path,classLoadLogOption=log_option,nioRuntimeBuild=bind(ROOT/'artifacts/hotspot-nio-fs-stream-v1.json'),
        nioJavaReference=bind(ROOT/'artifacts/nio-java-probe-reference-v1.json'),nioSessionReference=bind(ROOT/'artifacts/nio-java-session-reference-v1.json'),
        nioSessionSource=bind(nio_source),nioSessionObject=bind(nio_obj),nioPayloads=payloads,nioProbeJar=reference['probeJar'],nioExpectedMask=7,nioExpectedCounts=[7,20,8],
        sourcePatch=bind(patch_path),vmOrJavaProbeChanged=True,hotspotMembersChanged=False,originalJavaProbesChanged=False,
        inheritedSourceClosureReverifiedDuringLink=False,completeSourceClosureReverificationRequiredBeforeDelivery=True,
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Preserved1.33 combined session plus24 checked NIO bindings and automatic35-check directory/stream/fixed-vector crypto/default-policy fixture. Source policies staged and hash-preflighted. Runs after graphics/input/audio, before VM destruction; no target success, secure entropy, TLS, Minecraft/world or performance claim.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],version='1.34',bindings=4371,report=str(target))))
if __name__=='__main__':main()
