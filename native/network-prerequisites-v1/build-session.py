"""Append bounded network/OS-random prerequisites to the accepted1.47 session."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.48.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-network-prerequisites-1.48')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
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
    bind(__file__);old=read('gpu-java-window-build-1.47.json');accepted=read('gpu-window-console-1.47-success.json');ref=read('network-prerequisites-reference-v1.json')
    assert accepted['selectedCombinedAssertions']==312 and accepted['cleanExitUserConfirmed'] and accepted['nativeBuild']==binding(ROOT/'artifacts/gpu-java-window-build-1.47.json')
    assert ref['expectedDnsChecks']==8 and ref['expectedNativePrngChecks']==12 and ref['caseCount']==14 and not ref['fallbackRandomAllowed'] and not ref['consoleTested']
    for data in (old,ref):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,key
            else:inputs[key]=row
    for row in (ref['probeJar'],ref['sessionSource'],ref['randomDeviceSource']):bind(row['path'],row)
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());patches=[];replacements={};objects={}
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        bind(oldout/name);(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(name+'.rsp');args=[s.replace('\\','/') for s in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for line in p.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
    def once(text,a,b):assert text.count(a)==1,(a,text.count(a));return text.replace(a,b)
    obj=out/'network_prerequisites_session.o';c=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==old['bootstrapSource']['path']));c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(HERE/'session.cpp');c[c.index('-o')+1]=str(obj);run(c,'compile-network-prerequisites-session');bind(obj)
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        before=oldout/name;bind(before);text=before.read_text().replace('1.47','1.48').replace('v147','v148').replace(old['buildId'],build_id)
        if name=='main.c':
            a='extern void ps4java_gpu_java_minecraft_entry_json(FILE*);';text=once(text,a,a+'\nextern void ps4java_gpu_java_network_prerequisites_json(FILE*);')
            a='ps4java_gpu_java_minecraft_entry_json(out);';text=once(text,a,a+'ps4java_gpu_java_network_prerequisites_json(out);')
        if name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_network_prerequisites(struct JNIEnv_*,void (*)(const char*));\n'+text
            text=once(text,':/app0/runtime/ps4-minecraft-entry-probe.jar"',':/app0/runtime/ps4-minecraft-entry-probe.jar:/app0/runtime/ps4-network-prerequisites.jar"')
            row=ref['probeJar'];a='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';extra='    if(check_file("/app0/runtime/ps4-network-prerequisites.jar",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n';text=once(text,a,extra+a)
            a='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");';text=once(text,a,'    if(!r->code)r->code=ps4java_gpu_java_network_prerequisites(env,stage);\n'+a)
        current=out/name;current.write_text(text);bind(current)
        c=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(before)));c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(current);oldobj=c[c.index('-o')+1];newobj=out/(current.stem+'.o');c[c.index('-o')+1]=str(newobj);run(c,'compile-'+current.stem);objects[name]=bind(newobj);replacements[oldobj]=str(newobj);patches.append(dict(previous=bind(before),current=bind(current)))
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    elf=out/'gpu-network-prerequisites.elf';replacements[old['executable']['path']]=str(elf)
    c=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    for a,b in replacements.items():assert c.count(a)==1,a;c[c.index(a)]=b
    c.insert(c.index(old['activeJvmArchive']['path']),str(obj))
    for a in c:
        if Path(a).is_file():bind(a)
    run(c,'strict-network-prerequisites-session-link');bind(elf)
    actual['strictLink']=bind(elf);actualpath=out/'network-prerequisites-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'network-prerequisites-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.48',probe='native-java-gpu-window-v148',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[bind(obj)],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),classLoadLogPath=old['classLoadLogPath'].replace('v147','v148').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v147','v148').replace(old['buildId'],build_id),networkPrerequisiteReference=bind(ROOT/'artifacts/network-prerequisites-reference-v1.json'),networkPrerequisiteSource=ref['sessionSource'],networkPrerequisiteObject=bind(obj),networkPrerequisitePayloads={'runtime/ps4-network-prerequisites.jar':ref['probeJar']},networkPrerequisitePreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.47.json'),networkPrerequisitePatch=bind(patch),networkDnsExpectedChecks=8,networkNativePrngExpectedChecks=12,commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Preserves accepted1.47 VM/image/4424registry and312 Java assertions, GPU/input/audio. Adds explicit public-host DNS8 and SUN NativePRNGNonBlocking12 operational checks plus bounded64byte nonblocking OS random-device observation. No weak fallback, TLS, credentials, entropy-strength proof or actual game/world launch.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),buildId=build_id)))
if __name__=='__main__':main()
