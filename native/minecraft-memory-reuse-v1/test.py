"""Real host pages and injected normalized kernel failures; no PS4 claim."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/minecraft-live-direct-heap-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-live-direct-heap-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';exe=out/'reference.exe'
    c=[llvm/'clang++.exe','-std=c++17','-O2','-static','-I',HERE,HERE/'direct_heap.cpp',HERE/'reference.cpp','-o',exe]
    p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=120);(out/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,str(out/'compile.log')
    cases=[]
    for name in ('happy','allocate-failure','map-failure','protect-failure','bad-offset','overflow-offset','misaligned-map','overlap','map-and-free-failure','protect-and-unmap-failure','unmap-failure','free-failure','reset-failure'):
        p=subprocess.run([str(exe),name],capture_output=True,text=True,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);assert p.returncode==0,str(log)
        checks=int(re.search(r'checks=([0-9]+)',p.stdout)[1]);cases.append(dict(name=name,checks=checks,log=binding(log)))
    result=dict(schema=1,status='real_host_pages_and_direct_heap_ownership_failure_cases_passed',outputDirectory=str(out),
        source=binding(HERE/'direct_heap.cpp'),header=binding(HERE/'direct_heap.h'),reference=binding(HERE/'reference.cpp'),builder=binding(__file__),
        executable=binding(exe),compileCommand=list(map(str,c)),compileLog=binding(out/'compile.log'),cases=cases,checks=sum(c['checks'] for c in cases),
        realHostMaximumBytes=1024*1024*1024+16384,concurrentCycles=800,partialReleaseTested=True,resetZeroTested=True,failedCleanupQuarantined=True,
        unknownMappingNotReplaced=True,physicalCallbacksInjected=True,consoleTested=False,hardwareAllocationVerified=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),checks=result['checks'],cases=len(cases))),flush=True)
if __name__=='__main__':main()
