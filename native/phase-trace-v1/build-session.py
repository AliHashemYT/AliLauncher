"""Compile154 with only a sampled VM-phase observer and new identity."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, re, shlex, subprocess, uuid

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=digest)

def edit(text,before,after):
    assert text.count(before)==1,(before,text.count(before))
    return text.replace(before,after)

def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.54.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-phase-session-1.54')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(path,expected=None):
        key=str(Path(path).resolve())
        if key not in verified:
            row=binding(path)
            if key in inputs:assert inputs[key]==row,key
            inputs[key]=row;verified.add(key)
        if expected:assert inputs[key]==expected,key
        return inputs[key]
    def read(name):
        path=ROOT/'artifacts'/name;bind(path);return json.loads(path.read_text())
    bind(__file__)
    old=read('gpu-java-window-build-1.53.json');reference=read('phase-trace-reference-v1.json')
    capturepath=Path('D:/PS4-Java-Builds/gpu-window-console-1.53-preflight/run-20261020T204334511839Z/capture-report.json');bind(capturepath);capture=json.loads(capturepath.read_text())
    assert capture['runs']['2093572']['code']==60 and capture['runs']['2093572']['workerJoined'] is False and capture['runs']['2093572']['javaTls'] is None
    assert reference['allNonPhaseCheckpointsPreservedInOrder'] and reference['edgeChecks']==1001229 and reference['concurrentCalls']==80000 and not reference['deadlineChanged']
    for value in (old,reference):
        for row in value['inputs']:
            key=str(Path(row['path']).resolve());assert key not in inputs or inputs[key]==row,key;inputs[key]=row
    for row in capture['files']:bind(row['path'],row)
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());replacements={};objects={};sources=[];headers=[]
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        before=oldout/name;bind(before);after=out/name;after.write_bytes(before.read_bytes());headers.append(dict(previous=bind(before),current=bind(after)))
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command;response=None
        if '-pie' in command:
            response=out/(name+'.rsp');args=[part.replace('\\','/') for part in command[1:]];response.write_text('\n'.join(subprocess.list2cmdline([part]) for part in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[command[0],'@'+str(response)]
        result=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr);commands.append(dict(command=command,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=result.returncode,log=bind(log)));assert result.returncode==0,str(log)
        for line in result.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
    def compile(previous,current,objectpath):
        command=list(next(item['command'] for item in old['commands'] if '-c' in item['command'] and item['command'][item['command'].index('-c')+1]==str(previous)))
        command=[str(out) if part==str(oldout) else part for part in command]
        command[command.index('-c')+1]=str(current);oldobject=command[command.index('-o')+1];command[command.index('-o')+1]=str(objectpath)
        run(command,'compile-'+objectpath.stem);bind(objectpath);return oldobject
    observer=out/'phase_trace.o';bind(reference['source']['path'],reference['source']);compile(oldout/'main.c',Path(reference['source']['path']),observer)
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        before=oldout/name;bind(before);text=before.read_text().replace('1.53','1.54').replace('v153','v154').replace(old['buildId'],build_id)
        if name=='main.c':
            text=edit(text,'extern int ps4java_gpu_submission_resolve(void);','extern int ps4java_phase_trace_keep(const char*);\nextern int ps4java_gpu_submission_resolve(void);')
            text=edit(text,'    if(trace_file){fputs("{\\"javaStage\\":",trace_file);','    if(trace_file && ps4java_phase_trace_keep(stage)){fputs("{\\"javaStage\\":",trace_file);')
        after=out/name;after.write_text(text);bind(after);objectpath=out/(after.stem+'.o');oldobject=compile(before,after,objectpath);replacements[oldobject]=str(objectpath);objects[name]=bind(objectpath);sources.append(dict(previous=bind(before),current=bind(after)))
    elf=out/'gpu-phase-session.elf';replacements[old['executable']['path']]=str(elf)
    link=list(next(item['command'] for item in old['commands'] if '-pie' in item['command']))
    for before,after in replacements.items():assert link.count(before)==1,before;link[link.index(before)]=after
    link.insert(link.index(old['activeJvmArchive']['path']),str(observer))
    for part in link:
        if Path(part).is_file():bind(part)
    run(link,'strict-phase-observer-link');bind(elf)
    bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild']);actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual['strictLink']=bind(elf)
    actualpath=out/'phase-observer-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'phase-observer-patches.json';patch.write_text(json.dumps(dict(sources=sources,headers=headers),indent=2)+'\n');bind(patch)
    result={key:value for key,value in old.items() if key not in ('inputs','commands')}
    result.update(appVersion='1.54',probe='native-java-gpu-window-v154',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(observer)],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),classLoadLogPath=old['classLoadLogPath'].replace('v153','v154').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v153','v154').replace(old['buildId'],build_id),phaseTraceReference=bind(ROOT/'artifacts/phase-trace-reference-v1.json'),phaseTraceSource=reference['source'],phaseTraceObject=bind(observer),phaseTracePreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.53.json'),phaseTracePreviousCapture=bind(capturepath),phaseTracePatch=bind(patch),phaseTracePolicy=dict(canonicalPrefix='Zero VM phase ',phaseSlots=4096,firstOccurrences=4,laterPowerOfTwoSamples=True,allOtherMessagesAlwaysDurable=True,counterSaturationVisible=True),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Same153 VM/eight-module image/61 runtime payloads/411 selected assertions and120s worker deadline. Only repeated canonical VM-phase diagnostic samples coalesced; first4 and later powers of2 remain durable, all other checkpoints/unknown messages always durable. No target speedup, TLS, external trust/auth/game, JIT or performance result.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),buildId=build_id)))

if __name__=='__main__':main()
