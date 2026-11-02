"""GPU1.38: preserve1.37 and add a bounded Java BSD selector/pipe workload."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.38.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-selector-session-1.38')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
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
    bind(__file__);old=read('gpu-java-window-build-1.37.json');runtime=read('hotspot-nio-selector-v1.json')
    probe=read('nio-selector-java-probe-v2.json');ref=read('nio-selector-java-session-reference-v2.json');wake=read('nio-selector-wakeup-deadlines-v2.json')
    assert runtime['staticBindings']==4398 and runtime['preservedBindings']==4378 and not runtime['hotspotArchiveChanged'] and not runtime['javaImageChanged'] and not runtime['firmwareModulesChanged']
    assert probe['expectedChecks']==ref['expectedChecks']==40 and ref['probeBuild']==bind(ROOT/'artifacts/nio-selector-java-probe-v2.json') and len(ref['cases'])==4 and len(wake['cases'])==2 and wake['productionSourceUnchanged']
    for data in (old,runtime,probe,ref,wake):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,key
            else:inputs[key]=row
    for key in ('hotspotArchive','runtimeImage'):assert runtime[key]==old['activeJvmArchive' if key=='hotspotArchive' else key]
    jar=probe['probeJar'];bind(jar['path'],jar);oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());patches=[];replacements={};objects={}
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,n):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(n+'.rsp');args=[s.replace('\\','/') for s in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for l in p.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',l)
            if m and Path(m[1]).is_file():bind(m[1])
    def replace(text,a,b):assert text.count(a)==1,(a,text.count(a));return text.replace(a,b)
    source=ROOT/'native/nio-selector-probe-v2/session.cpp';bind(source,ref['source']);obj=out/'selector_session.o'
    c=list(next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==old['bootstrapSource']['path']))
    c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);run(c,'compile-checked-selector-session');bind(obj)
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        original=oldout/name;bind(original);text=original.read_text().replace('1.37','1.38').replace('v137','v138').replace(old['buildId'],build_id)
        if name=='main.c':
            a='extern void ps4java_gpu_java_xml_json(FILE*);';text=replace(text,a,a+'\nextern void ps4java_gpu_java_selector_json(FILE*);')
            a='ps4java_gpu_java_xml_json(out);';text=replace(text,a,a+'ps4java_gpu_java_selector_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_selector(struct JNIEnv_*,void (*)(const char*));\n'+text
            text=replace(text,':/app0/runtime/ps4-xml-runtime-probe.jar"',':/app0/runtime/ps4-xml-runtime-probe.jar:/app0/runtime/ps4-selector-runtime-probe.jar"')
            a='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;'
            text=replace(text,a,'    if(check_file("/app0/runtime/ps4-selector-runtime-probe.jar",'+str(jar['bytes'])+',"'+jar['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+a)
            a='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
            text=replace(text,a,'    if(!r->code)r->code=ps4java_gpu_java_selector(env,stage);\n'+a)
        src=out/name;src.write_text(text);bind(src)
        c=list(next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(original)))
        c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(src);previous=c[c.index('-o')+1];current=out/(src.stem+'.o');c[c.index('-o')+1]=str(current);run(c,'compile-'+src.stem);objects[name]=bind(current);replacements[previous]=str(current);patches.append(dict(previous=bind(original),current=bind(src)))
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    replacements[actual['tableObject']['path']]=runtime['tableObject']['path'];elf=out/'gpu-selector-session.elf';replacements[old['executable']['path']]=str(elf)
    c=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
    for before,after in replacements.items():assert c.count(before)==1,before;c[c.index(before)]=after
    c[c.index(old['activeJvmArchive']['path']):c.index(old['activeJvmArchive']['path'])]=[str(obj),runtime['nativeArchives'][0]['path']]
    for a in c:
        if Path(a).is_file():bind(a)
    run(c,'strict-selector-session-link');bind(elf)
    actual.update(status='compiled_current_vm_registry_with_selector_extension',staticBindings=4398,baselineBindingsPreserved=4378,tableSource=runtime['tableSource'],tableObject=runtime['tableObject'],strictLink=bind(elf),selectorRuntimeBuild=bind(ROOT/'artifacts/hotspot-nio-selector-v1.json'),addedSelectorBindings=runtime['addedBindings'])
    actualpath=out/'selector-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'selector-source-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.38',probe='native-java-gpu-window-v138',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(obj)],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),staticBindings=4398,
        classLoadLogPath=old['classLoadLogPath'].replace('v137','v138').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v137','v138').replace(old['buildId'],build_id),
        selectorRuntimeBuild=bind(ROOT/'artifacts/hotspot-nio-selector-v1.json'),selectorProbeBuild=bind(ROOT/'artifacts/nio-selector-java-probe-v2.json'),selectorWakeupReference=bind(ROOT/'artifacts/nio-selector-wakeup-deadlines-v2.json'),
        selectorSessionReference=bind(ROOT/'artifacts/nio-selector-java-session-reference-v2.json'),selectorSessionSource=bind(source),selectorSessionObject=bind(obj),selectorPayloads={'runtime/ps4-selector-runtime-probe.jar':jar},
        selectorExpectedChecks=40,selectorPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.37.json'),selectorPatch=bind(patch),
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Preserves1.37 VM/image/all old Java fixtures and GPU/input/audio/NIO/XML. Adds20 real BSD selector/pipe/Net initializer natives and one bounded40-check Java local readiness/wakeup/cleanup fixture. No new physical input exercise. Target selector/TCP/TLS/Minecraft remain unverified.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],version='1.38',report=str(target))))
if __name__=='__main__':main()
