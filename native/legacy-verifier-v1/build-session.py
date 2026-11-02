"""GPU1.31: unchanged 41 library assertions with the real legacy verifier."""
from datetime import datetime, timezone
import hashlib, json, os, re, shlex, struct, subprocess, uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.31.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-management-session-1.31')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,expected=None):
        key=str(Path(p).resolve())
        if key not in inputs:inputs[key]=binding(p)
        x=inputs[key]
        if expected:assert x==expected,str(p)
        return x
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('gpu-java-window-build-1.30.json');vm=read('hotspot-legacy-verifier-v1.json')
    assert vm['status']=='strict_linked_consistent_management_vm_with_actual_legacy_verifier' and vm['compiled']==510 and not vm['productionVerificationDisabled'] and not vm['jarRewritten']
    assert vm['runtimeImage']==old['runtimeImage'] and vm['staticBindings']==4347 and vm['reusedEnabledObjects']==508
    for report in (old,vm):
        for row in report['inputs']:bind(row['path'],row)
    old_actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual=dict(old_actual)
    actual.update(status='compiled_consistent_management_gpu_registry_extension',hotspotArchive=vm['hotspotArchive'],managementFeatureBuild=bind(ROOT/'artifacts/hotspot-legacy-verifier-v1.json'),legacyVerifierReference=vm['legacyVerifierReference'],legacyVerifierObject=vm['legacyVerifierObject'],reusedEnabledVmMembers=508,vmMembersRecompiled=1,addedLegacyVerifierMembers=1,scope='Existing consistent VM profile preserved; one HotSpot verifier resolver recompiled and actual upstream legacy C verifier added. All4347 JNI bindings and image unchanged.',inputs=list(inputs.values()))
    actual_path=out/'management-enabled-runtime.json';actual_path.write_text(json.dumps(actual,indent=2)+'\n');actual_row=bind(actual_path)
    build_id=str(uuid.uuid4());identity=out/'identity.h'
    identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    oldout=Path(old['outputDirectory'])
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        (out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
    class_path='/data/ps4java/gpu-probe/v131-'+build_id+'-class-load.log'
    class_option='-Xlog:class+load=info:file='+class_path+'::filecount=0'
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(name+'.rsp');args=[x.replace('\\','/') for x in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([x]) for x in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        for line in p.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
        return p.stdout
    replacements={};objects={}
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        original=oldout/name;bind(original);text=original.read_text().replace('1.30','1.31').replace('v130','v131')
        if name=='zero_bootstrap_gpu.cpp':
            prior_option=old['classLoadLogOption'].replace('v130','v131');assert text.count(prior_option)==1
            text=text.replace(prior_option,class_option)
            assert '-Xverify:none' not in text and '-noverify' not in text
        source=out/name;source.write_text(text);bind(source)
        command=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(original)))
        command=[str(out) if x==str(oldout) else x for x in command];command[command.index('-c')+1]=str(source)
        previous=command[command.index('-o')+1];obj=out/(source.stem+'.o');command[command.index('-o')+1]=str(obj)
        run(command,'compile-'+source.stem);objects[name]=bind(obj);replacements[previous]=str(obj)
    elf=out/'gpu-management-session.elf'
    replacements[old['executable']['path']]=str(elf);replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path']
    command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
    for a,b in replacements.items():assert command.count(a)==1,a;command[command.index(a)]=b
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-legacy-verifier-session');bind(elf)
    data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);tls=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7]
    assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    report={k:v for k,v in old.items() if k not in ('commands','inputs')}
    report.update(appVersion='1.31',probe='native-java-gpu-window-v131',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(x['path'],x['path'])) for x in old['sessionObjects']],actualAudioRuntimeBuild=actual_row,actualGlfwRuntimeBuild=actual_row,preservedJvmArchive=vm['hotspotArchive'],activeJvmArchive=vm['hotspotArchive'],managementFeatureBuild=bind(ROOT/'artifacts/hotspot-legacy-verifier-v1.json'),vmMembers=510,legacyVerifierReference=vm['legacyVerifierReference'],legacyVerifierObject=vm['legacyVerifierObject'],baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.30.json'),classLoadLogPath=class_path,classLoadLogOption=class_option,commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='GPU1.31 adds actual static upstream legacy verification to the same 15 original library JARs/41 assertions, image and4347 JNI bindings. All previous management/graphics/input/audio/destruction paths retained. No verification bypass, JAR rewriting or new console result.')
    for x in inputs.values():assert binding(x['path'])==x
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],report=str(target),version='1.31')))

if __name__=='__main__':main()
