"""Preserve GPU1.44; append an isolated official-client argument-validation probe."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
CLIENT_TARGET='/data/ps4java/runtime-validation/minecraft-1.20.1-client.jar'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=digest)

def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.45.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-minecraft-entry-session-1.45')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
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
    bind(__file__);old=read('gpu-java-window-build-1.44.json');ref=read('minecraft-entry-probe-reference-v1.json');jni=read('minecraft-entry-session-reference-v1.json')
    assert ref['expectedChecks']==jni['expectedChecks']==8 and len(jni['cases'])==4
    assert old['staticBindings']==4424
    for data in (old,ref,jni):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,key
            else:inputs[key]=row
    for row in (ref['fixtureJar'],ref['officialClient']):bind(row['path'],row)
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());patches=[];replacements={};objects={}
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    def replace(text,before,after):assert text.count(before)==1,(before,text.count(before));return text.replace(before,after)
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
    source=ROOT/'native/minecraft-entry-probe-v1/session.cpp';bind(source,jni['source']);obj=out/'minecraft_entry_session.o'
    c=list(next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==old['bootstrapSource']['path']))
    c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);run(c,'compile-checked-minecraft-entry-session');bind(obj)
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        previous=oldout/name;bind(previous);text=previous.read_text().replace('1.44','1.45').replace('v144','v145').replace(old['buildId'],build_id)
        if name=='main.c':
            anchor='extern void ps4java_gpu_java_zipfs_json(FILE*);';text=replace(text,anchor,anchor+'\nextern void ps4java_gpu_java_minecraft_entry_json(FILE*);')
            anchor='ps4java_gpu_java_zipfs_json(out);';text=replace(text,anchor,anchor+'ps4java_gpu_java_minecraft_entry_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_minecraft_entry(struct JNIEnv_*,void (*)(const char*),const char*);\n'+text
            text=replace(text,':/app0/runtime/ps4-zipfs-runtime-probe.jar"',':/app0/runtime/ps4-zipfs-runtime-probe.jar:/app0/runtime/ps4-minecraft-entry-probe.jar"')
            text=replace(text,'"-Xmx32m"','"-Xmx128m"')
            row=ref['fixtureJar'];anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;'
            checks='    if(check_file("/app0/runtime/ps4-minecraft-entry-probe.jar",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
            client=ref['officialClient'];checks+='    if(check_file("'+CLIENT_TARGET+'",'+str(client['bytes'])+',"'+client['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
            text=replace(text,anchor,checks+anchor)
            anchor='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
            text=replace(text,anchor,'    if(!r->code)r->code=ps4java_gpu_java_minecraft_entry(env,stage,"'+CLIENT_TARGET+'");\n'+anchor)
        current=out/name;current.write_text(text);bind(current)
        c=list(next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(previous)))
        c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(current);oldobject=c[c.index('-o')+1];newobject=out/(current.stem+'.o');c[c.index('-o')+1]=str(newobject);run(c,'compile-'+current.stem);objects[name]=bind(newobject);replacements[oldobject]=str(newobject);patches.append(dict(previous=bind(previous),current=bind(current)))
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    elf=out/'gpu-minecraft-entry-session.elf';replacements[old['executable']['path']]=str(elf)
    c=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
    for before,after in replacements.items():assert c.count(before)==1,before;c[c.index(before)]=after
    c.insert(c.index(old['activeJvmArchive']['path']),str(obj))
    for arg in c:
        if Path(arg).is_file():bind(arg)
    run(c,'strict-minecraft-entry-session-link');bind(elf)
    actual['strictLink']=bind(elf)
    actualpath=out/'entry-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'entry-source-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.45',probe='native-java-gpu-window-v145',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(obj)],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),
        classLoadLogPath=old['classLoadLogPath'].replace('v144','v145').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v144','v145').replace(old['buildId'],build_id),
        entryProbeReference=bind(ROOT/'artifacts/minecraft-entry-probe-reference-v1.json'),entrySessionReference=bind(ROOT/'artifacts/minecraft-entry-session-reference-v1.json'),entrySessionSource=bind(source),entrySessionObject=bind(obj),
        entryPayloads={'runtime/ps4-minecraft-entry-probe.jar':ref['fixtureJar']},entryClient=ref['officialClient'],entryClientTarget=CLIENT_TARGET,entryExpectedChecks=8,entryHeapMiB=128,entryPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.44.json'),entryPatch=bind(patch),
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Preserves1.44 source image, Zero VM,4424-entry registry, native graphics/input/audio and all old Java fixtures. Appends8 isolated official-client entry/rejection checks with128MiB heap; exact client remains separate from PKG. No credentials or game/world attempt.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],version='1.45',report=str(target))))
if __name__=='__main__':main()
