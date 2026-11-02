"""Exercise the actual resolver/wrappers with injected PC endpoints only."""
from pathlib import Path
from datetime import datetime, timezone
import json, subprocess, hashlib, os
HERE=Path(__file__).parent;ROOT=HERE.resolve().parents[2]
def bind(p):
    p=Path(p).resolve()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
out=Path('D:/PS4-Java-Builds/gpu-submission-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True)
source=out/'reference.c'
source.write_text((HERE/'submission_reference.c').read_text())
llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ)
env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
exe=out/'test.exe';commands=[];test_result=None
for argv in [[llvm/'clang.exe','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-DPS4JAVA_GPU_SUBMISSION_REFERENCE','-I',HERE,HERE/'submission.c',source,'-o',exe],[exe]]:
    argv=list(map(str,argv));p=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=30)
    assert p.returncode==0,p.stdout+p.stderr
    commands.append({'command':argv,'exitCode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    if argv==[str(exe)]:test_result=json.loads(p.stdout)
assert test_result and test_result['cases']==78 and test_result['checks']>19000,test_result
link_path=ROOT/'artifacts/gpu-trace-link-1.07.json';link=json.loads(link_path.read_text())
assert link['status']=='strict_linked_native_gpu_trace_probe' and link['appVersion']=='1.07'
command=next(r['command'] for r in link['commands'] if '--no-undefined' in r['command'])
assert all(command.count('--wrap='+n)==1 for n in ['sceGnmFlushGarlic','sceGnmSubmitCommandBuffers','sceGnmAreSubmitsAllowed','mesa_log'])
for path in [HERE/'submission.c',HERE/'module_shape.h']:
    expected=bind(path);assert expected in link['inputs'],'Source differs from strict native link: '+str(path)
report={'schema':1,'status':'passed_transparent_submission_forwarding_reference',
    'cases':test_result['cases'],'checks':test_result['checks'],'consoleTested':False,
    'realDriverCalled':False,'gpuAccelerated':False,'nativePlay':False,
    'inputs':[bind(__file__),bind(HERE/'submission_reference.c'),bind(HERE/'submission.c'),bind(HERE/'module_shape.h'),bind(source),bind(link_path)],
    'executable':bind(exe),'commands':commands,
    'scope':'Actual resolver with injected PC module-list, module-info, dlsym, protection, sandbox-word and module-load endpoints: malformed-output rejection and fail-closed fallback eligibility; bounded sandbox-relative loading and mandatory named-module rescan; three same-module executable exports; exact submission pointers/count, signed submission and allowed-query return values; independent copied/original va_list consumption. Native ELF uses all four wrappers. No firmware or actual GPU execution.'}
p=ROOT/'artifacts/gpu-submission-reference-1.07.json';p.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'cases':report['cases'],'checks':report['checks'],'report':str(p)}))
