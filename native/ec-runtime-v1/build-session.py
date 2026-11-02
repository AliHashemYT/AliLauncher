"""Extend accepted151 with the source EC image and26 checks; preserve other workloads."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(text,before,after):
    assert text.count(before)==1,(before,text.count(before));return text.replace(before,after)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.52.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-ec-session-1.52')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in verified:
            value=binding(p)
            if key in inputs:assert inputs[key]==value,key
            inputs[key]=value;verified.add(key)
        if row:assert inputs[key]==row,key
        return inputs[key]
    def read(name):p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.51.json');accepted=read('gpu-window-console-1.51-success.json')
    image=read('java-ec-image-v1.json');vm=read('hotspot-ec-image-v1.json');ref=read('ec-java-session-reference-v1.json');gate=read('ec-image-gate-reference-v1.json')
    assert accepted['buildId']==old['buildId'] and accepted['selectedCombinedAssertions']==332 and accepted['cleanExitUserConfirmed'] and accepted['dnsLookupVerifiedOnPs4']
    assert image['previousRuntimeImage']==old['runtimeImage'] and image['platformModules']==['jdk.zipfs','jdk.crypto.ec'] and image['newNativeBindings']==0
    assert vm['runtimeImage']==image['runtimeImage'] and vm['changedTargetMembers']==1 and vm['preservedTargetMembers']==509 and vm['changedMembers']==['zero-hotspot-primitives.o']
    assert vm['maxHeapMiB']==128 and vm['maxRamPolicyMiB']==256 and gate['build']==bind(ROOT/'artifacts/hotspot-ec-image-v1.json') and gate['mappingBodyUnchanged']
    assert ref['expectedChecks']==26 and ref['caseCount']==7 and not ref['randomFallbackAllowed']
    for data in (old,image,vm,ref,gate):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve())
            assert key not in inputs or inputs[key]==row,key
            inputs[key]=row
    for row in (image['runtimeImage'],vm['hotspotArchive'],ref['probeJar'],ref['sessionSource']):bind(row['path'],row)
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());sources=[];headers=[];replacements={};objects={}
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        previous=oldout/name;bind(previous);text=previous.read_text()
        if name=='zero_probe_inputs.h':
            text=edit(text,old['runtimeImage']['sha256'],image['runtimeImage']['sha256'])
            text=edit(text,str(old['runtimeImage']['bytes'])+'ULL',str(image['runtimeImage']['bytes'])+'ULL')
        current=out/name;current.write_text(text);headers.append(dict(previous=bind(previous),current=bind(current)))
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(name+'.rsp');args=[s.replace('\\','/') for s in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for line in p.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
    def compile(previous,current,obj):
        c=list(next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(previous)))
        c=[str(out) if s==str(oldout) else s for s in c];c[c.index('-c')+1]=str(current);oldobj=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+obj.stem);bind(obj);return oldobj
    obj=out/'ec_session.o';compile(old['bootstrapSource']['path'],ref['sessionSource']['path'],obj)
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        previous=oldout/name;bind(previous);text=previous.read_text().replace('1.51','1.52').replace('v151','v152').replace(old['buildId'],build_id)
        if name=='main.c':
            anchor='extern void ps4java_gpu_java_network_prerequisites_json(FILE*);';text=edit(text,anchor,anchor+'\nextern void ps4java_gpu_java_ec_json(FILE*);')
            anchor='ps4java_gpu_java_network_prerequisites_json(out);';text=edit(text,anchor,anchor+'ps4java_gpu_java_ec_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_ec(struct JNIEnv_*,void (*)(const char*));\n'+text
            text=edit(text,':/app0/runtime/ps4-network-prerequisites.jar"',':/app0/runtime/ps4-network-prerequisites.jar:/app0/runtime/ps4-ec-runtime-probe.jar"')
            text=edit(text,'--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop,jdk.zipfs','--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop,jdk.zipfs,jdk.crypto.ec')
            row=ref['probeJar'];anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;'
            text=edit(text,anchor,'    if(check_file("/app0/runtime/ps4-ec-runtime-probe.jar",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+anchor)
            anchor='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");';text=edit(text,anchor,'    if(!r->code)r->code=ps4java_gpu_java_ec(env,stage);\n'+anchor)
        current=out/name;current.write_text(text);bind(current);newobj=out/(current.stem+'.o');oldobj=compile(previous,current,newobj);objects[name]=bind(newobj);replacements[oldobj]=str(newobj);sources.append(dict(previous=bind(previous),current=bind(current)))
    elf=out/'gpu-ec-session.elf';replacements[old['executable']['path']]=str(elf);replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path']
    link=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
    for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
    link.insert(link.index(vm['hotspotArchive']['path']),str(obj))
    for a in link:
        if Path(a).is_file():bind(a)
    run(link,'strict-ec-session-link');bind(elf)
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    actual.update(hotspotArchive=vm['hotspotArchive'],runtimeImage=image['runtimeImage'],strictLink=bind(elf),ecImageBuild=bind(ROOT/'artifacts/java-ec-image-v1.json'),ecVmBuild=bind(ROOT/'artifacts/hotspot-ec-image-v1.json'))
    actualpath=out/'ec-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'ec-session-patches.json';patch.write_text(json.dumps(dict(sources=sources,headers=headers),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.52',probe='native-java-gpu-window-v152',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(obj)],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),activeJvmArchive=vm['hotspotArchive'],preservedJvmArchive=vm['hotspotArchive'],managementFeatureBuild=bind(ROOT/'artifacts/hotspot-ec-image-v1.json'),runtimeImage=image['runtimeImage'],runtimeImageBuild=bind(ROOT/'artifacts/java-ec-image-v1.json'),imageGateBytes=image['runtimeImage']['bytes'],classLoadLogPath=old['classLoadLogPath'].replace('v151','v152').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v151','v152').replace(old['buildId'],build_id),ecImageBuild=bind(ROOT/'artifacts/java-ec-image-v1.json'),ecVmBuild=bind(ROOT/'artifacts/hotspot-ec-image-v1.json'),ecImageGateReference=bind(ROOT/'artifacts/ec-image-gate-reference-v1.json'),ecSessionReference=bind(ROOT/'artifacts/ec-java-session-reference-v1.json'),ecSessionSource=ref['sessionSource'],ecSessionObject=bind(obj),ecPayloads={'runtime/ps4-ec-runtime-probe.jar':ref['probeJar']},ecExpectedChecks=26,ecPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.51.json'),ecPreviousAccepted=bind(ROOT/'artifacts/gpu-window-console-1.51-success.json'),ecPatch=bind(patch),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Preserves151 workloads, resolver policy,4424-entry JNI registry, GPU/audio/input archives and58 non-image runtime payloads. Adds unchanged pinned source EC provider in the platform loader, one-constant exact-image VM gate and26 functional checks using explicit SUN NativePRNGNonBlocking. No trust-store integration, entropy certification, TLS, account/game, JIT or performance claim.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),buildId=build_id)))
if __name__=='__main__':main()
