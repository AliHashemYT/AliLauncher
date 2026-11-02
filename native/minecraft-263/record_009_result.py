"""Freeze both physical 0.09 runs before changing the current candidate."""
from common import *
import shutil
out=output('sdl3-portcheck-009-evidence');snapshots=[]
for name in ['sdl3-orbis-library-v3.json','sdl3-orbis-present-build-v3.json','sdl3-orbis-present-package-v3.json',
    'sdl3-orbis-present-delivery-v3.json','minecraft263-console-collection-latest.json','sdl3-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
b=json.loads((out/'sdl3-orbis-present-build-v3.json').read_text(encoding='utf8'))
assert b['buildId']=='alilauncher-sdl3-4510ec676b5040a6'
c=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'));runs=[]
for rid in ['2363862751','3009055170']:
    logs=[x for x in c['files'] if f'sdl-{rid}-' in x['remote']]
    assert logs and all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
    def path(suffix):return next(Path(x['local']['path']) for x in logs if x['remote'].endswith(suffix))
    summary=json.loads(path('summary.json').read_text(encoding='utf8'))
    trace=[json.loads(x) for x in path('trace.jsonl').read_text(encoding='utf8').splitlines() if x]
    assert summary['buildId']==b['buildId'] and summary['code']==92 and summary['presented']==0
    assert path('fault.json').stat().st_size==0 and path('stack.jsonl').stat().st_size==0
    assert any(x.get('stage')=='after-SDL-environment-read' and x['code']==92 for x in trace)
    assert trace[-1]['stage']=='shell-exit-request' and trace[-1]['code']==0
    runs.append(dict(runId=rid,summary=summary,logs=logs,lastTrace=trace[-1]))
report('sdl3-console-result-0.09.json',dict(schema=1,status='physical_controlled_environment_preflight_failure_no_recorded_native_fault',
    archive=str(out),snapshots=snapshots,runs=runs,previousNativeReadLockFaultReproduced=False,
    firstFailure='SDL_getenv ORBIS_EGL_MODE did not equal 1280x720 after plain libc setenv',
    diagnosisLimit='0.09 did not record whether the value was absent or different, nor the libc getter result. Snapshot/import/lookup cause not distinguished.',
    sourceFinding='SDL environment is a snapshot: plain libc setenv does not promise to update it. Synchronize through the real SDL environment API and verify both reads.',
    upstreamReference='https://wiki.libsdl.org/SDL3/SDL_GetEnvironment',
    sdlInitializationPassed=False,physicalPresentationPassed=False,minecraftExecuted=False,java25MilestoneChanged=False))
