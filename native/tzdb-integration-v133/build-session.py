"""GPU1.33: preserve all76 assertions and add the source-built timezone data preflight."""
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.33.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-tzdb-session-1.33')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,expected=None):
        key=str(Path(p).resolve())
        if key not in verified:
            value=binding(p)
            if key in inputs:assert inputs[key]==value,str(p)
            inputs[key]=value;verified.add(key)
        if expected:assert inputs[key]==expected,str(p)
        return inputs[key]
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.32.json');tz=read('java-tzdb-build-v1.json');reference=read('minecraft-support-tzdb-reference-v1.json')
    assert reference['status']=='passed_minecraft_support_tzdb_host_reference' and reference['combinedChecks']==76
    assert reference['missingTzdb']['result']==dict(libraries=255,libraryChecks=41,support=55,supportChecks=31)
    assert reference['repairedTzdb']['result']==dict(libraries=255,libraryChecks=41,support=63,supportChecks=35)
    assert reference['sourceTzdbBuild']==bind(ROOT/'artifacts/java-tzdb-build-v1.json')
    data=reference['runtimeTzdb'];bind(data['path'],data)
    for item in old['inputs']:
        key=str(Path(item['path']).resolve())
        if key in inputs:assert inputs[key]==item
        else:inputs[key]=item
    for value in (tz,reference):
        for item in value['inputs']:bind(item['path'],item)
    payloads={'runtime/lib/tzdb.dat':data}
    build_id=str(uuid.uuid4());identity=out/'identity.h'
    identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    oldout=Path(old['outputDirectory'])
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        (out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
    log_path='/data/ps4java/gpu-probe/v133-'+build_id+'-class-load.log';log_option='-Xlog:class+load=info:file='+log_path+'::filecount=0'
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command;response=None
        if '-pie' in command:
            response=out/(name+'.rsp');args=[s.replace('\\','/') for s in command[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execution=[command[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        path=out/(name+'.log');path.write_text(p.stdout+p.stderr)
        commands.append(dict(command=command,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(path)))
        assert p.returncode==0,str(path)
        for line in p.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
    replacements={};objects={};patches=[]
    preflight='    if(check_file("/app0/runtime/lib/tzdb.dat",'+str(data['bytes'])+',"'+data['sha256']+'",&window_bytes,window_sha))return r->code=EIO;'
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        original=oldout/name;previous=original.read_text();bind(original)
        text=previous.replace('1.32','1.33').replace('v132','v133')
        if name=='zero_bootstrap_gpu.cpp':
            old_log=old['classLoadLogOption'].replace('v132','v133');assert text.count(old_log)==1;text=text.replace(old_log,log_option)
            anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';assert text.count(anchor)==1
            text=text.replace(anchor,preflight+'\n'+anchor)
        normalized=text
        if name=='zero_bootstrap_gpu.cpp':normalized=normalized.replace(preflight+'\n','').replace(log_option,old['classLoadLogOption'].replace('v132','v133'))
        assert normalized.replace('1.33','1.32').replace('v133','v132')==previous
        source=out/name;source.write_text(text);bind(source)
        command=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(original)))
        command=[str(out) if s==str(oldout) else s for s in command];command[command.index('-c')+1]=str(source)
        old_object=command[command.index('-o')+1];obj=out/(source.stem+'.o');command[command.index('-o')+1]=str(obj)
        run(command,'compile-'+source.stem);objects[name]=bind(obj);replacements[old_object]=str(obj)
        patches.append(dict(previous=bind(original),current=bind(source),onlyVersionIdentityAndClassLogAndTimezonePreflightChanged=True))
    elf=out/'gpu-tzdb-session.elf';replacements[old['executable']['path']]=str(elf)
    command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    for a,b in replacements.items():assert command.count(a)==1;command[command.index(a)]=b
    for value in command:
        if Path(value).is_file():bind(value)
    run(command,'strict-tzdb-session-link');bind(elf)
    patch_path=out/'source-patches.json';patch_path.write_text(json.dumps(patches,indent=2)+'\n');bind(patch_path)
    report={k:v for k,v in old.items() if k not in ('inputs','commands')}
    report.update(appVersion='1.33',probe='native-java-gpu-window-v133',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(item['path'],item['path'])) for item in old['sessionObjects']],baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.32.json'),classLoadLogPath=log_path,classLoadLogOption=log_option,
        timezoneBuild=bind(ROOT/'artifacts/java-tzdb-build-v1.json'),timezoneReference=bind(ROOT/'artifacts/minecraft-support-tzdb-reference-v1.json'),timezoneData=data,timezonePayloads=payloads,timezonePreflight=True,sourcePatch=bind(patch_path),
        vmOrJavaProbeChanged=False,timezonePropertyOverrideAdded=False,inheritedSourceClosureReverifiedDuringLink=False,completeSourceClosureReverificationRequiredBeforeDelivery=True,
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Source timezone database staged and hash-preflighted; unchanged28 official libraries/76 assertions,510-member VM,4347 JNI/image and GPU/input/audio paths. Exact missing-file failure reproduced on host and repaired by only tzdb. No new console or actual game/network/performance result.')
    for key in verified:assert binding(key)==inputs[key]
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],version='1.33',report=str(target))))
if __name__=='__main__':main()
