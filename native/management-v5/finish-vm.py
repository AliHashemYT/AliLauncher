"""Finish the consistent VM candidate with an explicitly unavailable attach peer API.

All507 successfully rebuilt enabled-profile objects are reused by exact hash.
The optional BSD attach transport fails peer authentication with ENOTSUP because
OpenOrbis supplies no declared getpeereid ABI. No credentials are invented.
Console bootstrap must also require -XX:+DisableAttachMechanism.
"""
from datetime import datetime,timezone
import hashlib,json,os,shlex,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as file:sha=hashlib.file_digest(file,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/hotspot-management-vm-v5.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-management-vm-v5')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    path=ROOT/'artifacts/hotspot-management-vm-v4.json';prior=json.loads(path.read_text());assert prior['compiled']==507 and prior['selected']==508
    inputs={};commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in inputs:inputs[key]=binding(p)
        value=inputs[key]
        if row:assert value['sha256']==row['sha256'],str(p)
        return value
    bind(__file__);bind(path)
    for row in prior['inputs']:bind(row['path'],row)
    failed=[u for u in prior['units'] if u['exitCode']];assert len(failed)==1 and failed[0]['member']=='management-extra-attachListener_bsd.o' and all('getpeereid' in text for text in failed[0]['errors'])
    units=[]
    for unit in prior['units']:
        if unit['exitCode']:continue
        bind(unit['object']['path'],unit['object']);bind(unit['source']['path'],unit['source'])
        assert '-DINCLUDE_MANAGEMENT=1' in unit['command'] and '-DINCLUDE_SERVICES=1' in unit['command']
        units.append(dict(unit,reusedEnabledCompilation=True,ancestorBuild=binding(path)))
    source=out/'attachListener_bsd-peer-unavailable.cpp';original=Path(failed[0]['source']['path']);bind(original,failed[0]['source'])
    prelude='''// Orbis optional attach transport: peer identity has no declared SDK ABI.
#include <sys/types.h>
#include <errno.h>
static int ps4java_attach_peer_identity_unavailable(int,uid_t*,gid_t*) {
    errno=ENOTSUP;
    return -1;
}
#define getpeereid ps4java_attach_peer_identity_unavailable
'''
    assert original.read_text().count('::getpeereid')==1
    source.write_text(prelude+original.read_text());bind(source)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command
        if '-pie' in command or len(subprocess.list2cmdline(command))>24000:
            rsp=out/(name+'.rsp');args=[s.replace('\\','/') for s in command[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in args)+'\n');assert shlex.split(rsp.read_text())==args;bind(rsp);execution=[command[0],'@'+str(rsp)]
        r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(r.stdout+r.stderr)
        commands.append(dict(command=command,executionCommand=execution,exitCode=r.returncode,log=bind(log)))
        for line in r.stderr.splitlines():
            import re
            match=re.fullmatch(r'\.+ (.+)',line)
            if match:bind(match[1])
        return r
    obj=out/'management-extra-attachListener_bsd.o';command=list(failed[0]['command']);command[command.index('-c')+1]=str(source);command[command.index('-o')+1]=str(obj)
    r=run(command,'compile-attach-peer-unavailable');assert r.returncode==0,str(commands[-1]['log'])
    units.append(dict(failed[0],source=bind(source),originalSource=failed[0]['source'],object=bind(obj),command=command,exitCode=0,errors=[],peerIdentityUnavailable=True))
    assert len(units)==508 and len({u['member'] for u in units})==508
    archive=out/'libhotspot-zero-management-services.a';r=run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units]],'archive-consistent-management-vm');assert r.returncode==0
    session_path=ROOT/'artifacts/gpu-java-window-build-1.26.json';bind(session_path);session=json.loads(session_path.read_text())
    elf=out/'management-enabled-runtime.elf';command=list(next(c['command'] for c in session['commands'] if '-pie' in c['command']))
    assert command.count(session['preservedJvmArchive']['path'])==1;command[command.index(session['preservedJvmArchive']['path'])]=str(archive);command[command.index('-o')+1]=str(elf)
    assert '--no-undefined' in command and '--allow-multiple-definition' not in command
    for arg in command:
        if Path(arg).is_file():bind(arg)
    result=run(command,'strict-consistent-management-vm-link');linked=None;real_jmm=False;tls=None
    if result.returncode==0:
        linked=bind(elf)
        r=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=_ZN10Management17get_jmm_interfaceEi',elf],'actual-enabled-jmm-disassembly')
        real_jmm=r.returncode==0 and '20030000' in r.stdout.lower() and 'lea' in r.stdout
        data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);blocks=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7]
        assert len(blocks)==1;tls=dict(fileBytes=blocks[0][5],memoryBytes=blocks[0][6],alignment=blocks[0][7])
    report=dict(schema=1,status='strict_linked_consistent_management_vm_candidate' if linked and real_jmm else 'management_vm_link_blockers',outputDirectory=str(out),
        ancestorBuild=binding(path),featureProfile=prior['featureProfile'],units=units,compiled=508,selected=508,reusedEnabledObjects=507,
        allVmMembersUseConsistentFeatures=True,oldFeatureDisabledVmObjectsRetained=False,hotspotArchive=bind(archive),strictLink=linked,realJmmCodeInFinalElf=real_jmm,tls=tls,
        runtimeImage=prior['runtimeImage'],imageGateBytes=prior['imageGateBytes'],attachMechanismAvailable=False,requiredVmOption='-XX:+DisableAttachMechanism',attachPeerPolicy='Unavailable: always fail with ENOTSUP; leave output credentials untouched',
        commands=commands,inputs=list(inputs.values()),packaged=False,consoleTested=False,nativePlay=False,
        scope='Consistent management/services profile across all508 VM objects, retaining507 exact enabled-profile compilations and replacing only unsupported optional attach peer lookup with a fail-closed private fallback. A console bootstrap must explicitly disable attach. No hardware startup, counters, GC, or gameplay evidence.')
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],linked=bool(linked),realJmm=real_jmm,report=str(target))))

if __name__=='__main__':main()
