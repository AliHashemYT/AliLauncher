"""Read the final ELF's actual gate comparisons and bounded-mapping call size."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/heap128-linked-policy-reference-v1.json';assert not target.exists()
    source=ROOT/'artifacts/gpu-java-window-build-1.46.json';session=json.loads(source.read_text());assert binding(session['executable']['path'])==session['executable']
    vm=json.loads(Path(session['heapVmBuild']['path']).read_text());assert binding(session['heapVmBuild']['path'])==session['heapVmBuild']
    tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe'
    out=Path('D:/PS4-Java-Builds/heap128-linked-policy-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    command=[str(tool),'--disassemble-symbols=ps4jvm_audit_bounded_mapping,_ZN2os6init_2Ev',session['executable']['path']]
    p=subprocess.run(command,capture_output=True,text=True,timeout=60);assert p.returncode==0
    log=out/'actual-final-policy-disassembly.txt';log.write_text(p.stdout+p.stderr)
    assert p.stdout.count('<_ZN2os6init_2Ev>:')==p.stdout.count('<ps4jvm_audit_bounded_mapping>:')==1
    gate=p.stdout.split('<_ZN2os6init_2Ev>:',1)[1].split('\n\n',1)[0]
    mapping=p.stdout.split('<ps4jvm_audit_bounded_mapping>:',1)[1].split('\n\n',1)[0]
    assert 'cmpq\t$0x10000000,' in gate and gate.count('cmpq\t$0x8000000,')>=2
    assert 'movl\t$0x8000000, %edi' in gate and '<ps4jvm_audit_bounded_mapping>' in gate
    assert 'cmpq\t$-0x8000000,' in mapping
    result=dict(schema=1,status='passed_actual_final_elf_heap_policy_inspection',session=binding(source),sourceExecutable=session['executable'],heapVmBuild=session['heapVmBuild'],compiledRamComparisonMiB=256,compiledHeapComparisonMiB=128,compiledMappingCallMiB=128,compiledMappingLimitMiB=128,disassembly=binding(log),command=command,consoleTested=False,sourceObjectsExecuted=False,inputs=[binding(__file__),binding(tool),binding(source),session['executable'],session['heapVmBuild']],scope='Pinned LLVM disassembly of actual final ELF confirms RAM/heap guards, the128MiB audit call and mapping ceiling. Complements exact source-body host execution and full strict-link preservation; does not execute Orbis code.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target))))
if __name__=='__main__':main()
