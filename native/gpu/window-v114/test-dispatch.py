"""Actual native call observers with typed supplied PC endpoints only."""
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(path):
    p=Path(path).resolve()
    with p.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}
llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
mesa=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d')
out=Path('D:/PS4-Java-Builds/gpu-window-dispatch-reference-1.14')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
exe=out/'dispatch-reference.exe';inputs={};commands=[]
env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
for name in ('dispatch_trace.c','dispatch_reference.c','test-dispatch.py'):
 row=binding(HERE/name);inputs[row['path']]=row
argv=[str(llvm/'clang.exe'),'-std=gnu11','-O1','-H','-Wall','-Wextra','-Werror','-I',str(mesa/'include'),str(HERE/'dispatch_trace.c'),str(HERE/'dispatch_reference.c'),'-static','-o',str(exe)]
for name,args in [('compile',argv),('execute',[str(exe)])]:
 row=binding(args[0]);inputs[row['path']]=row
 p=subprocess.run(args,env=env,capture_output=True,text=True,timeout=60);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
 commands.append({'command':args,'exitCode':p.returncode,'log':binding(log)})
 if p.returncode:raise ValueError('Failed '+str(log))
 if name=='compile':
  for line in p.stderr.splitlines():
   match=re.fullmatch(r'\.+ (.+)',line)
   if match:row=binding(match.group(1));inputs[row['path']]=row
 else:result=json.loads(p.stdout)
for row in inputs.values():assert binding(row['path'])==row
report={'schema':1,**result,'inputs':list(inputs.values()),'commands':commands,'executable':binding(exe),'hardwarePositiveAccepted':False,'scope':'Actual observer C source forwarding arguments, output pointers and successful/failing supplied return values unchanged. No console rendering or presentation proof.'}
target=ROOT/'artifacts/gpu-window-dispatch-reference-1.14.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(target)}))
