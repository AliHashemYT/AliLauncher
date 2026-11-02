"""Archive exact physical SDL crash and symbolize its application callers."""
from common import *
import shutil
out=output('sdl3-portcheck-008-evidence');snapshots=[]
for name in ['sdl3-orbis-library-v2.json','sdl3-orbis-present-build-v2.json','sdl3-orbis-present-package-v2.json',
    'sdl3-orbis-present-delivery-v2.json','minecraft263-console-collection-latest.json','sdl3-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
b=json.loads((out/'sdl3-orbis-present-build-v2.json').read_text(encoding='utf8'));assert b['buildId']=='alilauncher-sdl3-6fb30c06a0b04603'
c=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
logs=[x for x in c['files'] if 'sdl-2447496785-' in x['remote']]
assert all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
def path(suffix):return next(Path(x['local']['path']) for x in logs if x['remote'].endswith(suffix))
fault=json.loads(path('fault.json').read_text(encoding='utf8'));assert fault['signal']==11
stack=json.loads(path('stack.jsonl').read_text(encoding='utf8'))
commands=[]
r=run([LLVM/'llvm-nm.exe','--format=posix','--defined-only',b['executable']['path']],out,'ELF-main-symbol');commands.append(r);assert not r['exitCode']
main=next(int(line.split()[2],16) for line in Path(r['log']['path']).read_text(encoding='utf8').splitlines() if line.startswith('main T '))
base=int(fault['mainAddress'],16)-main
addresses=[int(x,16)-base-1 for x in stack['returnAddresses'] if base<=int(x,16)<base+0x2000000]
r=run([LLVM/'llvm-addr2line.exe','-f','-C','-i','-e',b['executable']['path'],*[hex(x) for x in addresses]],out,'symbolize-real-caller-frames');commands.append(r);assert not r['exitCode']
text=Path(r['log']['path']).read_text(encoding='utf8');assert 'SDL_FindInHashTable' in text and 'SDL_GetEnvironmentVariable' in text
assert 'SDL_hashtable.c:348' in text
report('sdl3-console-failure-0.08.json',dict(schema=1,status='physical_PS4_native_read_lock_fault_during_SDL_environment_lookup',
    runId='2447496785',archive=str(out),snapshots=snapshots,consoleLogs=logs,fault=fault,stack=stack,
    symbolication=commands,applicationBase=hex(base),applicationCaller='SDL_FindInHashTable, SDL_hashtable.c:348',
    failingOperation='SDL_LockRWLockForReading(table->lock) / native pthread reader lock',
    callerChain=['SDL_Log','SDL_GetLogPriority','SDL_InitLog','SDL_AddHintCallback','SDL_GetHint','SDL_getenv','SDL_GetEnvironmentVariable','SDL_FindInHashTable','SDL_LockRWLockForReading'],
    underlyingNativeImplementationOrABIErrorNotYetDistinguished=True,
    replacement='genuine upstream SDL generic RWLock over actual mutex/condition; not disabled locking',
    windowCreated=False,vulkanExecuted=False,minecraftExecuted=False,java25MilestoneChanged=False))
