"""Test the native probe's PC rejection policy and compiler stack limits."""
import hashlib,json,os,re,subprocess
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def bind(path):
    p=Path(path).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
old=json.loads((ROOT/'artifacts/gpu-prototype-build.json').read_text())
native=json.loads((ROOT/'artifacts/gpu-trace-link-1.05.json').read_text())
assert native['status']=='strict_linked_native_gpu_trace_probe'
original=next(x['command'] for x in old['commands'] if any('test-guard.c' in str(a) for a in x.get('command',[])))
out=Path('D:/PS4-Java-Builds/gpu-v105-tests')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
command=[str(HERE/'probe.c') if a==str(ROOT/'native/gpu/probe.c') else a for a in original]
exe=out/'guard.exe';command[-1]=str(exe)
env=dict(os.environ);env['PATH']=str(Path(command[0]).parent)+os.pathsep+env.get('PATH','')
compiled=subprocess.run(command,env=env,capture_output=True,text=True,timeout=30)
(out/'compile.log').write_text(compiled.stdout+compiled.stderr);assert compiled.returncode==0
ran=subprocess.run([str(exe)],env=env,capture_output=True,text=True,timeout=10)
(out/'reference.log').write_text(ran.stdout+ran.stderr)
assert ran.returncode==0 and ran.stdout.strip()=='GPU_GUARD_PASS checks=18 console=0 gpu=0'
frames={}
for usage in native['stackUsage']:
    assert bind(usage['file']['path'])==usage['file']
    for line in usage['text'].splitlines():
        name,size,kind=line.rsplit('\t',2);assert kind=='static' and int(size)<=8192
        frames[name.rsplit(':',1)[-1]]=int(size)
assert frames['ps4java_gpu_probe']==4024 and frames['main']<=8192
report={'schema':1,'status':'passed_host_rejection_and_static_stack_bounds','checks':18,'compiledFrames':frames,
    'originalProbeStackReservationBytes':137096,'newProbeStackReservationBytes':4024,
    'requestedWorkerStackBytes':native['requestedWorkerStackBytes'],'runtimeWorkerStackMeasured':False,
    'consoleTested':False,'hardwareDrawVerified':False,'gpuAccelerated':False,'nativePlay':False,
    'inputs':[bind(__file__),bind(HERE/'probe.c'),bind(ROOT/'native/gpu/test-guard.c'),bind(ROOT/'artifacts/gpu-trace-link-1.05.json')],
    'executable':bind(exe),'scope':'PC hardware-identity rejection and exact compiler stack usage; no native worker execution or GPU result.'}
p=ROOT/'artifacts/gpu-trace-reference-1.05.json';p.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(p.read_bytes())
print(json.dumps({'status':report['status'],'checks':18,'probeStackBytes':4024,'report':str(p)}))
