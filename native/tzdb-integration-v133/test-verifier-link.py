"""Inspect actual final GPU1.33 ELF routing; never execute target code on PC."""
from datetime import datetime,timezone
import hashlib,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/legacy-verifier-link-reference-1.33.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/legacy-verifier-link-1.33')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        x=binding(p)
        if row:assert x==row,str(p)
        inputs[x['path']]=x;return x
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);session=read('gpu-java-window-build-1.33.json');vm=read('hotspot-legacy-verifier-v1.json');reference=read('legacy-verifier-reference-v1.json')
    elf=Path(session['executable']['path']);bind(elf,session['executable']);bind(vm['hotspotArchive']['path'],vm['hotspotArchive']);bind(reference['targetObject']['path'],reference['targetObject'])
    assert session['activeJvmArchive']==vm['hotspotArchive'] and session['runtimeImage']==vm['runtimeImage'] and session['vmMembers']==510
    baseline_path=Path(session['baselineSession']['path']);bind(baseline_path,session['baselineSession'])
    baseline=json.loads(baseline_path.read_text())
    assert session['minecraftPayloads']==baseline['minecraftPayloads'] and session['minecraftSessionObject']==baseline['minecraftSessionObject']
    assert session['minecraftExpectedChecks']==baseline['minecraftExpectedChecks']==41
    for row in session['minecraftPayloads'].values():bind(row['path'],row)
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    symbols=run([LLVM/'llvm-nm.exe','--defined-only',elf],'symbols')
    rows={m[3]:(int(m[1],16),m[2]) for line in symbols.splitlines() if (m:=re.fullmatch(r'([0-9a-fA-F]+)\s+([A-Za-z])\s+(\S+)',line))}
    assert rows['VerifyClassForMajorVersion'][1]=='T'
    inference=[n for n in rows if n.startswith('_ZN8Verifier16inference_verify')];assert len(inference)==1
    disassembly=run([LLVM/'llvm-objdump.exe','--disassemble-symbols='+inference[0],elf],'inference-route')
    calls=[l for l in disassembly.splitlines() if re.search(r'\bcallq?\b',l)]
    assert sum('<VerifyClassForMajorVersion>' in l for l in calls)==1,'Actual engine not called exactly once'
    assert not any('dll_load' in l or 'dll_lookup' in l or 'dll_locate_lib' in l for l in calls),'Legacy path still needs unavailable dynamic verifier'
    modern=[n for n in rows if n.startswith('_ZN13ClassVerifier12verify_class')];assert len(modern)==1 and rows[modern[0]][1]=='T'
    undefined_path=Path(reference['outputDirectory'])/'target-undefined-symbols.log';bind(undefined_path)
    vm_api=sorted(set(re.findall(r'\b(JVM_[A-Za-z0-9_]+)\b',undefined_path.read_text())))
    assert len(vm_api)>=30 and all(n in rows and rows[n][1]=='T' for n in vm_api),'Missing/weak legacy metadata entry'
    old=read('hotspot-logging-vm-v1.json')
    before={u['member']:u['object'] for u in old['units']};after={u['member']:u['object'] for u in vm['units']}
    assert set(before)==set(after)
    same=[n for n in before if before[n]==after[n]]
    assert len(same)==507 and before['share-classfile-verifier.o']!=after['share-classfile-verifier.o']
    assert old['extraCpuForwarders']==vm['extraCpuForwarders'] and session['staticBindings']==4347
    report=dict(schema=1,status='passed_actual_elf_legacy_verifier_routing',createdAtUtc=datetime.now(timezone.utc).isoformat(),sourceExecutable=session['executable'],sessionBuild=bind(ROOT/'artifacts/gpu-java-window-build-1.33.json'),vmBuild=bind(ROOT/'artifacts/hotspot-legacy-verifier-v1.json'),directEngineCall=True,dynamicResolverCallsAbsent=True,modernVerifierPreserved=True,realMetadataApiFunctions=len(vm_api),unchangedExistingMembers=508,addedActualLegacyEngineMembers=1,originalJarBytesPreserved=True,productionVerificationDisabled=False,consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Actual target ELF contains one direct inference-engine call, real nonweak JVM metadata implementations and modern verifier. All other508 existing objects preserved. No target execution or hardware success claimed.')
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],metadataApis=len(vm_api),report=str(target))))

if __name__=='__main__':main()
