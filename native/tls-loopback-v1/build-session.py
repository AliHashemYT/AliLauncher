"""Add seven bounded loopback TLS scenarios after the accepted152 workload."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.53.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-tls-session-1.53')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in verified:
            value=binding(p)
            if key in inputs:assert inputs[key]==value,key
            inputs[key]=value;verified.add(key)
        if row:assert inputs[key]==row,key
        return inputs[key]
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);bind(HERE/'prepare-session.py');bind(ROOT/'native/ec-runtime-v1/build-session.py')
    old=read('gpu-java-window-build-1.52.json');accepted=read('gpu-window-console-1.52-success.json');ref=read('java-tls-loopback-reference-v1.json');jni=read('tls-jni-session-reference-v1.json')
    assert accepted['buildId']==old['buildId'] and accepted['selectedCombinedAssertions']==358 and accepted['sourceEcProviderVerifiedOnPs4'] and accepted['cleanExitUserConfirmed']
    assert ref['expectedMask']==127 and ref['expectedChecks']==53 and ref['expectedCheckpoints']==15 and len(ref['scenarios'])==7 and not ref['randomFallbackAllowed'] and ref['connectionsRestrictedToIpv4Loopback'] and not ref['unapprovedTrustSourceCandidateUsed']
    assert jni['expectedMask']==127 and jni['expectedChecks']==53 and jni['expectedCheckpoints']==15 and jni['caseCount']==12 and jni['callbacksUnregisteredOnAllRegisteredPaths'] and jni['globalStaticJniBindingsAdded']==0 and jni['scopedNativeCallbackCount']==1 and jni['probeJar']==ref['probeJar']
    for data in (old,ref,jni):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve());assert key not in inputs or inputs[key]==row,key;inputs[key]=row
    for row in (ref['probeJar'],jni['source']):bind(row['path'],row)
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());replacements={};objects={};sources=[];headers=[]
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        previous=oldout/name;bind(previous);current=out/name;current.write_bytes(previous.read_bytes());headers.append(dict(previous=bind(previous),current=bind(current)))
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

    obj=out/'tls_session.o';compile(old['bootstrapSource']['path'],jni['source']['path'],obj)
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        previous=oldout/name;bind(previous);text=previous.read_text().replace('1.52','1.53').replace('v152','v153').replace(old['buildId'],build_id)
        if name=='main.c':
            anchor='extern void ps4java_gpu_java_ec_json(FILE*);';text=edit(text,anchor,anchor+'\nextern void ps4java_gpu_java_tls_json(FILE*);')
            anchor='ps4java_gpu_java_ec_json(out);';text=edit(text,anchor,anchor+'ps4java_gpu_java_tls_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_tls(struct JNIEnv_*,void (*)(const char*));\n'+text
            text=edit(text,':/app0/runtime/ps4-ec-runtime-probe.jar"',':/app0/runtime/ps4-ec-runtime-probe.jar:/app0/runtime/ps4-tls-loopback-probe.jar"')
            row=ref['probeJar'];anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;'
            text=edit(text,anchor,'    if(check_file("/app0/runtime/ps4-tls-loopback-probe.jar",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+anchor)
            anchor='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");';text=edit(text,anchor,'    if(!r->code)r->code=ps4java_gpu_java_tls(env,stage);\n'+anchor)
        current=out/name;current.write_text(text);bind(current);newobj=out/(current.stem+'.o');oldobj=compile(previous,current,newobj);objects[name]=bind(newobj);replacements[oldobj]=str(newobj);sources.append(dict(previous=bind(previous),current=bind(current)))
    elf=out/'gpu-tls-session.elf';replacements[old['executable']['path']]=str(elf)
    link=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
    for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
    link.insert(link.index(old['activeJvmArchive']['path']),str(obj))
    for a in link:
        if Path(a).is_file():bind(a)
    run(link,'strict-tls-session-link');bind(elf)
    bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild']);actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual['strictLink']=bind(elf)
    actualpath=out/'tls-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'tls-session-patches.json';patch.write_text(json.dumps(dict(sources=sources,headers=headers),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.53',probe='native-java-gpu-window-v153',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(obj)],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),classLoadLogPath=old['classLoadLogPath'].replace('v152','v153').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v152','v153').replace(old['buildId'],build_id),tlsReference=bind(ROOT/'artifacts/java-tls-loopback-reference-v1.json'),tlsSessionReference=bind(ROOT/'artifacts/tls-jni-session-reference-v1.json'),tlsSessionSource=jni['source'],tlsSessionObject=bind(obj),tlsPayloads={'runtime/ps4-tls-loopback-probe.jar':ref['probeJar']},tlsExpectedMask=127,tlsExpectedChecks=53,tlsExpectedCheckpoints=15,tlsPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.52.json'),tlsPreviousAccepted=bind(ROOT/'artifacts/gpu-window-console-1.52-success.json'),tlsPatch=bind(patch),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Preserves accepted152 VM/eight-module image/4424-entry static JNI, GPU/audio/input and all60 runtime payloads. Adds a bounded TLS1.3 SSLEngine/IPv4-loopback fixture with explicit SUN NativePRNGNonBlocking, standard PKIX/HTTPS identification, PUBLIC TEST identity, seven scenarios/53 assertions and15 scoped checkpoints. No system trust-store change, live credentials, external HTTPS/auth/game, JIT or performance claim.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),buildId=build_id)))
if __name__=='__main__':main()
