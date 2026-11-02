"""Complete linkage with the three unchanged BSD CPU-time forwarding methods.

The existing Orbis backend explicitly reports thread CPU timing unsupported and
returns -1. These upstream overloads preserve that policy; no timing is invented.
"""
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,shlex,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';SOURCE=ROOT/'.deps/openjdk17-bsd'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/hotspot-management-vm-v6.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-management-vm-v6')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    prior_path=ROOT/'artifacts/hotspot-management-vm-v5.json';prior=json.loads(prior_path.read_text());assert prior['compiled']==prior['selected']==508 and prior['status']=='management_vm_link_blockers'
    inputs={};commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in inputs:inputs[key]=binding(p)
        v=inputs[key]
        if row:assert v['sha256']==row['sha256'],str(p)
        return v
    bind(__file__);bind(prior_path)
    for row in prior['inputs']:bind(row['path'],row)
    units=prior['units']
    for u in units:bind(u['object']['path'],u['object']);assert '-DINCLUDE_MANAGEMENT=1' in u['command'] and '-DINCLUDE_SERVICES=1' in u['command']
    helper=ROOT/'native/openjdk/prepare-source.py';bind(helper);spec=importlib.util.spec_from_file_location('management_cpu_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
    original=SOURCE/'src/hotspot/os/bsd/os_bsd.cpp';bind(original)
    raw=original.read_bytes().replace(b'\r\n',b'\n');blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    expected=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'rev-parse','4393b4c31a406bdf46aea1c092c1828846a5b962:src/hotspot/os/bsd/os_bsd.cpp'],text=True).strip();assert blob==expected
    signatures=['jlong os::current_thread_cpu_time()','jlong os::thread_cpu_time(Thread* thread)','jlong os::current_thread_cpu_time(bool user_sys_cpu_time)']
    bodies=[extract.extract_function(original.read_text(),signature) for signature in signatures]
    source=out/'management_cpu_forwarders.cpp';source.write_text('// Exact pinned BSD forwarding methods; Orbis CPU-time support remains false.\n#include "runtime/os.hpp"\n#include "runtime/thread.inline.hpp"\n'+'\n\n'.join(bodies)+'\n');bind(source)
    primitive=next(u for u in units if u['member']=='zero-hotspot-primitives.o');text=Path(primitive['source']['path']).read_text()
    assert 'bool os::is_thread_cpu_time_supported() { return false; }' in text and 'jlong os::thread_cpu_time(Thread*, bool) { return -1; }' in text
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(cmd,name):
        cmd=list(map(str,cmd));bind(cmd[0]);execution=cmd
        if '-pie' in cmd or len(subprocess.list2cmdline(cmd))>24000:
            rsp=out/(name+'.rsp');args=[a.replace('\\','/') for a in cmd[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(rsp.read_text())==args;bind(rsp);execution=[cmd[0],'@'+str(rsp)]
        r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,executionCommand=execution,exitCode=r.returncode,log=bind(log)))
        for line in r.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match:bind(match[1])
        return r
    obj=out/'management_cpu_forwarders.o';cmd=list(primitive['command']);cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(obj);r=run(cmd,'compile-upstream-cpu-forwarders');assert r.returncode==0
    archive=out/'libhotspot-zero-management-services.a';r=run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units],obj],'archive-full-management-vm');assert r.returncode==0
    session_path=ROOT/'artifacts/gpu-java-window-build-1.26.json';bind(session_path);session=json.loads(session_path.read_text())
    elf=out/'management-enabled-runtime.elf';cmd=list(next(c['command'] for c in session['commands'] if '-pie' in c['command']));assert cmd.count(session['preservedJvmArchive']['path'])==1;cmd[cmd.index(session['preservedJvmArchive']['path'])]=str(archive);cmd[cmd.index('-o')+1]=str(elf)
    assert '--no-undefined' in cmd and '--allow-multiple-definition' not in cmd
    for arg in cmd:
        if Path(arg).is_file():bind(arg)
    result=run(cmd,'strict-enabled-management-link');linked=None;real_jmm=False;tls=None
    if result.returncode==0:
        linked=bind(elf);r=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=_ZN10Management17get_jmm_interfaceEi',elf],'final-real-jmm-interface')
        real_jmm=r.returncode==0 and '20030000' in r.stdout.lower() and 'lea' in r.stdout
        data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);p=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7];assert len(p)==1;tls=dict(fileBytes=p[0][5],memoryBytes=p[0][6],alignment=p[0][7])
    report=dict(schema=1,status='strict_linked_consistent_management_vm_candidate' if linked and real_jmm else 'management_vm_link_blockers',outputDirectory=str(out),ancestorBuild=bind(prior_path),featureProfile=prior['featureProfile'],units=units,
        extraCpuForwarders=dict(source=bind(source),object=bind(obj),pinnedOriginalSource=bind(original),sourceGitBlob=blob,signatures=signatures,upstreamBodiesUnchanged=True),
        selected=509,compiled=509,reusedEnabledObjects=508,allVmMembersUseConsistentFeatures=True,oldFeatureDisabledVmObjectsRetained=False,
        hotspotArchive=bind(archive),strictLink=linked,realJmmCodeInFinalElf=real_jmm,tls=tls,runtimeImage=prior['runtimeImage'],imageGateBytes=prior['imageGateBytes'],
        attachMechanismAvailable=False,requiredVmOption=prior['requiredVmOption'],threadCpuTimeSupported=False,unsupportedCpuTimeReturn=-1,
        commands=commands,inputs=list(inputs.values()),packaged=False,consoleTested=False,nativePlay=False,
        scope='Full management/services-enabled VM profile. All508 prior enabled objects retained by hash and three exact upstream CPU-time forwarding overloads compiled. The Orbis backend still advertises CPU timing unsupported; optional attach must be disabled. No native startup/GC/counter or gameplay evidence.')
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],linked=bool(linked),realJmm=real_jmm,tls=tls,report=str(target))))

if __name__=='__main__':main()
