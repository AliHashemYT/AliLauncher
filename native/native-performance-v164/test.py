from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
target=ROOT/'artifacts/native-performance-reference-v164-v1.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/native-performance-reference-v164-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[];cases=[];checks=0
def run(c,n):
 c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,timeout=60);log=out/(n+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
run([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror','-DPS4JAVA_PERFORMANCE_TEST',HERE/'performance.c',HERE/'reference.c','-o',out/'reference.exe'],'compile')
for mode in list(range(21))+list(range(22,42)):
 rows=[json.loads(line) for line in run([out/'reference.exe',str(mode)],'case-'+str(mode)).splitlines()];assert len(rows)==4;checks+=1;a,b,c,d=[row['nativePerformance'] for row in rows]
 assert rows[0]['fixtureCalls']['rusage']==rows[1]['fixtureCalls']['rusage']==1 and rows[2]['fixtureCalls']['rusage']==rows[3]['fixtureCalls']['rusage']==2;checks+=1
 assert a['sampleCount']==b['sampleCount']==1 and c['sampleCount']==d['sampleCount']==2;checks+=1
 assert a['processorCap']==(1 if mode in (16,17,19,20) else 2 if mode==18 else 3) and not a['cpuAffinityChanged'];checks+=1
 if mode in (2,3,4,5,6,7,8,9,12,13,15,36):
  assert not c['processCpuAvailable'] and not c['processDeltaValid'] and 'processCpuPercentCoreEquivalent' not in c;checks+=1
 else:
  assert c['processCpuAvailable'];checks+=1
  if mode in (10,11):assert not c['processDeltaValid'];checks+=1
  else:
   assert c['processDeltaValid'] and abs(c['processCpuPercentCoreEquivalent']-(250 if mode==1 else 75))<0.000001;checks+=1
   if mode not in (16,19,20):assert abs(c['processCpuPercentOfObservedAffinity']-(c['processCpuPercentCoreEquivalent']/a['affinityCores']))<0.000001;checks+=1
  if mode==14:assert not c['ioDeltaValid'];checks+=1
  elif mode!=11:
   assert c['ioDeltaValid'] and (c['blockInputDelta'],c['blockOutputDelta'],c['voluntaryContextSwitchDelta'],c['involuntaryContextSwitchDelta'])==((0,0,0,0) if mode==37 else (3,5,7,11));checks+=1
 if mode==2:assert c['rusageCode']==-1 and c['rusageErrno']==5;checks+=1
 if mode in (3,13):assert not c['rusageTailUnchanged'];checks+=1
 if mode in (4,5):assert not c['rusageCanaries'];checks+=1
 threads=c['javaNamedThreadCounters'];assert len(threads['rows'])<=16 and all(t['name'].startswith('Java: ') for t in threads['rows']);checks+=1
 assert all('SceIdle' not in json.dumps(row) for row in rows);checks+=1
 if mode in (0,1,14,16,17,18,19,20,37,41):assert len(threads['rows'])==1 and threads['rows'][0]['deltaValid'] and threads['rows'][0]['cpuDeltaNs']==6000000000;checks+=1
 if mode==34:assert not threads['enabled'] and rows[-1]['fixtureCalls']['threadStats']==0;checks+=1
 if mode in (23,24):assert not threads['countValid'];checks+=1
 if mode in (25,26,27):assert not threads['canaries'] and not threads['rows'];checks+=1
 if mode in (28,29,30,33,39):assert not threads['rows'];checks+=1
 if mode==31:assert len(threads['rows'])==16 and threads['truncated'];checks+=1
 if mode==32:assert threads['nameQueries']==256 and threads['truncated'];checks+=1
 if mode==35:assert len(threads['rows'])==1 and not threads['rows'][0]['deltaValid'];checks+=1
 if mode==38:assert threads['countValid'] and threads['reportedRecords']==0 and not threads['rows'];checks+=1
 if mode==41:assert c['blockInputDelta']==d['blockInputDelta']==3;checks+=1
 cases.append(dict(mode=mode,first=a,last=c,cached=c==d,fixtureCalls=rows[-1]['fixtureCalls']))
result=dict(schema=1,status='actual_c_self_cpu_bsd_abi_guards_deltas_affinity_and_optional_thread_cases_passed',checks=checks,caseCount=len(cases),cases=cases,source=bind(HERE/'performance.c'),header=bind(HERE/'performance.h'),abi=bind(HERE/'abi.h'),fixture=bind(HERE/'reference.c'),test=bind(__file__),commands=commands,actualProductionCExecuted=True,kernelCallsInjected=True,clockInjected=True,realPs4Measurements=False,gpuBusyMeasured=False,cpuAffinityChanged=False)
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),cases=len(cases),checks=checks)),flush=True)
