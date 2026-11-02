"""Check new GLFW/input ownership on both existing EGL cleanup failure paths."""
import json,subprocess,os
from pathlib import Path
from build import binding
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
p=ROOT/'artifacts/gpu-input-reference-1.24.json';r=json.loads(p.read_text());out=Path(r['outputDirectory']);llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
cmd=next(c['command'] for c in r['commands'] if c['log']['path'].endswith('compile-host-21.log')) if False else next(c['command'] for c in r['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(HERE/'reference.c'))
obj=out/'quarantine-main.o';cmd=list(cmd);cmd[cmd.index('-c')+1]=str(HERE/'quarantine_reference.c');cmd[cmd.index('-o')+1]=str(obj)
commands=[]
def run(cmd,name):
 q=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/(name+'.log');log.write_text(q.stdout+q.stderr);commands.append(dict(command=cmd,exitCode=q.returncode,log=binding(log)));assert not q.returncode,str(log);return q.stdout
run(cmd,'compile-quarantine-main');link=list(next(c['command'] for c in r['commands'] if c['log']['path'].endswith('link-reference.log')));oldobj=next(c['command'][c['command'].index('-o')+1] for c in r['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(HERE/'reference.c'));link[link.index(oldobj)]=str(obj);exe=out/'gpu-input-quarantine.exe';link[link.index('-o')+1]=str(exe);run(link,'link-quarantine')
results=[]
for mode in ('--cleanup-failure','--normal-destroy-failure'):
 values=[json.loads(line) for line in run([str(exe),mode],'execute-quarantine-'+mode[2:]).splitlines() if line.startswith('{')];assert values[-1]['status']=='passed_gpu_cleanup_quarantine_retains_input';results.append(values)
inputs=[binding(x) for x in [__file__,HERE/'quarantine_reference.c',p,obj,exe]]
for c in commands:
 for arg in c['command']:
  if Path(arg).is_file() and arg not in [str(exe)]:inputs.append(binding(arg))
report=dict(schema=1,status='passed_actual_gpu_input_egl_quarantine_reference',cases=2,results=results,inputs=inputs,commands=commands,consoleTested=False,nativePlay=False,scope='Actual new GPU/input adapter with supplied EGL cleanup failures; input handles stay owned while graphics cleanup is quarantined. No hardware execution.')
dest=ROOT/'artifacts/gpu-input-quarantine-reference-1.24.json';assert not dest.exists();dest.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],cases=2)))
