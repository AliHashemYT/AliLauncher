"""GPU1.43 preserves the complete1.42 workload and repairs native filesystem JNI."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=digest)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.43.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-mutation-session-1.43')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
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
    bind(__file__);old=read('gpu-java-window-build-1.42.json');runtime=read('hotspot-nio-mutation-v2.json')
    assert runtime['staticBindings']==4423 and runtime['preservedBindings']==old['staticBindings']==4417 and len(runtime['addedBindings'])==6
    assert not runtime['hotspotArchiveChanged'] and not runtime['javaImageChanged'] and not runtime['firmwareModulesChanged'] and not runtime['libcChanged'] and not runtime['compatArchiveChanged']
    assert runtime['hotspotArchive']==old['activeJvmArchive'] and runtime['runtimeImage']==old['runtimeImage']
    for data in (old,runtime):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,key
            else:inputs[key]=row
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());patches=[];replacements={};objects={}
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
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        previous=oldout/name;bind(previous);text=previous.read_text().replace('1.42','1.43').replace('v142','v143').replace(old['buildId'],build_id)
        current=out/name;current.write_text(text);bind(current)
        c=list(next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(previous)))
        c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(current);oldobject=c[c.index('-o')+1];newobject=out/(current.stem+'.o');c[c.index('-o')+1]=str(newobject);run(c,'compile-'+current.stem);objects[name]=bind(newobject);replacements[oldobject]=str(newobject);patches.append(dict(previous=bind(previous),current=bind(current)))
    actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    replacements[actual['tableObject']['path']]=runtime['tableObject']['path'];elf=out/'gpu-mutation-session.elf';replacements[old['executable']['path']]=str(elf)
    c=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
    for before,after in replacements.items():assert c.count(before)==1,before;c[c.index(before)]=after
    archive=runtime['nativeArchives'][0];bind(archive['path'],archive);c.insert(c.index(old['activeJvmArchive']['path']),archive['path'])
    for arg in c:
        if Path(arg).is_file():bind(arg)
    run(c,'strict-mutation-session-link');bind(elf)
    actual.update(status='compiled_current_zipfs_vm_registry_with_mutation_extension',staticBindings=4423,baselineBindingsPreserved=4417,tableSource=runtime['tableSource'],tableObject=runtime['tableObject'],strictLink=bind(elf),mutationRuntimeBuild=bind(ROOT/'artifacts/hotspot-nio-mutation-v2.json'),addedMutationBindings=runtime['addedBindings'])
    actualpath=out/'mutation-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'mutation-source-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.43',probe='native-java-gpu-window-v143',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),staticBindings=4423,
        classLoadLogPath=old['classLoadLogPath'].replace('v142','v143').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v142','v143').replace(old['buildId'],build_id),
        mutationRuntimeBuild=bind(ROOT/'artifacts/hotspot-nio-mutation-v2.json'),mutationPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.42.json'),mutationPatch=bind(patch),
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Preserves1.42 Java image, VM archive, all fixtures and graphics/input/audio archives. Adds6 filesystem mutation/lstat JNI methods and checked firmware-only raw lstat resolution. No physical input exercise; target ZIP success/game/JIT/performance remain unverified.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],version='1.43',report=str(target))))
if __name__=='__main__':main()
