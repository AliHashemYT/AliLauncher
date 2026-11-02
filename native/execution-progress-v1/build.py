"""Host concurrent/capacity tests and target overlay compilation, no deployment."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 out=Path('D:/PS4-Java-Builds/execution-progress-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';commands=[]
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
  log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);return r.stdout
 host=out/'progress-host.o';run([llvm/'clang.exe','-std=c11','-O2','-c',HERE/'progress.c','-o',host],'compile-host-core')
 exe=out/'reference.exe';run([llvm/'clang++.exe','-std=c++17','-O2',HERE/'test.cpp',host,'-o',exe],'compile-concurrent-reference')
 output=run([exe],'concurrent-reference');snapshots=[json.loads(l) for l in output.splitlines()];assert len(snapshots)==22
 final=snapshots[-2]['executionProgress'];assert len(final['rows'])==16 and final['registrationOverflow']==0
 for row in final['rows']:assert not row['sampleBusy'] and row['backwardBranchBatches']==10000 and row['lastBci']==9999 and row['lastMethod']=='sample' and '"' not in row['name'] and '\\' not in row['name']
 for snapshot in snapshots:
  for row in snapshot['executionProgress']['rows']:
   if not row['sampleBusy']:assert 0<=row['backwardBranchBatches']<=10000
 assert snapshots[-1]['executionProgress']['registrationOverflow']==20 and len(snapshots[-1]['executionProgress']['rows'])==256
 native=json.loads((ROOT/'artifacts/native-performance-build-v164-v1.json').read_text(encoding='utf-8'))
 cmd=list(native['commands'][0]['command']);cmd[1:1]=['-I',str(HERE)];cmd[cmd.index('-c')+1]=str(HERE/'progress.c');obj=out/'execution-progress.o';cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-target-core')
 base=json.loads((ROOT/'artifacts/hotspot-world-o3-safe-v3.json').read_text(encoding='utf-8'));objects=[bind(obj)];units=[]
 for member,source in [('zero-hotspot-primitives.o','primitives-progress.cpp'),('share-interpreter-zero-bytecodeInterpreter.o','bytecodeInterpreter-progress.cpp')]:
  old=next(u for u in base['units'] if u['member']==member);cmd=list(old['command']);cmd[1:1]=['-I',str(HERE)];cmd[cmd.index('-c')+1]=str(HERE/source);obj=out/member;cmd[cmd.index('-o')+1]=str(obj)
  run(cmd,'compile-'+member);objects.append(bind(obj));units.append(dict(member=member,source=bind(HERE/source),object=bind(obj),command=cmd))
 result=dict(schema=1,status='own_thread_execution_liveness_candidate_tested_and_cross_compiled',script=bind(__file__),sources=[bind(HERE/n) for n in ['progress.h','progress.c','prepare.py','test.cpp','primitives-progress.cpp','bytecodeInterpreter-progress.cpp']],commands=commands,objects=objects,units=units,concurrentThreads=16,batchesPerThread=10000,concurrentSnapshotCount=20,capacity=256,overflowRegistrations=20,negativeRegistrationTested=True,jsonSnapshotsValidated=22,renderThreadRequired=False,javaObserverRequired=False,chunkCompletionInferred=False,hotspotC1Implemented=False,linkedIntoGame=False,consoleTested=False,workingArchiveChanged=False,scope='Cumulative backward-branch batches from each registered own thread, last sampled method/bci, and bounded lock-free snapshots. A spinning loop also advances these counters. This is not completed chunks, deadlock proof or a CPU-time profiler. Target overhead and lifecycle coverage still require measurement.')
 target=ROOT/'artifacts/execution-progress-reference-v1.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),objects=len(objects))))
if __name__=='__main__':main()
