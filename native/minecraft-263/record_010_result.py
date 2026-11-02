"""Freeze every collected physical 0.10 run and its first error."""
from common import *
import shutil
out=output('sdl3-portcheck-010-evidence');snapshots=[]
for name in ['sdl3-orbis-library-v4.json','sdl3-orbis-present-build-v4.json','sdl3-orbis-present-package-v4.json',
    'sdl3-orbis-present-delivery-v4.json','minecraft263-console-collection-latest.json','sdl3-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
b=json.loads((out/'sdl3-orbis-present-build-v4.json').read_text(encoding='utf8'))
assert b['buildId']=='alilauncher-sdl3-a0fc1cbb520b4c5e'
c=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'));runs=[]
for row in json.loads((out/'sdl3-console-results-latest.json').read_text(encoding='utf8'))['runs']:
    rid=row['runId'];logs=[x for x in c['files'] if f'sdl-{rid}-' in x['remote']]
    assert logs and all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
    def path(suffix):return next(Path(x['local']['path']) for x in logs if x['remote'].endswith(suffix))
    summary=json.loads(path('summary.json').read_text(encoding='utf8'))
    trace=[json.loads(x) for x in path('trace.jsonl').read_text(encoding='utf8').splitlines() if x]
    assert summary['buildId']==b['buildId'] and summary['code']==5 and summary['presented']==0
    assert path('fault.json').stat().st_size==0 and path('stack.jsonl').stat().st_size==0
    assert any(x.get('stage')=='SDL-environment-before-sync-mask' and x['value']==3 for x in trace)
    assert any(x.get('stage')=='SDL-environment-sync-entry' and x['value']==0 and x['code']==5 for x in trace)
    error=path('error.log').read_text(encoding='utf8').strip();assert error=="SDL_ERROR Parameter 'table' is invalid"
    assert trace[-1]['stage']=='shell-exit-request' and trace[-1]['code']==0
    runs.append(dict(runId=rid,summary=summary,error=error,logs=logs,lastTrace=trace[-1]))
assert len(runs)==4
commands=[]
r=run([LLVM/'llvm-objdump.exe','-d','--no-show-raw-insn','--disassemble-symbols=SDL_CreateMutex',b['executable']['path']],out,'old-mutex-stack-layout');commands.append(r)
assert not r['exitCode'];text=Path(r['log']['path']).read_text(encoding='utf8')
assert 'leaq\t-0x14(%rbp), %r14' in text and 'pthread_mutexattr_init@plt' in text
report('sdl3-console-result-0.10.json',dict(schema=1,status='physical_controlled_invalid_SDL_environment_table_failure',archive=str(out),snapshots=snapshots,runs=runs,
    diagnosis='Native libc and SDL unsafe getters agree; SDL cached getter absent. SDL_SetEnvironmentVariable fails with invalid table. No SDL_Init/window/frame or native fatal signal.',
    confirmedCodeDefect='SDL_CreateMutex reserves SDK four-byte pthread_mutexattr_t at RBP-20; native pointer-sized attribute write overlaps saved RBX at RBP-16 by four bytes.',
    causalLimit='The ABI overwrite is proven by compiled layout plus previously verified native handle width. This run did not directly sample the overwritten saved register.',
    disassembly=commands,nativeAttributeEvidence=bind(ROOT/'artifacts/openjdk-native-sync-probe.json'),
    nativeAdapterReference=bind(ROOT/'native/mesa/runtime_adapter.c'),physicalPresentationPassed=False,minecraftExecuted=False))
