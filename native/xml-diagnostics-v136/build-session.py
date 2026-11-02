"""GPU1.36: source XML/beans image, explicit XML JNI fixture and per-run logs."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.36.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-xml-session-1.36')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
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
    bind(__file__);old=read('gpu-java-window-build-1.35.json');image=read('java-xml-image-v1.json');vm=read('hotspot-xml-vm-v1.json');ref=read('xml-java-session-reference-v1.json')
    assert image['probeChecks']==ref['expectedChecks']==16 and len(ref['cases'])==4
    for r in old['inputs']:inputs.setdefault(str(Path(r['path']).resolve()),r)
    for report in (image,vm,ref):
        for r in report['inputs']:
            key=str(Path(r['path']).resolve())
            if key in inputs:assert inputs[key]==r,key
            else:inputs[key]=r
    for r in (vm['hotspotArchive'],image['runtimeImage'],image['probeJar']):bind(r['path'],r)
    build_id=str(uuid.uuid4());oldout=Path(old['outputDirectory'])
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    headers=[]
    for n in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        before=(oldout/n).read_text();text=before
        if n=='zero_probe_inputs.h':
            assert text.count(old['runtimeImage']['sha256'])==1 and text.count(str(old['runtimeImage']['bytes'])+'ULL')==1
            text=text.replace(old['runtimeImage']['sha256'],image['runtimeImage']['sha256']).replace(str(old['runtimeImage']['bytes'])+'ULL',str(image['runtimeImage']['bytes'])+'ULL')
        (out/n).write_text(text);headers.append(dict(previous=bind(oldout/n),current=bind(out/n)))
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
    xml_source=ROOT/'native/xml-image-v1/session.cpp';bind(xml_source,ref['source'])
    c=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==old['bootstrapSource']['path']))
    c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(xml_source);xmlobj=out/'xml_session.o';c[c.index('-o')+1]=str(xmlobj);run(c,'compile-checked-xml-session');bind(xmlobj)
    log_path='/data/ps4java/gpu-probe/v136-'+build_id+'-{run}-class-load.log';log_option='-Xlog:class+load=info,class+init=info,exceptions=info:file='+log_path+'::filecount=0'
    patches=[];replacements={};objects={}
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        original=oldout/name;bind(original);before=original.read_text();text=before.replace('1.35','1.36').replace('v135','v136')
        if name=='main.c':
            a='extern void ps4java_gpu_java_nio_filesystem_json(FILE*);';text=replace(text,a,a+'\nextern void ps4java_gpu_java_xml_json(FILE*);')
            a='ps4java_gpu_java_nio_filesystem_json(out);';text=replace(text,a,a+'ps4java_gpu_java_xml_json(out);')
        elif name=='zero_bootstrap_gpu.cpp':
            text='extern "C" int ps4java_gpu_java_xml(struct JNIEnv_*,void (*)(const char*));\n'+text
            text=replace(text,old['classLoadLogOption'].replace('v135','v136'),log_option.replace('{run}','%llu'))
            a='    JavaVMOption options[]={'
            addition='    char run_log_option[512];\n    const int run_log_length=snprintf(run_log_option,sizeof(run_log_option),"'+log_option.replace('{run}','%llu')+'",ps4java_gpu_nio_run_id());\n    if(run_log_length<0||static_cast<size_t>(run_log_length)>=sizeof(run_log_option))return r->code=EOVERFLOW;\n'
            text=replace(text,a,addition+a)
            text=replace(text,'{const_cast<char*>("'+log_option.replace('{run}','%llu')+'"),nullptr}','{run_log_option,nullptr}')
            text=replace(text,':/app0/runtime/ps4-nio-filesystem-probe.jar"',':/app0/runtime/ps4-nio-filesystem-probe.jar:/app0/runtime/ps4-xml-runtime-probe.jar"')
            text=replace(text,'--add-modules=jdk.unsupported,java.management,java.logging','--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop')
            a='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';row=image['probeJar'];text=replace(text,a,'    if(check_file("/app0/runtime/ps4-xml-runtime-probe.jar",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+a)
            # Same run ID is used in native records, NIO temporary and VM log.
            text=replace(text,'v136-'+old['buildId']+'-%llu-nio.dat','v136-'+build_id+'-%llu-nio.dat')
            destroy='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
            assert text.count(destroy)==1
            text=replace(text,destroy,'    if(!r->code)r->code=ps4java_gpu_java_xml(env,stage);\n'+destroy)
        src=out/name;src.write_text(text);bind(src)
        c=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(original)))
        c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(src);previous=c[c.index('-o')+1];obj=out/(src.stem+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);objects[name]=bind(obj);replacements[previous]=str(obj);patches.append(dict(previous=bind(original),current=bind(src)))
    c=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']));replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path'];elf=out/'gpu-xml-session.elf';replacements[old['executable']['path']]=str(elf)
    for a,b in replacements.items():assert c.count(a)==1,a;c[c.index(a)]=b
    c.insert(c.index(vm['hotspotArchive']['path']),str(xmlobj))
    for a in c:
        if Path(a).is_file():bind(a)
    run(c,'strict-xml-session-link');bind(elf)
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild']);actual.update(hotspotArchive=vm['hotspotArchive'],runtimeImage=image['runtimeImage'],strictLink=bind(elf),xmlImageBuild=bind(ROOT/'artifacts/java-xml-image-v1.json'),xmlVmBuild=bind(ROOT/'artifacts/hotspot-xml-vm-v1.json'));actualpath=out/'xml-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'xml-source-patches.json';patch.write_text(json.dumps(dict(sources=patches,headers=headers),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.36',probe='native-java-gpu-window-v136',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[bind(xmlobj)],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),activeJvmArchive=vm['hotspotArchive'],preservedJvmArchive=vm['hotspotArchive'],managementFeatureBuild=bind(ROOT/'artifacts/hotspot-xml-vm-v1.json'),runtimeImage=image['runtimeImage'],runtimeImageBuild=bind(ROOT/'artifacts/java-xml-image-v1.json'),imageGateBytes=image['runtimeImage']['bytes'],classLoadLogPath=log_path,classLoadLogOption=log_option,xmlImageBuild=bind(ROOT/'artifacts/java-xml-image-v1.json'),xmlVmBuild=bind(ROOT/'artifacts/hotspot-xml-vm-v1.json'),xmlSessionReference=bind(ROOT/'artifacts/xml-java-session-reference-v1.json'),xmlSessionSource=bind(xml_source),xmlSessionObject=bind(xmlobj),xmlPayloads={'runtime/ps4-xml-runtime-probe.jar':image['probeJar']},xmlExpectedChecks=16,xmlPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.35.json'),xmlPatch=bind(patch),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='All1.35 native implementations and old Java fixtures preserved. Adds source XML/two JavaBeans event types, exact VM image-size constant,16-check XML JNI session and per-run VM diagnostics. Not a target success or logging stability claim.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],version='1.36',report=str(target))))
if __name__=='__main__':main()
