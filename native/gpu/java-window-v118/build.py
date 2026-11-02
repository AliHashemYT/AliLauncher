"""Link actual Java GLFW GPU window execution after the preserved native baseline."""
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=d)
def main():
    inputs={};commands=[]
    def bind(p,expected=None):
        row=binding(p)
        if expected and row['sha256']!=expected['sha256']:raise ValueError('Changed bound input '+str(p))
        if row['path'] in inputs and inputs[row['path']]!=row:raise ValueError('Input mutated')
        inputs[row['path']]=row;return row
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    prior=read('gpu-java-window-build-1.17.json');runtime=read('openjdk-zero-glfw-candidate.json');old=read('openjdk-zero-opengl-candidate.json')
    java=read('glfw-java-port-build.json');base=read('openjdk-runtime-image.json');unsupported=read('openjdk-unsupported-image.json')
    for d in (prior,runtime,java):
        for row in d['inputs']:bind(row['path'],row)
    assert prior['appVersion']=='1.17' and runtime['staticBindings']==4054
    for p in (HERE/'build.py',HERE/'Ps4JavaGpuWindowSession.java',HERE/'java_window.cpp'):bind(p)
    out=Path('D:/PS4-Java-Builds/gpu-java-window-1.18')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def run(cmd,name):
        cmd=list(map(str,cmd));bind(cmd[0]);execute=cmd;response=None
        if name.startswith('strict'):
            response=out/(name+'.rsp');args=[a.replace('\\','/') for a in cmd[1:]];response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execute=[cmd[0],'@'+str(response)]
        p=subprocess.run(execute,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=cmd,executionCommand=execute,responseFile=binding(response) if response else None,exitCode=p.returncode,log=bind(log)))
        if p.returncode:raise ValueError('Build failed '+str(log))
        if name.startswith('compile'):
            for line in p.stderr.splitlines():
                m=re.fullmatch(r'\.+ (.+)',line)
                if m:bind(m.group(1))
        return p.stdout
    # Compile genuine Java17 bytecode against the existing actual Orbis LWJGL JARs.
    template=list(next(c['command'] for c in java['commands'] if '-d' in c['command']))
    classes=out/'classes';classes.mkdir();end=template.index('-d')
    template=template[:end]+['-d',str(classes),str(HERE/'Ps4JavaGpuWindowSession.java')]
    cp=template.index('-cp');template[cp+1]=os.pathsep.join([prior['coreJar']['path'],prior['glJar']['path'],java['jar']['path']])
    run(template,'compile-java-window')
    jar=out/'ps4-java-gpu-window.jar'
    with zipfile.ZipFile(jar,'w') as z:
        for p in sorted(classes.rglob('*.class')):
            bind(p);info=zipfile.ZipInfo(p.relative_to(classes).as_posix(),(2026,10,15,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
    helper=bind(jar);glfw=bind(java['jar']['path'],java['jar']);build_id=str(uuid.uuid4());identity=out/'identity.h'
    identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+prior['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+prior['eglArchiveSetSha256']+'"\n');bind(identity)
    source=Path(prior['bootstrapSource']['path']).read_text().replace('hs_err_gpu1.17.log','hs_err_gpu1.18.log')
    source='extern "C" int ps4java_gpu_java_window(struct JNIEnv_*);\n'+source
    anchor='    JavaVM* vm=nullptr;JNIEnv* env=nullptr;'
    preflight='    uint64_t window_bytes=0;char window_sha[65]={};\n'
    for name,row in [('lwjgl-orbis-glfw-3.3.1.jar',glfw),('ps4-java-gpu-window.jar',helper)]:
        preflight+='    if(check_file("/app0/runtime/'+name+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
    assert source.count(anchor)==1;source=source.replace(anchor,preflight+anchor)
    anchor=':/app0/runtime/ps4-java-opengl-probe.jar'
    assert source.count(anchor)==1;source=source.replace(anchor,anchor+':/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar:/app0/runtime/ps4-java-gpu-window.jar')
    anchor='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
    assert source.count(anchor)==1;source=source.replace(anchor,'    if(!r->code)r->code=ps4java_gpu_java_window(env);\n'+anchor)
    bootstrap=out/'zero_bootstrap_gpu.cpp';bootstrap.write_text(source);bind(bootstrap)
    main=out/'main.c';source=(ROOT/'native/gpu/window-v117/main.c').read_text().replace('1.17','1.18').replace('v117','v118')
    source=source.replace('extern void ps4java_gpu_java_json(FILE*);','extern void ps4java_gpu_java_json(FILE*);\nextern void ps4java_gpu_java_window_json(FILE*);')
    source=source.replace('ps4java_gpu_java_json(out);','ps4java_gpu_java_json(out);ps4java_gpu_java_window_json(out);')
    main.write_text(source);bind(main)
    session=out/'java_session.cpp';source=(ROOT/'native/gpu/java/java_session.cpp').read_text();source='extern "C" int ps4java_gpu_java_window_verified(void);\n'+source
    source=source.replace('return !report.code &&','return ps4java_gpu_java_window_verified() && !report.code &&');session.write_text(source);bind(session)
    c=list(next(c['command'] for c in prior['commands'] if '-c' in c['command'] and Path(c['command'][c['command'].index('-c')+1]).name=='main.c'))
    c=[str(out) if a==prior['outputDirectory'] else a for a in c];c[1:1]=['-I',str(ROOT/'native/gpu/window-v117')]
    cpp=list(next(c['command'] for c in prior['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==prior['bootstrapSource']['path']))
    # Generated sources retain the original relative project header resolution.
    cpp[1:1]=['-I',str(ROOT/'native/gpu/java')]
    c[1:1]=['-I',str(ROOT/'native/gpu/window-v117')]
    fault=out/'fault.c';fault.write_text((ROOT/'native/gpu/window-v117/fault.c').read_text().replace('1.17','1.18'));bind(fault)
    objects=[]
    for src,template in [(main,c),(bootstrap,cpp),(session,cpp),(HERE/'java_window.cpp',cpp),(fault,c)]:
        obj=out/(src.stem+'.o');cmd=list(template);cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+src.stem);objects.append(bind(obj))
    command=list(next(c['command'] for c in prior['commands'] if '-pie' in c['command']))
    replacements={prior['mainObject']['path']:objects[0]['path'],next(r['path'] for r in prior['sessionObjects'] if Path(r['path']).name=='zero-bootstrap-gpu.o'):objects[1]['path'],
        old['hotspotArchive']['path']:runtime['hotspotArchive']['path'],old['tableObject']['path']:runtime['tableObject']['path']}
    old_session=next(a for a in command if Path(a).name=='gpu-java-session.o');replacements[old_session]=objects[2]['path']
    old_fault=next(a for a in command if Path(a).name=='fault.c.o');replacements[old_fault]=objects[4]['path']
    for a,b in replacements.items():assert command.count(a)==1;command[command.index(a)]=b
    command[1:1]=[objects[3]['path'],runtime['providerObject']['path'],runtime['inputObject']['path']]
    elf=out/'gpu-java-window.elf';command[command.index('-o')+1]=str(elf)
    for a in command:
        if Path(a).is_file():bind(a)
    run(command,'strict-java-glfw-window-link');bind(elf)
    symbols=run([llvm/'llvm-nm.exe','--defined-only',elf],'defined-symbols');defined={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=3}
    names=re.findall(r'\{"([^"\n]+)"',Path(runtime['tableSource']['path']).read_text());assert len(names)==4054 and set(names)<=defined
    assert set(prior['nativeEntrypointRetention']['symbols'])<=defined
    report={k:v for k,v in prior.items() if k not in ('inputs','commands')}
    report.update(appVersion='1.18',probe='native-java-gpu-window-v118',buildId=build_id,outputDirectory=str(out),inputs=list(inputs.values()),commands=commands,
        executable=binding(elf),identityHeader=binding(identity),mainObject=objects[0],sessionObjects=objects[1:],bootstrapSource=binding(bootstrap),
        actualGlfwRuntimeBuild=bind(ROOT/'artifacts/openjdk-zero-glfw-candidate.json'),preservedJvmArchive=runtime['hotspotArchive'],staticBindings=4054,
        javaGlfwJar=glfw,javaWindowJar=helper,javaWindowCandidate=True,javaWindowExpectedResult=511,javaWindowExpectedFlips=5,
        consoleTested=False,javaGlfwWindowHandoffVerified=False,nativePlay=False,scope='Actual Java GLFW window, GL32 capabilities, shader drawing, guarded Java readbacks and swaps, native flip observation, joined Java worker and JVM shutdown. Native baseline preserved; no console result yet.')
    for row in inputs.values():assert binding(row['path'])==row
    report['inputs']=list(inputs.values());target=ROOT/'artifacts/gpu-java-window-build-1.18.json';assert not (ROOT/'artifacts/gpu-window-delivery-1.18.json').exists();target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],report=str(target))))
if __name__=='__main__':main()
