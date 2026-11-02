from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
target=ROOT/'artifacts/minecraft-execution-permission-reference-v2.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-execution-permission-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[];cases=[]
def run(c,n):
 c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,timeout=60);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
run([LLVM/'clang.exe','-std=c11','-O2',HERE/'permission_probe.c',HERE/'permission_reference_v2.c','-o',out/'reference.exe'],'compile')
for mode in range(4):
 row=json.loads(run([out/'reference.exe',str(mode)],'mode-'+str(mode)))['executionPermissionProbe'];assert row['generatedCodeExecuted'] is False and row['jitAvailable'] is False and row['cpuAffinityChanged'] is False
 if mode==0:assert row['transitionRxCode']==0 and row['queryContainsCode'] is True and row['observedProtection']==5
 if mode==1:assert row['mappedRwCode']==12 and row['transitionRxCode']==-1
 if mode==2:assert row['transitionRxCode']==13 and row['queryContainsCode'] is False
 if mode==3:assert row['queryCanaries'] is False and row['queryContainsCode'] is False and row['observedProtection']==0
 cases.append(row)
result=dict(schema=1,status='temporary_mapping_permission_error_cleanup_and_canary_cases_passed',source=bind(HERE/'permission_probe.c'),fixture=bind(HERE/'permission_reference_v2.c'),test=bind(__file__),cases=cases,caseCount=4,actualCExecuted=True,nativeCallsInjected=True,generatedCodeExecuted=False,jitAvailable=False,consoleTested=False,commands=commands)
target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
