"""GPU1.37 preserves every1.36 Java fixture and adds seven address natives."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.37.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-inet-session-1.37')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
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
    bind(__file__);old=read('gpu-java-window-build-1.36.json');runtime=read('hotspot-inet-address-v1.json')
    assert runtime['staticBindings']==4378 and runtime['preservedBindings']==4371 and not runtime['hotspotArchiveChanged'] and not runtime['javaImageChanged'] and not runtime['javaFixturesChanged']
    for report in (old,runtime):
        for row in report['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,key
            else:inputs[key]=row
    for key in ('hotspotArchive','runtimeImage'):assert runtime[key]==old['activeJvmArchive' if key=='hotspotArchive' else key]
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());patches=[];replacements={};objects={}
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,n):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(n+'.rsp');args=[s.replace('\\','/') for s in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for l in p.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',l)
            if m and Path(m[1]).is_file():bind(m[1])
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        original=oldout/name;bind(original);text=original.read_text().replace('1.36','1.37').replace('v136','v137').replace(old['buildId'],build_id)
        source=out/name;source.write_text(text);bind(source)
        c=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(original)))
        c=[str(out) if a==str(oldout) else a for a in c];c[c.index('-c')+1]=str(source);previous=c[c.index('-o')+1];obj=out/(source.stem+'.o');c[c.index('-o')+1]=str(obj)
        run(c,'compile-'+source.stem);objects[name]=bind(obj);replacements[previous]=str(obj);patches.append(dict(previous=bind(original),current=bind(source)))
    previous_actual=read_actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());bind(old['actualAudioRuntimeBuild']['path'],old['actualAudioRuntimeBuild'])
    replacements[previous_actual['tableObject']['path']]=runtime['tableObject']['path']
    elf=out/'gpu-inet-session.elf';replacements[old['executable']['path']]=str(elf)
    c=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    for before,after in replacements.items():assert c.count(before)==1,before;c[c.index(before)]=after
    c.insert(c.index(old['activeJvmArchive']['path']),runtime['nativeArchives'][0]['path']);assert '-lSceNet' not in c;c.insert(c.index('-lSceMouse')+1,'-lSceNet')
    for a in c:
        if Path(a).is_file():bind(a)
    bind(ROOT/'.deps/openorbis-0.5.4/lib/libSceNet.so');run(c,'strict-address-session-link');bind(elf)
    actual=dict(previous_actual);actual.update(status='compiled_current_vm_registry_with_address_extension',staticBindings=4378,baselineBindingsPreserved=4371,tableSource=runtime['tableSource'],tableObject=runtime['tableObject'],strictLink=bind(elf),inetRuntimeBuild=bind(ROOT/'artifacts/hotspot-inet-address-v1.json'),addedInetBindings=runtime['addedBindings'])
    actualpath=out/'inet-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'inet-source-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
    result={k:v for k,v in old.items() if k not in ('inputs','commands')}
    result.update(appVersion='1.37',probe='native-java-gpu-window-v137',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),
        sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],
        actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),staticBindings=4378,
        classLoadLogPath=old['classLoadLogPath'].replace('v136','v137').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v136','v137').replace(old['buildId'],build_id),
        inetRuntimeBuild=bind(ROOT/'artifacts/hotspot-inet-address-v1.json'),inetPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.36.json'),inetPatch=bind(patch),
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Preserved1.36 VM/image/Java fixtures and native GPU/input/audio/NIO/XML implementations. Adds7 pinned address natives, actual SceNet resolver firmware dependency, and new source/log/package identities. PC regression covers actual missing initializer and corrected unchanged XML fixture. Console address/XML result and DNS success remain unverified.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),version='1.37')))
if __name__=='__main__':main()
