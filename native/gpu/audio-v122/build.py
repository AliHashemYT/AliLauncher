"""Preserve the successful1.21 GPU/audio session and add genuine Java STB."""
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,struct,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=d)

def main():
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        if value['path'] in inputs:assert inputs[value['path']]==value
        inputs[value['path']]=value;return value
    def read(n):
        p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    old=read('gpu-java-window-build-1.21.json')
    stb=read('gpu-stb-runtime-build-1.22.json');java=read('gpu-stb-java-build-1.22.json')
    ref=read('gpu-stb-runtime-reference-1.22.json')
    assert stb['status']=='compiled_and_strict_linked_gpu_openal_stb_runtime'
    assert stb['staticBindings']==4273 and stb['baselineBindingsPreserved']==4057 and len(stb['addedBindings'])==216
    assert stb['baselineSession']==binding(ROOT/'artifacts/gpu-java-window-build-1.21.json')
    assert stb['baselineConsoleSourceAssociationVerified'] and stb['baselineConsoleRunId']=='1864729'
    assert stb['baselineCoreJar']==old['coreJar'] and len(stb['changedCoreEntries'])==1 and stb['preservedCoreEntries']==318
    for data in (old,stb,java,ref):
        for row in data['inputs']:bind(row['path'],row)
    bind(stb['verifiedInputClosure']['path'],stb['verifiedInputClosure'])
    closure=json.loads(Path(stb['verifiedInputClosure']['path']).read_text())
    assert type(closure) is list and len(closure)==stb['verifiedInputCount']
    for row in closure:bind(row['path'],row)
    out=Path('D:/PS4-Java-Builds/gpu-java-stb-1.22')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    def run(cmd,name):
        cmd=list(map(str,cmd));bind(cmd[0]);execute=cmd;response=None
        if name.startswith('strict'):
            response=out/(name+'.rsp');args=[a.replace('\\','/') for a in cmd[1:]];response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execute=[cmd[0],'@'+str(response)]
        p=subprocess.run(execute,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=cmd,executionCommand=execute,responseFile=binding(response) if response else None,exitCode=p.returncode,log=bind(log)))
        if p.returncode:raise ValueError(name+' failed '+str(log))
        if name.startswith('compile'):
            for line in p.stderr.splitlines():
                m=re.fullmatch(r'\.+ (.+)',line)
                if m:bind(m.group(1))
        return p.stdout
    bind(__file__);build_id=str(uuid.uuid4());identity=out/'identity.h'
    identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    # The unchanged core and GL runners still receive exact expected SHA/size;
    # only their common Library.class allowlist payload changes for STB.
    original_header=next(Path(r['path']) for r in old['inputs'] if Path(r['path']).name=='lwjgl_java_inputs.h' and 'lwjgl-opengl-runner' in r['path'])
    header=original_header.read_text()
    assert header.count(old['coreJar']['sha256'])==2 and header.count(str(old['coreJar']['bytes'])+'ULL')==2
    core_header=out/'gpu_stb_core_inputs.h';core_header.write_text(header.replace(old['coreJar']['sha256'],stb['coreJar']['sha256']).replace(str(old['coreJar']['bytes'])+'ULL',str(stb['coreJar']['bytes'])+'ULL'));bind(core_header)
    oldout=Path(old['outputDirectory']);changed={};objects={}
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        oldsrc=oldout/name;bind(oldsrc);src=out/name
        source=oldsrc.read_text().replace('1.21','1.22').replace('v121','v122')
        if name=='main.c':
            anchor='extern void ps4java_gpu_java_json(FILE*);';assert source.count(anchor)==1
            source=source.replace(anchor,anchor+'\nextern void ps4java_gpu_java_stb_json(FILE*);')
            anchor='ps4java_gpu_java_audio_json(out);';assert source.count(anchor)==1
            source=source.replace(anchor,anchor+'ps4java_gpu_java_stb_json(out);')
        if name=='zero_bootstrap_gpu.cpp':
            source='extern "C" int ps4java_gpu_java_stb(struct JNIEnv_*);\n'+source
            assert source.count('#include "lwjgl_java_inputs.h"')==1
            source=source.replace('#include "lwjgl_java_inputs.h"','#include "gpu_stb_core_inputs.h"')
            anchor='    JavaVM* vm=nullptr;JNIEnv* env=nullptr;';assert source.count(anchor)==1
            checks=''
            for jar,row in [('lwjgl-orbis-stb-3.3.1.jar',stb['stbJar']),('ps4-java-gpu-stb.jar',java['jar'])]:
                checks+='    if(check_file("/app0/runtime/'+jar+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
            source=source.replace(anchor,checks+anchor)
            anchor=':/app0/runtime/ps4-java-audio-session.jar';assert source.count(anchor)==1
            source=source.replace(anchor,anchor+':/app0/runtime/lwjgl-orbis-stb-3.3.1.jar:/app0/runtime/ps4-java-gpu-stb.jar')
            anchor='    if(!r->code)r->code=ps4java_gpu_java_audio(env);';assert source.count(anchor)==1
            source=source.replace(anchor,'    if(!r->code)r->code=ps4java_gpu_java_stb(env);\n'+anchor)
        src.write_text(source);bind(src)
        cmd=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(oldsrc)))
        cmd=[str(out) if a==str(oldout) else a for a in cmd];cmd[cmd.index('-c')+1]=str(src);oldobj=cmd[cmd.index('-o')+1];obj=out/(src.stem+'.o');cmd[cmd.index('-o')+1]=str(obj)
        run(cmd,'compile-'+src.stem);objects[name]=bind(obj);changed[oldobj]=str(obj)
    oldsession=Path(old['sessionObjects'][1]['path']).with_suffix('.cpp');bind(oldsession)
    session=out/'java_session.cpp';source=oldsession.read_text();anchor='return ps4java_gpu_java_audio_verified()';assert source.count(anchor)==1
    session.write_text('extern "C" int ps4java_gpu_java_stb_verified(void);\n'+source.replace(anchor,'return ps4java_gpu_java_stb_verified() && ps4java_gpu_java_audio_verified()'));bind(session)
    cpp=list(next(c['command'] for c in commands if 'zero_bootstrap_gpu.cpp' in c['command'][c['command'].index('-c')+1]))
    for src in (session,Path(java['nativeSource']['path'])):
        bind(src);cmd=list(cpp);cmd[cmd.index('-c')+1]=str(src);obj=out/(src.stem+'.o');cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+src.stem);objects[src.name]=bind(obj)
    changed[old['sessionObjects'][1]['path']]=objects[session.name]['path']
    actual_old=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    changed[actual_old['hotspotArchive']['path']]=stb['hotspotArchive']['path'];changed[actual_old['tableObject']['path']]=stb['tableObject']['path']
    elf=out/'gpu-java-stb.elf';changed[old['executable']['path']]=str(elf)
    for original,replacement in changed.items():assert command.count(original)==1,original;command[command.index(original)]=replacement
    command.insert(command.index('--end-group'),stb['nativeStbArchive']['path']);command[1:1]=[objects[Path(java['nativeSource']['path']).name]['path']]
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-java-gpu-stb-link');bind(elf)
    defined=run([llvm/'llvm-nm.exe','--defined-only',elf],'defined-symbols');names={line.split()[-1] for line in defined.splitlines() if len(line.split())>=3}
    jni=set(re.findall(r'\{"([^"\n]+)"',Path(stb['tableSource']['path']).read_text()))
    assert len(jni)==4273 and jni<=names and set(old['nativeEntrypointRetention']['symbols'])<=names
    data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);tls=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7]
    assert len(tls)==1 and tls[0][7]==32 and tls[0][5]==tls[0][6] and tls[0][6]%32==0
    report={k:v for k,v in old.items() if k not in ('inputs','commands')}
    runtime_row=binding(ROOT/'artifacts/gpu-stb-runtime-build-1.22.json')
    report.update(appVersion='1.22',probe='native-java-gpu-window-v122',buildId=build_id,outputDirectory=str(out),executable=binding(elf),identityHeader=binding(identity),mainObject=objects['main.c'],bootstrapSource=binding(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[objects['zero_bootstrap_gpu.cpp'],objects['java_session.cpp'],*old['sessionObjects'][2:-1],objects[Path(java['nativeSource']['path']).name],objects['fault.c']],actualAudioRuntimeBuild=runtime_row,actualGlfwRuntimeBuild=runtime_row,preservedJvmArchive=stb['hotspotArchive'],staticBindings=4273,coreJar=stb['coreJar'],javaStbJar=stb['stbJar'],javaStbSessionJar=java['jar'],stbRuntimeBuild=runtime_row,stbJavaBuild=binding(ROOT/'artifacts/gpu-stb-java-build-1.22.json'),stbReference=binding(ROOT/'artifacts/gpu-stb-runtime-reference-1.22.json'),nativeStbArchive=stb['nativeStbArchive'],javaStbCandidate=True,javaStbExpectedResult=511,javaStbExpectedFrames=2,javaStbExpectedFlips=3,compiledTlsBytes=tls[0][6],baselineSession=binding(ROOT/'artifacts/gpu-java-window-build-1.21.json'),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Preserves successful1.21 GPU/OpenAL cleanup and all4057 mappings; adds216 genuineSTB JNI entries, an allowlist-only coreJAR update and bounded Java PNG/font GPU presentation. Consoleintegration pending; no gameplay or performance result.')
    for row in inputs.values():assert binding(row['path'])==row
    target=ROOT/'artifacts/gpu-java-window-build-1.22.json';assert not (ROOT/'artifacts/gpu-window-delivery-1.22.json').exists();target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],report=str(target))))
if __name__=='__main__':main()
