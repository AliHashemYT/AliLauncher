"""Compile actual SDL3 core plus real Orbis video/input, with explicit limits.

No fake SDL symbols or desktop drivers. Unsupported peripheral subsystems use
upstream failure paths. A complete selected-source compile is required; archive
creation is not a link/run or Minecraft compatibility claim.
"""
from common import *
from concurrent.futures import ThreadPoolExecutor
import tarfile
from prepare_sdl_trace import instrument
from prepare_sdl_mutex import prepare as prepare_mutex
verify_sources();out=output('sdl3-orbis-library');commands=[]
SDL=Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14')
config='''#pragma once
#define HAVE_STDARG_H 1
#define HAVE_STDDEF_H 1
#define HAVE_STDINT_H 1
#define HAVE_SYS_TYPES_H 1
#define HAVE_STDIO_H 1
#define HAVE_STDLIB_H 1
#define HAVE_STRING_H 1
#define HAVE_STRINGS_H 1
#define HAVE_MATH_H 1
#define HAVE_FLOAT_H 1
#define HAVE_LIMITS_H 1
#define HAVE_CTYPE_H 1
#define HAVE_INTTYPES_H 1
#define HAVE_ALLOCA_H 1
#define HAVE_LIBC 1
#define SDL_SIZEOF_WCHAR_T 2
#define HAVE_GETRESUID 1
#define HAVE_GETRESGID 1
#define HAVE_MALLOC 1
#define HAVE_CALLOC 1
#define HAVE_REALLOC 1
#define HAVE_FREE 1
#define HAVE_ALLOCA 1
#define HAVE_GETENV 1
#define HAVE_SETENV 1
#define HAVE_PUTENV 1
#define HAVE_UNSETENV 1
#define HAVE_MEMSET 1
#define HAVE_MEMCPY 1
#define HAVE_MEMMOVE 1
#define HAVE_MEMCMP 1
#define HAVE_STRLEN 1
#define HAVE_STRNLEN 1
#define HAVE_STRCMP 1
#define HAVE_STRNCMP 1
#define HAVE_STRCASECMP 1
#define HAVE_STRNCASECMP 1
#define HAVE_STRCHR 1
#define HAVE_STRRCHR 1
#define HAVE_STRSTR 1
#define HAVE_STRTOL 1
#define HAVE_STRTOUL 1
#define HAVE_STRTOLL 1
#define HAVE_STRTOULL 1
#define HAVE_STRTOD 1
#define HAVE_VSSCANF 1
#define HAVE_VSNPRINTF 1
#define HAVE_FOPEN64 1
#define HAVE_FSEEKO64 1
#define HAVE_FTELLO64 1
#define HAVE_FSYNC 1
#define HAVE_FDATASYNC 1
#define HAVE_GCC_ATOMICS 1
#define HAVE_GCC_SYNC_LOCK_TEST_AND_SET 1
#define SDL_PLATFORM_PRIVATE_NAME "Orbis / AliLauncher by AliHashemYT"
#define SDL_VIDEO_VULKAN 1
#define SDL_VIDEO_DRIVER_PRIVATE 1
#define PRIVATE_bootstrap ORBIS_bootstrap
#define SDL_JOYSTICK_VIRTUAL 1
#define SDL_HAPTIC_DISABLED 1
#define SDL_HIDAPI_DISABLED 1
#define SDL_SENSOR_DISABLED 1
#define SDL_PROCESS_DUMMY 1
#define SDL_LOADSO_DUMMY 1
#define SDL_FILESYSTEM_DUMMY 1
#define SDL_FSOPS_DUMMY 1
#define SDL_CAMERA_DRIVER_DUMMY 1
#define SDL_DIALOG_DUMMY 1
#define SDL_TRAY_DUMMY 1
#define SDL_THREAD_PTHREAD 1
#define SDL_THREAD_PTHREAD_RECURSIVE_MUTEX 1
#define SDL_ASYNCIO_GENERIC 1
#define SDL_TIME_UNIX 1
'''
(out/'SDL_build_config.h').write_text(config,encoding='utf8')
# Pin every compiled upstream translation unit to the original source archive.
lock=json.loads((HERE/'source.lock.json').read_text(encoding='utf8'))
pin=next(x for x in lock['sources'] if x['name']=='SDL-3.4.14')
assert bind(ROOT/pin['archive'])['sha256']==pin['sha256']
patterns=['src/*.c']+[f'src/{d}/*.c' for d in ['atomic','audio','camera','cpuinfo','events','filesystem','gpu','haptic','io',
    'joystick','libm','locale','misc','power','process','render','sensor','stdlib','storage','thread','time','timer','tray','video','main']]
patterns += [f'src/{d}/*.c' for d in ['core','core/unix','audio/dummy','camera/dummy','filesystem/dummy','haptic/dummy',
    'io/generic','joystick/virtual','loadso/dummy','locale/dummy','misc/dummy','process/dummy','render/software',
    'sensor/dummy','storage/generic','thread/pthread','time/unix','tray/dummy','dialog/dummy','main/generic','video/yuv2rgb']]
