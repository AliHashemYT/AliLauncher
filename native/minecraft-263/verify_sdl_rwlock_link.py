"""Bind replacement lock archive member and executable definitions to this PKG."""
from common import *
out=output('sdl3-rwlock-link');commands=[]
lp=ROOT/'artifacts/sdl3-orbis-library-v5.json';library=json.loads(lp.read_text(encoding='utf8'))
bp=ROOT/'artifacts/sdl3-orbis-present-build-v5.json';build=json.loads(bp.read_text(encoding='utf8'))
assert bind(library['archive']['path'])==library['archive'] and bind(build['executable']['path'])==build['executable']
rows=[x for x in library['units'] if Path(x['source']['path']).name=='SDL_sysrwlock.c']
assert len(rows)==1 and '/generic/' in rows[0]['source']['path'].replace('\\','/') and not rows[0]['exitCode']
assert bind(rows[0]['object']['path'])==rows[0]['object']
config=Path(library['configuration']['path']).read_text(encoding='utf8');assert 'SDL_THREADS_DISABLED' not in config and 'SDL_THREAD_PTHREAD 1' in config
def checked(c,label):
    r=run(c,out,label);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
members=checked([LLVM/'llvm-ar.exe','t',library['archive']['path']],'archive-members')
assert 'src-thread-generic-SDL_sysrwlock.c.o' in members and 'src-thread-pthread-SDL_sysrwlock.c.o' not in members
undefined=checked([LLVM/'llvm-nm.exe','--undefined-only',rows[0]['object']['path']],'replacement-native-dependencies')
assert 'pthread_rwlock_' not in undefined and 'SDL_LockMutex' in undefined and 'SDL_WaitCondition' in undefined
symbols=checked([LLVM/'llvm-nm.exe','--defined-only','--format=posix',build['executable']['path']],'final-ELF-lock-definitions')
for name in ['SDL_CreateRWLock','SDL_LockRWLockForReading','SDL_LockRWLockForWriting','SDL_UnlockRWLock',
    'AliSDL_SetProcessEnvironment','AliSDL_SyncProcessEnvironment']:
    assert len([x for x in symbols.splitlines() if x.startswith(name+' T ')])==1
i=build['linkCommand'].index(library['archive']['path']);assert build['linkCommand'][i-1]=='--whole-archive' and build['linkCommand'][i+1]=='--no-whole-archive'
adapter=next(x for x in library['units'] if Path(x['source']['path']).name=='SDL_orbisenvironment.c')
assert not adapter['exitCode'] and bind(adapter['source']['path'])==adapter['source']
assert bind(adapter['object']['path'])==adapter['object']
mutex=next(x for x in library['units'] if Path(x['source']['path']).name=='SDL_sysmutex.c')
assert not mutex['exitCode'] and bind(mutex['compiledSource']['path'])==mutex['compiledSource']
compiled=Path(mutex['compiledSource']['path']).read_text(encoding='utf8')
assert 'ali_sdl_recursive_mutex_init(&mutex->id)' in compiled and 'pthread_mutexattr_t attr;' not in compiled
assert bind(library['mutexAttributeHeader']['path'])==library['mutexAttributeHeader']
disassembly=checked([LLVM/'llvm-objdump.exe','-d','--no-show-raw-insn','--disassemble-symbols=SDL_CreateMutex',build['executable']['path']],'final-ELF-native-mutex-constructor')
assert 'pthread_mutexattr_init@plt' in disassembly and 'pthread_mutexattr_destroy@plt' in disassembly
report('sdl3-rwlock-link-v3.json',dict(schema=1,status='PC_archive_and_final_native_ELF_SDL_lock_environment_native_attribute_adapter_verified',
    library=bind(lp),build=bind(bp),object=rows[0]['object'],commands=commands,
    onlyGenericSdlRwlockMember=True,selectedMemberHasNoNativePthreadRwlockCalls=True,threadsEnabled=True,
    environmentAdapterObject=adapter['object'],nativeMutexObject=mutex['object'],nativeMutexCompiledSource=mutex['compiledSource'],
    nativeMutexHeader=library['mutexAttributeHeader'],oldUndersizedAttributeLocalRemoved=True,physicalPs4OperationVerified=False))
