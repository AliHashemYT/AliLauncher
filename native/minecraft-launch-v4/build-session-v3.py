"""Strict-link one bundled actual-game candidate after all preserved GPU probes."""
from datetime import datetime,timezone
from pathlib import Path
import argparse,hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=digest)
def edit(text,a,b):
    assert text.count(a)==1,(a,text.count(a));return text.replace(a,b)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--content-manifest',type=Path,required=True);args=parser.parse_args()
    target=ROOT/'artifacts/gpu-java-window-build-1.55.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-start-session-1.55')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(path,expected=None):
        key=str(Path(path).resolve())
        if key not in verified:
            row=binding(path)
            assert key not in inputs or inputs[key]==row,key
            inputs[key]=row;verified.add(key)
        if expected:assert inputs[key]==expected,key
        return inputs[key]
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.54.json');vm=read('hotspot-minecraft-heap-v1.json');image=read('java-minecraft-text-image-v2.json')
    heap=read('minecraft-heap-policy-reference-v1.json');reference=read('minecraft-real-native-session-reference-v1.json');bridge=read('minecraft-real-launch-reference-v4.json')
    accepted=read('gpu-window-console-1.54-success.json');assert accepted['tlsLoopbackVerifiedOnPs4'] and accepted['selectedCombinedAssertions']==411
    assert reference['exactProductionJniAdapterExecuted'] and reference['actualJniExitHookInvoked'] and reference['targetVideoGateCorrectlyRejectedHost']
    bind(args.content_manifest);content=json.loads(args.content_manifest.read_text())
    for source in (old,vm,image):
        for row in source['inputs']:
            key=str(Path(row['path']).resolve());assert key not in inputs or inputs[key]==row,key;inputs[key]=row
    assert vm['imageBuild']==bind(ROOT/'artifacts/java-minecraft-text-image-v2.json') and vm['runtimeImage']==image['runtimeImage']
    assert vm['maxHeapMiB']==1024 and vm['maxRamPolicyMiB']==2048 and vm['maxMetaspaceMiB']==128
    assert heap['newRequiresExplicit1024Heap2048Ram']
    assert binding(HERE/'session.cpp')==reference['source'] and binding(HERE/'RealMinecraftStart.java')==bridge['source']
    payloads={'runtime/ps4-real-minecraft-launch.jar':bridge['bridgeJar'],
        'runtime/minecraft/game-log4j2.xml':content['loggingConfiguration']}
    checked=[dict(path=content['clientTarget'],local=content['clientAlreadyInstalled'])]
    for row in content['files']:
        if row['kind'] not in ('asset-object','initial-demo-options'):checked.append(dict(path=row['remote'],local=row['local']))
    # Per-launch native hashing covers original client, every classpath JAR,
    # exact index/config/options, helper and logging configuration. Every asset
    # object is independently readback-hashed by the separate FTP activation.
    checked.extend(dict(path='/app0/'+name,local=row) for name,row in payloads.items())
    for row in checked:bind(row['local']['path'],row['local'])
    header=out/'minecraft_inputs.h'
    header.write_text('#define MC_CONFIG_PATH '+json.dumps(content['nativeConfig'])+'\nstruct McInput{const char* path;unsigned long long bytes;const char* sha256;};\nstatic const McInput mc_inputs[]={\n'+''.join('{'+json.dumps(row['path'])+','+str(row['local']['bytes'])+'ULL,'+json.dumps(row['local']['sha256'])+'},\n' for row in checked)+'};\n');bind(header)
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());identity=out/'identity.h'
    identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        source=oldout/name;bind(source);text=source.read_text()
        if name=='zero_probe_inputs.h':
            text=edit(text,str(old['runtimeImage']['bytes'])+'ULL',str(image['runtimeImage']['bytes'])+'ULL')
            text=edit(text,old['runtimeImage']['sha256'],image['runtimeImage']['sha256'])
        (out/name).write_text(text);bind(out/name)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(name+'.rsp');values=[v.replace('\\','/') for v in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([v]) for v in values)+'\n');assert shlex.split(response.read_text())==values;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for line in p.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',line)
            if m and Path(m[1]).is_file():bind(m[1])
    def compile(previous,source,obj,extra=()):
        c=list(next(row['command'] for row in old['commands'] if '-c' in row['command'] and row['command'][row['command'].index('-c')+1]==str(previous)))
        c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(source);oldobject=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj)
        c[1:1]=list(map(str,extra));run(c,'compile-'+obj.stem);bind(obj);return oldobject
    replacements={};objects={};patches=[]
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        previous=oldout/name;bind(previous);text=previous.read_text().replace('1.54','1.55').replace('v154','v155').replace(old['buildId'],build_id)
        if name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_mc_java(struct JNIEnv_*,void(*)(const char*),const char*,const char*);\nextern "C" void ps4java_mc_jvm_exit(int);\n'+text
            for a,b in [('"-Xmx128m"','"-Xmx1024m"'),('"-XX:MaxRAM=256m"','"-XX:MaxRAM=2048m"'),('"-XX:MaxMetaspaceSize=64m"','"-XX:MaxMetaspaceSize=128m"')]:text=edit(text,a,b)
            text=edit(text,'/app0/runtime/ps4-ec-runtime-probe.jar:/app0/runtime/ps4-tls-loopback-probe.jar"','/app0/runtime/ps4-ec-runtime-probe.jar:/app0/runtime/ps4-tls-loopback-probe.jar:/app0/runtime/ps4-real-minecraft-launch.jar"')
            text=edit(text,'    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>("exit"),reinterpret_cast<void*>(&ps4java_mc_jvm_exit)},')
            before='    if(!r->code)r->code=ps4java_gpu_java_tls(env,stage);'
            after=before+'\n    if(!r->code){char game_log[288];int n=snprintf(game_log,sizeof(game_log),"/data/ps4java/gpu-probe/v155-%llu-minecraft.log",ps4java_gpu_nio_run_id());\n        if(n<0||static_cast<size_t>(n)>=sizeof(game_log))r->code=EOVERFLOW;\n        else r->code=ps4java_mc_java(env,stage,"'+content['nativeConfig']+'",game_log);}\n'
            text=edit(text,before,after)
        if name=='main.c':
            text='#include <stdio.h>\nextern int ps4java_mc_trace_keep(const char*,int);\nextern void ps4java_mc_json(FILE*);\n'+text
            text=edit(text,'void ps4java_gpu_trace(const char* op,int stage,int code){','void ps4java_gpu_trace(const char* op,int stage,int code){\n    if(!ps4java_mc_trace_keep(op,code))return;')
            text=edit(text,'UINT64_C(120000000)','UINT64_C(900000000)')
            marker='static void* worker(void* ignored){'
            hook='''void ps4java_gpu_finish_from_vm(int exit_code){
    char path[288];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v155-%llu-minecraft-exit.json",native_run);
    FILE* out=fopen(path,"wb");if(out){identity(out,native_run,0);
        fprintf(out,",\\"status\\":\\"actual_jvm_exit_hook\\",\\"requestedExitCode\\":%d,\\"workerJoined\\":false,\\"destroyJavaVmReturned\\":false",exit_code);
        ps4java_mc_json(out);ps4java_gpu_java_management_json(out);ps4java_gpu_java_minecraft_libraries_json(out);
        ps4java_gpu_java_minecraft_support_json(out);ps4java_gpu_java_nio_filesystem_json(out);ps4java_gpu_java_xml_json(out);
        ps4java_gpu_java_selector_json(out);ps4java_gpu_java_tcp_json(out);ps4java_gpu_java_options_json(out);
        ps4java_gpu_java_zipfs_json(out);ps4java_gpu_java_minecraft_entry_json(out);ps4java_gpu_java_network_prerequisites_json(out);
        ps4java_gpu_java_ec_json(out);ps4java_gpu_java_tls_json(out);ps4java_gpu_java_audio_format_json(out);
        ps4java_gpu_java_window_json(out);ps4java_gpu_java_audio_json(out);ps4java_gpu_java_stb_json(out);
        fputs(",\\"nativePlay\\":false}\\n",out);fflush(out);fsync(fileno(out));fclose(out);}
    finish(6,exit_code);
}
'''
            text=edit(text,marker,hook+marker)
            text=edit(text,'if(joined){ps4java_gpu_java_management_json(out);','if(joined){ps4java_mc_json(out);ps4java_gpu_java_management_json(out);')
        source=out/name;source.write_text(text);bind(source);obj=out/(source.stem+'.o');oldobject=compile(previous,source,obj);replacements[oldobject]=str(obj);objects[name]=bind(obj);patches.append(dict(previous=bind(previous),current=bind(source)))
    adapter=out/'minecraft_session.o';bind(HERE/'session.cpp',reference['source'])
    compile(oldout/'zero_bootstrap_gpu.cpp',HERE/'session.cpp',adapter,('-I',ROOT/'native/minecraft-entry-probe-v2'))
    elf=out/'minecraft-startup.elf';link=list(next(row['command'] for row in old['commands'] if '-pie' in row['command']))
    replacements[old['executable']['path']]=str(elf);replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path']
    for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
    link.insert(link.index(vm['hotspotArchive']['path']),str(adapter))
    for x in link:
        if Path(x).is_file():bind(x)
    run(link,'strict-actual-game-link');bind(elf)
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual.update(strictLink=bind(elf),hotspotArchive=vm['hotspotArchive'],runtimeImage=image['runtimeImage'])
    actualpath=out/'actual-game-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'game-startup-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.55',probe='native-java-gpu-window-v155',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(identity),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[bind(adapter)],
        activeJvmArchive=vm['hotspotArchive'],preservedJvmArchive=vm['hotspotArchive'],runtimeImage=image['runtimeImage'],imageGateBytes=image['runtimeImage']['bytes'],runtimeImageBuild=bind(ROOT/'artifacts/java-minecraft-text-image-v2.json'),
        actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),workerDeadlineSeconds=900,
        classLoadLogPath=old['classLoadLogPath'].replace('v154','v155').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v154','v155').replace(old['buildId'],build_id),
        entryHeapMiB=1024,heapVmBuild=bind(ROOT/'artifacts/hotspot-minecraft-heap-v1.json'),heapPolicyReference=bind(ROOT/'artifacts/minecraft-heap-policy-reference-v1.json'),
        minecraftLaunchPayloads=payloads,minecraftLaunchReference=bind(ROOT/'artifacts/minecraft-real-native-session-reference-v1.json'),minecraftLaunchSource=bind(HERE/'session.cpp'),minecraftLaunchObject=bind(adapter),
        minecraftContentManifest=bind(args.content_manifest),minecraftPreflightFiles=checked,minecraftExpectedPreflightFiles=len(checked),minecraftLaunchPatch=bind(patch),
        gameActualMainInvocation=True,gameMode='official-demo',gameAuthenticationComplete=False,gameJarPackaged=False,gameInputsExternal=True,
        normalGameShutdownUsesJniExitHook=True,gameTitleVerified=False,consoleTested=False,nativePlay=False,previousAcceptedConsole=bind(ROOT/'artifacts/gpu-window-console-1.54-success.json'),
        commands=commands,inputs=list(inputs.values()),scope='Actual original Minecraft1.20.1 Main after all preserved GPU154 probes, with external complete verified assets/libraries, source text classes and explicit1024MiB heap/128MiB metaspace. Built-in demo only; no token/auth/entitlement/TLS bypass. Original game System.exit uses a checked JNI shell-exit hook, reported separately from DestroyJavaVM. No console title/world/performance claim.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id,preflightFiles=len(checked))))

if __name__=='__main__':main()
