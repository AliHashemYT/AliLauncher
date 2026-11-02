"""Freeze the physical SDL0.07 init fault without inventing its caller."""
from common import *
import shutil
out=output('sdl3-portcheck-007-evidence');snapshots=[]
for name in ['sdl3-orbis-library-v1.json','sdl3-orbis-present-build-v1.json','sdl3-orbis-present-package-v1.json',
    'sdl3-orbis-present-delivery-v1.json','minecraft263-console-collection-latest.json','sdl3-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
collection=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
logs=[r for r in collection['files'] if 'sdl-2304573974-' in r['remote']]
assert logs and all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
def path(suffix):return next(Path(x['local']['path']) for x in logs if x['remote'].endswith(suffix))
t=[json.loads(x) for x in path('trace.jsonl').read_text(encoding='utf8').splitlines()]
assert t[0]['buildId']=='alilauncher-sdl3-940898fea8ae40e6' and t[-1]['stage']=='before-SDL-Init'
f=json.loads(path('fault.json').read_text(encoding='utf8'));assert f['signal']==11 and f['contextCode']==0
report('sdl3-console-failure-0.07.json',dict(schema=1,status='physical_PS4_SIGSEGV_inside_SDL_Init_before_window',
    runId='2304573974',archive=str(out),snapshots=snapshots,consoleLogs=logs,fault=f,
    lastElapsedUs=t[-1]['elapsedUs'],gnmEntryValidationPassed=True,workerStackQueryPassed=True,
    windowCreated=False,vulkanInstanceCreated=False,swapchainCreated=False,videoOutPresented=False,
    exactNativeCallerKnown=False,rootCauseConfirmed=False,
    caveat='Fault PC is outside the main executable; no caller stack was retained. No inference of GPU allocation or Java failure.',
    java25SmokeRegressed=False,minecraftExecuted=False,stableLauncherTouched=False))
