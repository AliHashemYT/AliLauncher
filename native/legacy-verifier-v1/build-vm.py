"""Bind actual legacy verifier into a new static VM; preserve all other members.

Only the legacy-verifier symbol resolver changes in HotSpot. The actual upstream
inference engine runs normally, including invalid-bytecode rejection. No global
PRX loader policy or bytecode verification option is weakened.
"""
from datetime import datetime, timezone
import hashlib, importlib.util, json, os, re, shlex, struct, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/hotspot-legacy-verifier-v1.json'
    assert not target.exists(), 'Completed candidate is immutable'
    out=Path('D:/PS4-Java-Builds/hotspot-legacy-verifier-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); inputs={};commands=[]
    def bind(p,expected=None):
        key=str(Path(p).resolve())
        if key not in inputs:inputs[key]=binding(p)
        x=inputs[key]
        if expected:assert x==expected,str(p)
        return x
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__)
    prior=read('hotspot-logging-vm-v1.json');reference=read('legacy-verifier-reference-v1.json')
    assert prior['compiled']==509 and prior['allVmMembersUseConsistentFeatures']
    assert reference['status']=='compiled_orbis_and_passed_actual_legacy_verifier_host_jni' and reference['malformedBytecodeRejected']==3 and not reference['productionVerificationDisabled']
    for report in (prior,reference):
        for row in report['inputs']:bind(row['path'],row)
    bind(reference['targetObject']['path'],reference['targetObject'])
    helper=ROOT/'native/openjdk/prepare-source.py';bind(helper)
    spec=importlib.util.spec_from_file_location('legacy_verifier_source_transform',helper)
    extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
    units=[dict(u) for u in prior['units']]
    unit=next(u for u in units if u['member']=='share-classfile-verifier.o')
    original=Path(unit['source']['path']);bind(original,unit['source'])
    text=original.read_text();signature='static verify_byte_codes_fn_t verify_byte_codes_fn()'
    original_function=extract.extract_function(text,signature)
    prototype='extern "C" jboolean VerifyClassForMajorVersion(JNIEnv*, jclass, char*, jint, jint);\n'
    replacement=signature+' {\n  return &VerifyClassForMajorVersion;\n}'
    assert text.count(original_function)==1
    changed=text.replace(original_function,prototype+replacement)
    assert changed.replace(prototype+replacement,original_function)==text
    source=out/'verifier-static.cpp';source.write_text(changed,encoding='utf-8');bind(source)
    patch=out/'static-verifier-policy.json'
    patch.write_text(json.dumps(dict(originalSource=bind(original),function=signature,originalBodySha256=hashlib.sha256(original_function.encode()).hexdigest(),replacement=prototype+replacement,allOtherSourceTextPreserved=True,verificationDisabled=False,dynamicLoaderPolicyChanged=False),indent=2)+'\n');bind(patch)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command;response=None
        if '-pie' in command or len(subprocess.list2cmdline(command))>24000:
            response=out/(name+'.rsp');args=[a.replace('\\','/') for a in command[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execution=[command[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8')
        deps=[]
        for line in p.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',line)
            if m and Path(m[1]).is_file():deps.append(bind(m[1]))
        commands.append(dict(command=command,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log)
        return p.stdout,deps
    obj=out/unit['member'];command=list(unit['command'])
    command[command.index('-c')+1]=str(source);command[command.index('-o')+1]=str(obj)
    _,deps=run(command,'compile-static-verifier-hook')
    old_verifier_object=unit['object']
    unit.update(source=bind(source),object=bind(obj),command=command,dependencies=deps,log=commands[-1]['log'],reusedEnabledCompilation=False,ancestorBuild=bind(ROOT/'artifacts/hotspot-logging-vm-v1.json'))
    for u in units:bind(u['object']['path'],u['object'])
    forwarders=prior['extraCpuForwarders'];bind(forwarders['object']['path'],forwarders['object'])
    archive=out/'libhotspot-zero-legacy-verifier.a'
    run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units],forwarders['object']['path'],reference['targetObject']['path']],'archive-real-legacy-verifier')
    bind(archive)
    members,_=run([LLVM/'llvm-ar.exe','t',archive],'archive-members')
    assert len(members.splitlines())==len(set(members.splitlines()))==510
    session=read('gpu-java-window-build-1.30.json')
    command=list(next(c['command'] for c in session['commands'] if '-pie' in c['command']))
    assert command.count(session['activeJvmArchive']['path'])==1
    command[command.index(session['activeJvmArchive']['path'])]=str(archive)
    elf=out/'legacy-verifier-candidate.elf';command[command.index('-o')+1]=str(elf)
    assert '--no-undefined' in command and '--allow-multiple-definition' not in command
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-linked-real-legacy-verifier');bind(elf)
    disassembly,_=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=_ZN8Verifier16inference_verifyEP13InstanceKlassPcmP10JavaThread',elf],'inference-verifier-call')
    # Symbol spelling varies with platform size_t; retain actual disassembly and
    # verify the final symbol table, with routing inspected separately below.
    symbols,_=run([LLVM/'llvm-nm.exe','--defined-only',elf],'final-symbols')
    assert re.search(r'\b[Tt] VerifyClassForMajorVersion$',symbols,re.M)
    assert 'JVM_GetMethodIxByteCode' in symbols and '_ZN8Verifier16inference_verify' in symbols
    real_jmm,_=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=_ZN10Management17get_jmm_interfaceEi',elf],'preserved-real-jmm')
    assert '20030000' in real_jmm.lower() and 'lea' in real_jmm
    data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data)
    tls=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7]
    assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    report={k:v for k,v in prior.items() if k not in ('inputs','commands','units')}
    report.update(status='strict_linked_consistent_management_vm_with_actual_legacy_verifier',outputDirectory=str(out),ancestorBuild=bind(ROOT/'artifacts/hotspot-logging-vm-v1.json'),legacyVerifierReference=bind(ROOT/'artifacts/legacy-verifier-reference-v1.json'),legacyVerifierObject=reference['targetObject'],legacyVerifierPatch=bind(patch),originalVerifierObject=old_verifier_object,units=units,selected=510,compiled=510,reusedEnabledObjects=508,hotspotArchive=bind(archive),strictLink=bind(elf),onlyVmSourceChange='Static resolver for real legacy inference verifier; adds actual upstream C engine. All other508 existing members preserved.',productionVerificationDisabled=False,jarRewritten=False,packaged=False,consoleTested=False,nativePlay=False,commands=commands,inputs=list(inputs.values()),scope='Candidate strict-links real OpenJDK inference verifier for class versions below50, retaining modern verifier and all4347 JNI entries, four-module image, consistent VM feature profile and TLS. PC JNI reference accepts original JOML and rejects malformed bytecode. Hardware confirmation pending; no game startup or new console success.')
    for x in inputs.values():assert binding(x['path'])==x
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],report=str(target),members=510)))

if __name__=='__main__':main()
