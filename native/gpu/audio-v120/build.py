"""Preserve the console-verified Java GLFW GPU session and add real OpenAL."""
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,shlex,shutil,struct,subprocess,uuid,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
NEW={'JNI_OnLoad_lwjgl_openal','Java_org_lwjgl_openal_OrbisOpenALLibrary_lookup','Java_org_lwjgl_openal_OrbisOpenALLibrary_moduleHandle'}
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=d)
def main():
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value['sha256']==row['sha256'],str(p)
        if value['path'] in inputs:assert value==inputs[value['path']]
        inputs[value['path']]=value;return value
    def read(n):
        p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    prior=read('gpu-java-window-build-1.18.json');runtime=read('openjdk-zero-glfw-candidate.json');audio=read('openal-embedded-runtime-build.json');java=read('openal-lwjgl-java-build.json');reference=read('openal-lwjgl-java-reference-1.19.json')
    for d in (prior,runtime,audio,java,reference):
        for row in d['inputs']:bind(row['path'],row)
    assert prior['staticBindings']==4054 and audio['status']=='compiled_and_strict_linked_full_jvm_real_audioout'
    assert reference['status']=='passed_real_java_lwjgl_openal_audioout_reference' and len(reference['cases'])==3
    out=Path('D:/PS4-Java-Builds/gpu-java-audio-1.20')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);execute=cmd;response=None
        if name.startswith('strict'):
            response=out/(name+'.rsp');args=[a.replace('\\','/') for a in cmd[1:]];response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execute=[cmd[0],'@'+str(response)]
        p=subprocess.run(execute,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=cmd,executionCommand=execute,responseFile=binding(response) if response else None,exitCode=p.returncode,log=bind(log)))
        if p.returncode:raise ValueError(name+' failed '+str(log))
        if name.startswith('compile'):
            for line in p.stderr.splitlines():
                m=re.fullmatch(r'\.+ (.+)',line)
                if m:bind(m.group(1))
        return p.stdout
    bind(__file__)
    # Keep every4054 existing entry and all non-registry VM members unchanged.
    text=Path(runtime['registrySource']['path']).read_text();anchor=' && strcmp(name, "JNI_OnLoad_lwjgl_glfw")';assert text.count(anchor)==1 and 'count > 4096' in text
    registry=out/'zero-builtin-registry.cpp';registry.write_text(text.replace(anchor,anchor+' && strcmp(name, "JNI_OnLoad_lwjgl_openal")'));registry_obj=out/'zero-builtin-registry.o'
    cmd=list(next(c['command'] for c in runtime['commands'] if Path(c['log']).stem=='compile-registry'));cmd[cmd.index('-c')+1]=str(registry);cmd[cmd.index('-o')+1]=str(registry_obj);run(cmd,'compile-registry')
    prefix,rest=Path(runtime['tableSource']['path']).read_text().split('static const Ps4jvmBuiltinSymbol table[] = {\n',1);rows,suffix=rest.split('};\n',1);names=dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},',rows));original=dict(names);assert len(names)==4054 and not NEW&set(names)
    for i,name in enumerate(sorted(NEW)):
        if name.startswith('JNI_OnLoad'):alias=name;prefix+='extern "C" JNIEXPORT jint JNICALL '+name+'(JavaVM*,void*);\n'
        else:alias='audio_builtin_symbol_'+str(i);prefix+='extern "C" void '+alias+'(void) __asm__("'+name+'");\n'
        names[name]='reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')'
    table=out/'zero-builtin-table.cpp';table.write_text(prefix+'static const Ps4jvmBuiltinSymbol table[] = {\n'+''.join('  {"'+k+'", '+v+'},\n' for k,v in sorted(names.items()))+'};\n'+suffix);table_obj=out/'zero-builtin-table.o'
    cmd=list(next(c['command'] for c in runtime['commands'] if Path(c['log']).stem=='compile-table'));cmd[cmd.index('-c')+1]=str(table);cmd[cmd.index('-o')+1]=str(table_obj);run(cmd,'compile-table')
    ar_tools=ROOT/'native/libnio/build-runtime-candidate.py';bind(ar_tools);s=importlib.util.spec_from_file_location('audio_ar',ar_tools);ar=importlib.util.module_from_spec(s);s.loader.exec_module(ar)
    archive=out/'libhotspot-zero-glfw-openal.a';shutil.copyfile(runtime['hotspotArchive']['path'],archive);before=ar.ar_members(archive);run([llvm/'llvm-ar.exe','r',archive,registry_obj],'replace-private-registry');after=ar.ar_members(archive)
    assert set(before)==set(after) and all(before[k]==after[k] for k in before if k!='zero-builtin-registry.o') and len(names)==4057
    for p in (registry,registry_obj,table,table_obj,archive):bind(p)
    actual=dict(schema=1,status='compiled_audio_glfw_registry_extension',staticBindings=4057,baselineBindingsPreserved=4054,addedBindings=sorted(NEW),registryCapacity=4096,preservedVmMembers=len(before)-1,preservedVmMemberHashes={k:v for k,v in before.items() if k!='zero-builtin-registry.o'},hotspotArchive=binding(archive),registrySource=binding(registry),tableSource=binding(table),tableObject=binding(table_obj),inputs=list(inputs.values()),consoleTested=False,nativePlay=False)
    actual_path=out/'audio-runtime.json';actual_path.write_text(json.dumps(actual,indent=2)+'\n');bind(actual_path)
    # Existing OpenAL fixture is unchanged; only a joined Java-worker wrapper is added.
    classes=out/'classes';classes.mkdir();template=list(next(c['command'] for c in prior['commands'] if '-d' in c['command']));pos=template.index('-d');template=template[:pos]+['-d',str(classes),str(HERE/'Ps4JavaAudioSession.java')]
    template[template.index('-cp')+1]=os.pathsep.join([prior['coreJar']['path'],java['jar']['path']]);bind(HERE/'Ps4JavaAudioSession.java');run(template,'compile-audio-java')
    helper=out/'ps4-java-audio-session.jar'
    with zipfile.ZipFile(helper,'w') as z:
        for p in sorted(classes.rglob('*.class')):
            bind(p);info=zipfile.ZipInfo(p.relative_to(classes).as_posix(),(2026,10,15,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
    helper_row=bind(helper);audio_jar=bind(java['jar']['path'],java['jar']);probe_result=reference['cases'][0]['probe'];assert probe_result['checks']==30
    audio_identity=out/'audio_identity.h';audio_identity.write_text('#define PS4JAVA_EXPECTED_AUDIO_RESULT '+json.dumps(json.dumps(probe_result,separators=(',',':')))+'\n');bind(audio_identity)
    build_id=str(uuid.uuid4());identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+prior['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+prior['eglArchiveSetSha256']+'"\n');bind(identity)
    source=Path(prior['bootstrapSource']['path']).read_text().replace('hs_err_gpu1.18.log','hs_err_gpu1.20.log');source='extern "C" int ps4java_gpu_java_audio(struct JNIEnv_*);\n'+source
    anchor='    JavaVM* vm=nullptr;JNIEnv* env=nullptr;';preflight=''
    for name,row in [('lwjgl-orbis-openal-3.3.1.jar',audio_jar),('ps4-java-audio-session.jar',helper_row)]:preflight+='    if(check_file("/app0/runtime/'+name+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
    assert source.count(anchor)==1;source=source.replace(anchor,preflight+anchor)
    anchor=':/app0/runtime/ps4-java-gpu-window.jar';assert source.count(anchor)==1;source=source.replace(anchor,anchor+':/app0/runtime/lwjgl-orbis-openal-3.3.1.jar:/app0/runtime/ps4-java-audio-session.jar')
    anchor='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");';assert source.count(anchor)==1;source=source.replace(anchor,'    if(!r->code)r->code=ps4java_gpu_java_audio(env);\n'+anchor)
    bootstrap=out/'zero_bootstrap_gpu.cpp';bootstrap.write_text(source);bind(bootstrap)
    main=out/'main.c';source=Path(prior['outputDirectory'])/'main.c'
    text=source.read_text().replace('1.18','1.20').replace('v118','v120');text=text.replace('extern void ps4java_gpu_java_json(FILE*);','extern void ps4java_gpu_java_json(FILE*);\nextern void ps4java_gpu_java_audio_json(FILE*);')
    text=text.replace('ps4java_gpu_java_window_json(out);','ps4java_gpu_java_window_json(out);ps4java_gpu_java_audio_json(out);');main.write_text(text);bind(main)
    session=out/'java_session.cpp';text=(Path(prior['outputDirectory'])/'java_session.cpp').read_text();session.write_text('extern "C" int ps4java_gpu_java_audio_verified(void);\n'+text.replace('return ps4java_gpu_java_window_verified()', 'return ps4java_gpu_java_audio_verified() && ps4java_gpu_java_window_verified()'));bind(session)
    fault=out/'fault.c';fault.write_text((Path(prior['outputDirectory'])/'fault.c').read_text().replace('1.18','1.20'));bind(fault)
    c=list(next(c['command'] for c in prior['commands'] if '-c' in c['command'] and Path(c['command'][c['command'].index('-c')+1]).name=='main.c'));c=[str(out) if a==prior['outputDirectory'] else a for a in c];c[1:1]=['-I',str(HERE)]
    cpp=list(next(c['command'] for c in prior['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==prior['bootstrapSource']['path']));cpp[1:1]=['-I',str(out),'-I',str(HERE)]
    objects=[]
    for src,template in [(main,c),(bootstrap,cpp),(session,cpp),(HERE/'audio_session.cpp',cpp),(HERE/'audio_observer.c',c),(fault,c)]:
        bind(src);obj=out/(src.stem+'.o');cmd=list(template);cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+src.stem);objects.append(bind(obj))
    command=list(next(c['command'] for c in prior['commands'] if '-pie' in c['command']))
    replacements={prior['mainObject']['path']:objects[0]['path'],prior['sessionObjects'][0]['path']:objects[1]['path'],prior['sessionObjects'][1]['path']:objects[2]['path'],prior['sessionObjects'][-1]['path']:objects[-1]['path'],runtime['hotspotArchive']['path']:str(archive),runtime['tableObject']['path']:str(table_obj)}
    for old,new in replacements.items():assert command.count(old)==1,old;command[command.index(old)]=new
    pcm=next(a for a in next(c['command'] for c in audio['commands'] if '-pie' in c['command']) if Path(a).name=='orbis_pcm-orbis.o')
    # GPU already forces the broad compat archive. Replace only its destructor
    # member with the checked real implementation; do not link duplicate providers.
    compat_old=next(a for a in command if Path(a).name=='liborbis-compat.a');compat_new=out/'liborbis-compat-audio.a';shutil.copyfile(compat_old,compat_new)
    before_compat=ar.ar_members(compat_new);dtor=out/'orbis_thread_atexit.o';shutil.copyfile(audio['compatResolution']['threadDestructor']['object']['path'],dtor);bind(dtor)
    run([llvm/'llvm-ar.exe','r',compat_new,dtor],'replace-only-private-compat-destructor');after_compat=ar.ar_members(compat_new)
    assert set(before_compat)==set(after_compat) and all(before_compat[k]==after_compat[k] for k in before_compat if k!='orbis_thread_atexit.o')
    assert before_compat['orbis_thread_atexit.o']!=after_compat['orbis_thread_atexit.o']
    command[command.index(compat_old)]=str(compat_new);bind(compat_old);bind(compat_new)
    provider_build=read('openal-lwjgl-native-build.json')
    provider_cmd=list(next(x['command'] for x in provider_build['commands'] if '-c' in x['command']))
    provider_objects=[]
    for source_name in ('provider.c','audio_calls.c'):
        src=HERE/source_name;bind(src);obj=out/(src.stem+'.o');cmd=list(provider_cmd)
        cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(out/(src.stem+'.d'))
        run(cmd,'compile-'+src.stem);provider_objects.append(bind(obj))
    bind(HERE/'audio_calls.h');bind(HERE/'calls.json')
    extra=[*[r['path'] for r in provider_objects],pcm,*[r['path'] for r in objects[3:5]]]
    command[1:1]=extra+['--wrap=ps4java_pcm_'+n for n in ['open','write','close']];command.insert(command.index('--end-group'),audio['audioOutArchive']['path']);command.append('-lSceAudioOut')
    # create-fself publishes32-byte PT_TLS alignment. Compile local-exec offsets
    # against that same block size instead of permitting conversion to shift it.
    linker_old=next(a for a in command if Path(a).name=='orbis-tls.ld');linker=out/'orbis-tls-audio.ld';text=Path(linker_old).read_text()
    assert text.count('.tls : {')==1 and text.count('*(.tbss .tbss.*);')==1
    text=text.replace('.tls : {','.tls : ALIGN(0x20) {').replace('*(.tbss .tbss.*);','*(.tbss .tbss.*);\n        . = ALIGN(0x20);')
    linker.write_text(text);bind(linker_old);bind(linker);command[command.index(linker_old)]=str(linker)
    elf=out/'gpu-java-audio.elf';command[command.index('-o')+1]=str(elf)
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-java-gpu-audio-link');bind(elf)
    data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);tls=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7]
    assert len(tls)==1 and tls[0][7]==32 and tls[0][5]==tls[0][6] and tls[0][6]%32==0
    symbols=run([llvm/'llvm-nm.exe','--defined-only',elf],'defined-symbols');defined={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=3};assert set(names)<=defined and set(prior['nativeEntrypointRetention']['symbols'])<=defined
    report={k:v for k,v in prior.items() if k not in ('inputs','commands')}
    report.update(appVersion='1.20',probe='native-java-gpu-window-v120',buildId=build_id,outputDirectory=str(out),executable=binding(elf),identityHeader=binding(identity),mainObject=objects[0],sessionObjects=objects[1:],bootstrapSource=binding(bootstrap),
        actualGlfwRuntimeBuild=binding(actual_path),actualAudioRuntimeBuild=binding(actual_path),preservedJvmArchive=binding(archive),staticBindings=4057,javaAudioJar=audio_jar,javaAudioSessionJar=helper_row,
        audioOutArchive=audio['audioOutArchive'],audioProviderObject=provider_objects[0],audioCallObserverObject=provider_objects[1],audioCallManifest=binding(HERE/'calls.json'),audioProviderBaseline=audio['providerObject'],pcmObject=binding(pcm),audioRuntimeReference=binding(ROOT/'artifacts/openal-embedded-runtime-build.json'),audioJavaReference=binding(ROOT/'artifacts/openal-lwjgl-java-reference-1.19.json'),
        compatArchive=binding(compat_new),compatArchiveOriginal=binding(compat_old),compatOnlyChangedMember='orbis_thread_atexit.o',compatPreservedMemberHashes={k:v for k,v in before_compat.items() if k!='orbis_thread_atexit.o'},compatThreadDestructor=audio['compatResolution']['threadDestructor'],
        linkerScript=binding(linker),linkerScriptBaseline=binding(linker_old),loaderTlsAlignment=32,compiledTlsBytes=tls[0][6],
        javaAudioCandidate=True,javaAudioExpectedChecks=30,consoleTested=False,javaGlfwWindowHandoffVerified=False,nativePlay=False,commands=commands,inputs=list(inputs.values()),scope='Transparent typed before/after tracing of19 real AL/ALC calls; crash root cause remains under investigation. Preserved verified Java GPU/GLFW session followed by actual Java OpenAL and real AudioOut backend. Three additional registry bindings and immutable audio libraries; console execution/audibility pending.')
    for row in inputs.values():assert binding(row['path'])==row
    target=ROOT/'artifacts/gpu-java-window-build-1.20.json';assert not (ROOT/'artifacts/gpu-window-delivery-1.20.json').exists();target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],report=str(target))))
if __name__=='__main__':main()
