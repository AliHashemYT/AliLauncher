"""Execute the actual service helper with a supplied typed PC loader only."""
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(path):
 p=Path(path).resolve()
 with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}
out=Path('D:/PS4-Java-Builds/gpu-video-service-reference-1.16')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';exe=out/'video-init-reference.exe'
env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
inputs={};commands=[]
for p in [__file__,HERE/'video_init.c',HERE/'video_init_reference.c']:r=binding(p);inputs[r['path']]=r
cmd=[str(llvm/'clang.exe'),'-std=gnu11','-O2','-H','-Wall','-Wextra','-Werror','-idirafter',str(ROOT/'.deps/openorbis-0.5.4/include'),str(HERE/'video_init.c'),str(HERE/'video_init_reference.c'),'-static','-o',str(exe)]
for name,args in [('compile',cmd),('execute',[str(exe)])]:
 r=binding(args[0]);inputs[r['path']]=r
 p=subprocess.run(args,env=env,capture_output=True,text=True,timeout=60);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
 commands.append({'command':args,'exitCode':p.returncode,'log':binding(log)})
 if p.returncode:raise ValueError('Service reference failed: '+str(log))
 if name=='compile':
  for line in p.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m:r=binding(m.group(1));inputs[r['path']]=r
 else:result=json.loads(p.stdout)
for row in inputs.values():assert binding(row['path'])==row
report={'schema':1,**result,'inputs':list(inputs.values()),'commands':commands,'executable':binding(exe),'moduleId':'0x80000022','realFirmwareCalled':False,'scope':'Actual service helper, correct public SDK prototype/module ID, one ordered before/load/after sequence and unchanged signed results for success and failures. PC supplied endpoints only.'}
target=ROOT/'artifacts/gpu-video-service-reference-1.16.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(target)}))
