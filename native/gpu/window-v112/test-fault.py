"""Actual context decoder and injected native-action/write tests on PC only."""
import hashlib,json,os,subprocess
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(p):
    p=Path(p).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
out=Path('D:/PS4-Java-Builds/gpu-window-fault-reference-1.12')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
commands=[]
def run(args,name):
    p=subprocess.run(list(map(str,args)),env=env,capture_output=True,text=True,timeout=30);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
    commands.append({'args':list(map(str,args)),'exitCode':p.returncode,'log':bind(log)})
    if p.returncode:raise ValueError('Failed '+str(log))
    return p.stdout
objects=[]
for name in ['fault.c','fault_reference.c']:
    obj=out/(name+'.o');run([LLVM/'clang.exe','-std=gnu11','-O2','-DPS4JAVA_GPU_FAULT_REFERENCE','-I',HERE,'-I',ROOT/'native/gpu/v107','-c',HERE/name,'-o',obj],name);objects.append(obj)
obj=out/'context.o';run([LLVM/'clang++.exe','-std=c++17','-O2','-c',ROOT/'native/openjdk/orbis_signal_context.cpp','-o',obj],'context');objects.append(obj)
exe=out/'fault-reference.exe';run([LLVM/'clang++.exe',*objects,'-o',exe],'link')
record=json.loads(run([exe,'0'],'context-and-write'))
assert record['signal']==11 and record['contextCode']==0 and record['mainAddress']=='0x0000000000010000' and record['pc']=='0x0000000000010234' and record['faultAddress']=='0x00000000dead0000' and record['recoveryAttempted'] is False
for case in ['1','2']:assert run([exe,case],'restore-'+case).strip()=='FAULT_REFERENCE_RESTORE_PASS console=0 gpu=0'
for case in ['3','4']:assert run([exe,case],'post-native-restore-'+case).strip()=='POST_NATIVE_SIGNAL_RESTORE_PASS console=0'
assert record['appVersion']=='1.12'
report={'schema':1,'status':'passed_native_fault_and_owned_signal_restore_reference','cases':5,'consoleTested':False,'realSignalDelivered':False,'realKernelWriteUsed':False,'gpuAccelerated':False,'nativePlay':False,'record':record,
    'inputs':[bind(HERE/x) for x in ['fault.c','fault.h','fault_reference.c','test-fault.py']]+[bind(ROOT/'native/gpu/v107/fault_reference_platform.h')]+[bind(ROOT/'native/openjdk/orbis_signal_context.cpp'),bind(ROOT/'native/openjdk/orbis_signal_context.h')],
    'commands':commands,'executable':bind(exe),'scope':'Actual bounded context decoding/JSON formatting and rollback with injected PC endpoints; no console fault or GPU pass.'}
p=ROOT/'artifacts/gpu-window-fault-reference-1.12-1.07.json';p.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(p.read_bytes());print(json.dumps({'status':report['status'],'cases':5,'report':str(p)}))
