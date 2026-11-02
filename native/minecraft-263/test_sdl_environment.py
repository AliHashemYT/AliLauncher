"""Execute the real SDL environment/hash/TLS code with actual host pthreads."""
from common import *
import importlib.util,sys
from prepare_sdl_mutex import prepare as prepare_mutex
abi='--native-mutex-abi' in sys.argv
spec=importlib.util.spec_from_file_location('sdl_environment_extract',ROOT/'native/openjdk/prepare-source.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
out=output('sdl3-environment-reference');commands=[]
SDL=Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14')
(out/'SDL_build_config.h').write_text('''#pragma once
#define HAVE_STDARG_H 1
#define HAVE_STDDEF_H 1
#define HAVE_STDINT_H 1
#define HAVE_SYS_TYPES_H 1
#define HAVE_STDIO_H 1
#define HAVE_STDLIB_H 1
#define HAVE_LIBC 1
#define HAVE_GETENV 1
#define HAVE_SETENV 1
#define HAVE_UNSETENV 1
#define HAVE_GCC_ATOMICS 1
#define SDL_THREAD_PTHREAD 1
#define SDL_THREAD_PTHREAD_RECURSIVE_MUTEX 1
''',encoding='utf8')
(out/'host_environment.h').write_text('''#include <stdlib.h>
int ali_reference_setenv(const char*,const char*,int);
int ali_reference_unsetenv(const char*);
#define setenv ali_reference_setenv
#define unsetenv ali_reference_unsetenv
''',encoding='utf8')
flags=['-std=gnu11','-O2','-g','-DNDEBUG=1','-DSDL_PLATFORM_PRIVATE=1','-DSDL_STATIC_LIB=1','-DSDL_DECLSPEC=','-ffunction-sections','-fdata-sections',
    '-I',out,'-I',SDL/'include','-I',SDL/'src','-I',HERE/'sdl','-include',out/'host_environment.h']
if abi:flags+=['-DALI_SDL_MUTEX_REFERENCE=1']
sources=[SDL/'src/stdlib/SDL_getenv.c',SDL/'src/SDL_hashtable.c',SDL/'src/SDL_utils.c',SDL/'src/stdlib/SDL_murmur3.c',
    SDL/'src/thread/SDL_thread.c',SDL/'src/thread/pthread/SDL_systls.c',SDL/'src/thread/generic/SDL_sysrwlock.c',
    SDL/'src/thread/pthread/SDL_sysmutex.c',SDL/'src/thread/pthread/SDL_syscond.c',SDL/'src/atomic/SDL_atomic.c',
    HERE/'sdl/SDL_orbisenvironment.c',HERE/'sdl/environment_reference.c']
if abi:sources.append(HERE/'sdl/mutex_abi_reference.c')
objects=[]
for src in sources:
    target=src
    if abi and src.name=='SDL_sysmutex.c':
        target=out/src.name;target.write_text(prepare_mutex(src.read_text(encoding='utf8')),encoding='utf8')
    if src.name in ['SDL_utils.c','SDL_thread.c']:
        # Keep the exact complete upstream persistent-string and TLS functions.
        # Do not drag unrelated device-name/gamepad/thread-launch code into this
        # focused environment executable or provide fake implementations for it.
        text=src.read_text(encoding='utf8');notice=text[:text.index('#include "SDL_internal.h"')]
        if src.name=='SDL_utils.c':
            begin=text.index('static SDL_TLSID SDL_string_storage;')
            end=text.index(h.extract_function(text,'const char *SDL_GetPersistentString(const char *string)'))
            end+=len(h.extract_function(text,'const char *SDL_GetPersistentString(const char *string)'))
            selected=text[begin:end];includes='#include "SDL_internal.h"\n'
        else:
            begin=text.index('static SDL_AtomicInt SDL_tls_allocated;')
            function=h.extract_function(text,'void SDL_Generic_QuitTLSData(void)')
            end=text.index(function)+len(function);selected=text[begin:end]
            includes='#include "SDL_internal.h"\n#include "SDL_thread_c.h"\n#include "SDL_systhread.h"\n'
        target=out/src.name;target.write_text(notice+'/* PC reference: exact upstream environment dependencies only. */\n'+includes+selected+'\n',encoding='utf8')
    if src.name=='SDL_getenv.c':
        # Host-only selection of the exact portable libc environment branch used
        # on Orbis, not SDL's Win32 environment implementation. Keep all functions.
        text=src.read_text(encoding='utf8');anchor='#include "SDL_internal.h"';assert text.count(anchor)==1
        text=text.replace(anchor,anchor+'\n/* PC-only platform selection for portable libc branch. */\n#undef SDL_PLATFORM_WINDOWS',1)
        # UCRT exports its environment through an accessor. Avoid a MinGW
        # pseudo-relocation of the legacy imported data alias; this is solely
        # the Windows host seam, not a change to the native Orbis source.
        text=text.replace('extern char **environ;','#define environ (*__p__environ())',1)
        target=out/src.name;target.write_text(text,encoding='utf8')
    obj=out/(src.stem+'.o');r=run([LLVM/'clang.exe',*flags,'-I',src.parent,'-c',target,'-o',obj],out,'compile-'+src.stem)
    r.update(source=bind(src),compiledSource=bind(target));commands.append(r);assert not r['exitCode'],r['log']['path'];objects.append(obj)
exe=out/'environment-reference.exe';r=run([LLVM/'clang.exe',*objects,'-static','-pthread','-o',exe],out,'link');commands.append(r);assert not r['exitCode'],r['log']['path']
r=run([exe],out,'execute-real-SDL-environment',60);commands.append(r);assert not r['exitCode'],r['log']['path']
text=Path(r['log']['path']).read_text(encoding='utf8');assert 'SDL_ENV_REFERENCE_OK' in text and 'stale_snapshot_reproduced=1' in text
if abi:assert 'SDL_MUTEX_ABI_REFERENCE_OK' in text
report('sdl3-environment-reference-v2.json' if abi else 'sdl3-environment-reference-v1.json',dict(schema=1,status='PC_actual_SDL_environment_hash_TLS_lock_snapshot_and_adapter_passed',
    outputDirectory=str(out),sources=[bind(p) for p in sources],commands=commands,result=text.strip(),
    nativeSeam='actual host CRT/pthreads; Windows setenv facade; portable libc SDL branch; pointer-attribute provider with deliberate failure/canary injection when ABI mode enabled',
    snapshotFaked=False,kernelResponsesInjected=abi,nativeMutexAbiAdapterTested=abi,ps4EnvironmentVerified=False))
