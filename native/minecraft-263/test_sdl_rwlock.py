"""Run actual upstream SDL generic RWLock with real host pthread primitives."""
from common import *
import sys
from prepare_sdl_mutex import prepare as prepare_mutex
abi='--native-mutex-abi' in sys.argv
out=output('sdl3-rwlock-reference');commands=[]
SDL=Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14')
(out/'SDL_build_config.h').write_text('''#pragma once
#define HAVE_STDARG_H 1
#define HAVE_STDDEF_H 1
#define HAVE_STDINT_H 1
#define HAVE_SYS_TYPES_H 1
#define HAVE_STDIO_H 1
#define HAVE_STDLIB_H 1
#define HAVE_LIBC 1
#define HAVE_GCC_ATOMICS 1
#define SDL_THREAD_PTHREAD 1
#define SDL_THREAD_PTHREAD_RECURSIVE_MUTEX 1
''',encoding='utf8')
flags=['-std=gnu11','-O2','-g','-DNDEBUG=1','-DSDL_PLATFORM_PRIVATE=1','-DSDL_STATIC_LIB=1',
    '-I',out,'-I',SDL/'include','-I',SDL/'src','-I',HERE/'sdl']
if abi:flags+=['-DALI_SDL_MUTEX_REFERENCE=1']
sources=[SDL/'src/thread/generic/SDL_sysrwlock.c',SDL/'src/thread/pthread/SDL_sysmutex.c',
    SDL/'src/thread/pthread/SDL_syscond.c',SDL/'src/atomic/SDL_atomic.c',HERE/'sdl/rwlock_reference.c']
if abi:sources.append(HERE/'sdl/mutex_abi_reference.c')
objects=[]
for src in sources:
    target=src
    if abi and src.name=='SDL_sysmutex.c':
        target=out/src.name;target.write_text(prepare_mutex(src.read_text(encoding='utf8')),encoding='utf8')
    obj=out/(src.stem+'.o');r=run([LLVM/'clang.exe',*flags,'-I',src.parent,'-c',target,'-o',obj],out,'compile-'+src.stem)
    r.update(source=bind(src),compiledSource=bind(target));commands.append(r)
    assert not r['exitCode'],r['log']['path'];objects.append(obj)
exe=out/'rwlock-reference.exe';r=run([LLVM/'clang.exe',*objects,'-static','-pthread','-o',exe],out,'link');commands.append(r);assert not r['exitCode'],r['log']['path']
r=run([exe],out,'execute-concurrent-real-lock',60);commands.append(r);assert not r['exitCode'],r['log']['path']
assert 'SDL_RWLOCK_REFERENCE_OK' in Path(r['log']['path']).read_text(encoding='utf8')
report('sdl3-rwlock-reference-v2.json' if abi else 'sdl3-rwlock-reference-v1.json',dict(schema=1,status='PC_actual_upstream_RWLock_and_pthread_mutex_condition_atomic_passed',
    outputDirectory=str(out),sources=[bind(p) for p in sources],commands=commands,
    readers=4,writers=2,operations=30000,checkedWrites=10000,lockingDisabled=False,kernelResponsesInjected=False,
    nativeMutexAbiAdapterTested=abi,ps4LockingVerified=False))
