"""Use the tested128MiB Zero variant with a matching explicit256MiB RAM policy."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.46.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-heap128-session-1.46')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in verified:
            r=binding(p)
            if key in inputs:assert inputs[key]==r,key
            inputs[key]=r;verified.add(key)
        if row:assert inputs[key]==row,key
        return inputs[key]
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.45.json');vm=read('hotspot-heap128-v1.json');reference=read('heap128-policy-reference-v1.json')
    assert vm['previousFeatureBuild']==binding(ROOT/'artifacts/hotspot-zipfs-vm-v1.json') and vm['preservedTargetMembers']==508 and vm['changedTargetMembers']==2
    assert vm['maxHeapMiB']==vm['mappingAuditMaximumMiB']==128 and vm['maxRamPolicyMiB']==256 and not vm['javaImageChanged'] and vm['runtimeImage']==old['runtimeImage']
    assert reference['sourceBodiesExecuted'] and reference['windowsPageProtectionExecuted'] and reference['oldRejects145FlagCombination'] and reference['newRequiresExplicit128Heap256Ram']
    for data in (old,vm,reference):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,key
            else:inputs[key]=row
    bind(vm['hotspotArchive']['path'],vm['hotspotArchive']);oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());patches=[];replacements={};objects={}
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
            m=re.fullmatch(r'\.+ (.+)',line)
            if m and Path(m[1]).is_file():bind(m[1])
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        before=oldout/name;bind(before);text=before.read_text().replace('1.45','1.46').replace('v145','v146').replace(old['buildId'],build_id)
        if name=='zero_bootstrap_gpu.cpp':
            anchor='"-XX:MaxRAM=128m"';assert text.count(anchor)==1;assert text.count('"-Xmx128m"')==1;text=text.replace(anchor,'"-XX:MaxRAM=256m"')
        current=out/name;current.write_text(text);bind(current)
        c=list(next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(before)))
        c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(current);oldobject=c[c.index('-o')+1];obj=out/(current.stem+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+current.stem);objects[name]=bind(obj);replacements[oldobject]=str(obj);patches.append(dict(previous=bind(before),current=bind(current)))
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    elf=out/'gpu-heap128-session.elf';replacements[old['executable']['path']]=str(elf);replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path']
    c=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
    for before,after in replacements.items():assert c.count(before)==1,before;c[c.index(before)]=after
    for arg in c:
        if Path(arg).is_file():bind(arg)
    run(c,'strict-heap128-session-link');bind(elf)
    actual.update(hotspotArchive=vm['hotspotArchive'],strictLink=bind(elf),heapPolicyBuild=bind(ROOT/'artifacts/hotspot-heap128-v1.json'))
    actualpath=out/'heap128-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'heap128-session-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.46',probe='native-java-gpu-window-v146',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),
        activeJvmArchive=vm['hotspotArchive'],preservedJvmArchive=vm['hotspotArchive'],managementFeatureBuild=bind(ROOT/'artifacts/hotspot-heap128-v1.json'),classLoadLogPath=old['classLoadLogPath'].replace('v145','v146').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v145','v146').replace(old['buildId'],build_id),
        heapVmBuild=bind(ROOT/'artifacts/hotspot-heap128-v1.json'),heapPolicyReference=bind(ROOT/'artifacts/heap128-policy-reference-v1.json'),heapPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.45.json'),heapPatch=bind(patch),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Preserves all1.45 Java fixtures/client/image/4424registry and GPU/input/audio. Uses a separate explicitly128MiB heap/256MiB RAM-policy Zero VM with two changed members and508 byte-preserved members. Only bootstrap workload edit is MaxRAM128->256. No console128MiB mapping/VM/game claim.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),version='1.46')))
if __name__=='__main__':main()