sources=sorted(set(p for pattern in patterns for p in SDL.glob(pattern)))
# POSIX unnamed semaphores are not supported by this SDK. Use SDL's genuine
# mutex/condition implementation. Avoid condattr clock-id assumptions too.
sources=[p for p in sources if p.relative_to(SDL).as_posix() not in ['src/thread/pthread/SDL_syssem.c','src/thread/pthread/SDL_sysrwlock.c']]
sources += [SDL/'src/thread/generic/SDL_syssem.c',SDL/'src/thread/generic/SDL_sysrwlock.c',SDL/'src/hidapi/SDL_hidapi.c']
with tarfile.open(ROOT/pin['archive'],'r:gz') as tar:
    entries={x.name.split('/',1)[1]:x for x in tar.getmembers() if x.isfile() and '/' in x.name}
    for p in sources:
        assert p.read_bytes()==tar.extractfile(entries[p.relative_to(SDL).as_posix()]).read(),'Unpinned SDL source '+str(p)
mesa=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d')
flags=['--target=x86_64-pc-freebsd12-elf','-O2','-g','-fno-omit-frame-pointer','-fPIC','-fno-stack-protector','-ffunction-sections','-fdata-sections',
    '-D__ORBIS__=1','-DSDL_PLATFORM_PRIVATE=1','-DNDEBUG=1','-fshort-wchar','-isysroot',SDK,'-isystem',SDK/'include',
    '-I',out,'-I',SDL/'include','-I',SDL/'src','-I',SDL/'src/stdlib','-I',HERE/'sdl','-I',mesa/'include','-I',ROOT/'native/launcher-v231/input',
    '-I',ROOT/'native/lwjgl/glfw/devices','-I',ROOT/'native/openjdk/include']
extras=[HERE/'sdl/SDL_orbisvideo.c',HERE/'sdl/SDL_orbisinput.cpp',HERE/'sdl/SDL_orbistimer.c',HERE/'sdl/SDL_orbisenvironment.c']
def compile(p):
    name=p.relative_to(SDL).as_posix().replace('/','-') if p.is_relative_to(SDL) else p.name
    obj=out/(name+'.o');cxx=p.suffix=='.cpp'
    c=[LLVM/('clang++.exe' if cxx else 'clang.exe'),*flags,'-I',p.parent]
    c+=['-std=c++17','-nostdinc++','-isystem',SDK/'include/c++/v1'] if cxx else ['-std=gnu11']
    target=p
    if p.name=='SDL_sysmutex.c':
        target=out/p.name;target.write_text(prepare_mutex(p.read_text(encoding='utf8')),encoding='utf8')
    if p.name=='SDL_getenv.c':
        # SDK setenv/getenv use this process's real libc environment. Avoid a
        # FreeBSD rtld lookup through an unsupported default dlopen handle.
        target=out/'SDL_getenv.c';text=p.read_text(encoding='utf8')
        anchor='#elif defined(SDL_PLATFORM_FREEBSD)';assert text.count(anchor)==1
        target.write_text(text.replace(anchor,anchor+' && !defined(SDL_PLATFORM_PRIVATE)',1),encoding='utf8')
    original=target.read_text(encoding='utf8');observed=instrument(p,original)
    if observed!=original:
        target=out/name;target.write_text(observed,encoding='utf8')
    r=run([*c,'-c',target,'-o',obj],out,name,240);r['source']=bind(p);r['compiledSource']=bind(target)
    if not r['exitCode']:r['object']=bind(obj)
    return r
with ThreadPoolExecutor(max_workers=3) as pool:units=list(pool.map(compile,sources+extras))
archive=None
if all(not r['exitCode'] for r in units):
    dest=out/'libSDL3-orbis.a';rsp=out/'objects.rsp';rsp.write_text('\n'.join('"'+r['object']['path'].replace('\\','/')+'"' for r in units),encoding='utf8')
    r=run([LLVM/'llvm-ar.exe','rcs',dest,'@'+str(rsp)],out,'archive-selected-SDL3');commands.append(r)
    if not r['exitCode']:archive=bind(dest)
report('sdl3-orbis-library-v5.json',dict(schema=1,status='selected_source_archive_built_not_linked_or_run' if archive else 'source_compile_blocked',
    outputDirectory=str(out),configuration=bind(out/'SDL_build_config.h'),sourceCommit=pin['commit'],units=units,commands=commands,archive=archive,
    compiledUnits=sum(not r['exitCode'] for r in units),failedUnits=sum(bool(r['exitCode']) for r in units),
    wholeLibraryStrictLinked=False,consoleTested=False,minecraftExecuted=False,
    rwlockBackend='genuine SDL upstream generic reader/writer lock over recursive mutex and condition',
    environmentAdapter='explicit real libc-to-SDL snapshot synchronization with exact dual readback',
    mutexAttributeAdapter='native pointer-sized handle in canary-guarded storage; no SDK four-byte attribute local',
    mutexAttributeHeader=bind(HERE/'sdl/SDL_orbismutexattr.h'),mutexSourcePreparation=bind(HERE/'prepare_sdl_mutex.py'),
    unsupported=['SDL audio device backend','SDL_GPU renderer','desktop shared libraries','file dialogs','external URL/process launch',
        'SDL filesystem convenience backend','gyro','touchpad coordinates','live swapchain resize'],
    stableGlfwPathChanged=False))
if not archive:raise SystemExit(1)
