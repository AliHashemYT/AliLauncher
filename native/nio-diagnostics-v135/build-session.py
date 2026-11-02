"""GPU1.35: preserve1.34 code, retain the first init failure, sample NIO on EPROTO.

This is an investigation build, not a claimed fix. A prior failed stage remains
the final error even when the independent NIO observation succeeds.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SELECTORS='class+load=info,class+init=info,exceptions=info'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.35.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-nio-session-1.35')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,expected=None):
        key=str(Path(p).resolve())
        if key not in verified:
            row=binding(p)
            if key in inputs:assert inputs[key]==row,key
            inputs[key]=row;verified.add(key)
        if expected:assert inputs[key]==expected,key
        return inputs[key]
    def read(name):p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.34.json');partial=read('gpu-window-console-1.34-partial.json')
    ref=read('nio-init-log-reference-v135.json');provider=read('nio-provider-reference-v1.json')
    assert not partial['rootLoggingFailureKnown'] and not partial['nioFilesystemInvoked']
    assert ref['selectors']==SELECTORS and provider['javaChecks']==15 and provider['productionJniExecuted']
    for row in old['inputs']:
        key=str(Path(row['path']).resolve())
        if key in inputs:assert inputs[key]==row
        else:inputs[key]=row
    for report in (ref,provider):
        for row in report['inputs']:bind(row['path'],row)
    build_id=str(uuid.uuid4());oldout=Path(old['outputDirectory'])
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(name+'.rsp');args=[x.replace('\\','/') for x in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([x]) for x in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        path=out/(name+'.log');path.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(path)));assert not p.returncode,str(path)
        for line in p.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
    log_path='/data/ps4java/gpu-probe/v135-'+build_id+'-class-load.log';log_option='-Xlog:'+SELECTORS+':file='+log_path+'::filecount=0'
    previous_patches=json.loads(Path(old['sourcePatch']['path']).read_text());patches=[];objects={};replacements={}
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        original=oldout/name;before=original.read_text();bind(original)
        text=before.replace('1.34','1.35').replace('v134','v135')
        if name=='zero_bootstrap_gpu.cpp':
            previous_log=old['classLoadLogOption'].replace('v134','v135');assert text.count(previous_log)==1;text=text.replace(previous_log,log_option)
            # Versioned output identity also needs a new build ID; no shared
            # test file or earlier run is overwritten.
            text=text.replace('v135-'+old['buildId']+'-%llu-nio.dat','v135-'+build_id+'-%llu-nio.dat')
            anchor='    if(!r->code) {\n        char nio_output[256];';assert text.count(anchor)==1
            text=text.replace(anchor,'    if(!r->code || r->code==EPROTO) {\n        const int earlier_code=r->code;\n        char nio_output[256];')
            anchor='else r->code=ps4java_gpu_java_nio_filesystem(env,"/app0/runtime",nio_output,stage);\n    }';assert text.count(anchor)==1
            text=text.replace(anchor,anchor[:-5]+'        if(earlier_code)r->code=earlier_code;\n    }')
            assert text.count('if(earlier_code)r->code=earlier_code;')==1
        source=out/name;source.write_text(text);bind(source)
        command=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(original)))
        command=[str(out) if x==str(oldout) else x for x in command];command[command.index('-c')+1]=str(source)
        prior=command[command.index('-o')+1];obj=out/(source.stem+'.o');command[command.index('-o')+1]=str(obj)
        run(command,'compile-'+source.stem);objects[name]=bind(obj);replacements[prior]=str(obj)
        previous=next(p['previous'] for p in previous_patches if Path(p['current']['path']).name==name);bind(previous['path'],previous)
        patches.append(dict(previous=previous,current=bind(source),scope='Preserved1.33 plus unchanged1.34 NIO hooks; version identity, first-init exception diagnostics and error-preserving EPROTO NIO observation only'))
    command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    elf=out/'gpu-nio-diagnostics.elf';replacements[old['executable']['path']]=str(elf)
    for previous,current in replacements.items():assert command.count(previous)==1,previous;command[command.index(previous)]=current
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-diagnostic-session-link');bind(elf)
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    actual.update(strictLink=bind(elf));actual_path=out/'nio-expanded-runtime.json';actual_path.write_text(json.dumps(actual,indent=2)+'\n');bind(actual_path)
    patch_path=out/'source-patches.json';patch_path.write_text(json.dumps(patches,indent=2)+'\n');bind(patch_path)
    report={k:v for k,v in old.items() if k not in ('inputs','commands')}
    report.update(appVersion='1.35',probe='native-java-gpu-window-v135',buildId=build_id,outputDirectory=str(out),
        identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],
        actualAudioRuntimeBuild=bind(actual_path),actualGlfwRuntimeBuild=bind(actual_path),sourcePatch=bind(patch_path),
        classLoadLogPath=log_path,classLoadLogOption=log_option,previousFailedSession=bind(ROOT/'artifacts/gpu-java-window-build-1.34.json'),
        firstInitFailureReference=bind(ROOT/'artifacts/nio-init-log-reference-v135.json'),bsdProviderReference=bind(ROOT/'artifacts/nio-provider-reference-v1.json'),
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Investigation of real1.34 logging regression. VM/JAR/native bodies unchanged; first-init/exception logging and bounded independent NIO call after EPROTO preserving the earlier failure. Not a fix or hardware success; native Play remains locked.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],report=str(target),version='1.35')))
if __name__=='__main__':main()
