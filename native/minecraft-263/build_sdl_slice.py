"""Build actual SDL3 video/input adapter objects against Orbis; not full SDL."""
from common import *
SDL=Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14')
out=output('sdl3-orbis-slice');commands=[]
config=out/'SDL_build_config.h'
config.write_text('''#pragma once
#define HAVE_STDARG_H 1
#define HAVE_STDDEF_H 1
#define HAVE_STDINT_H 1
#define HAVE_LIBC 1
#define SDL_VIDEO_VULKAN 1
#define SDL_VIDEO_DRIVER_ORBIS 1
#define SDL_JOYSTICK_VIRTUAL 1
#define SDL_THREADS_DISABLED 1
#define SDL_HAPTIC_DISABLED 1
#define SDL_HIDAPI_DISABLED 1
''',encoding='utf8')
mesa=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d')
flags=['--target=x86_64-pc-freebsd12-elf','-O2','-g','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-DSDL_PLATFORM_PRIVATE=1',
    '-isysroot',SDK,'-isystem',SDK/'include','-I',out,'-I',SDL/'include','-I',SDL/'src','-I',mesa/'include',
    '-I',ROOT/'native/launcher-v231/input','-I',ROOT/'native/lwjgl/glfw/devices','-I',ROOT/'native/openjdk/include']
objects=[]
for source in [HERE/'sdl/SDL_orbisvideo.c',HERE/'sdl/SDL_orbisinput.cpp']:
    cpp=source.suffix=='.cpp';obj=out/(source.stem+'.o')
    cmd=[LLVM/('clang++.exe' if cpp else 'clang.exe'),*flags]
    cmd+=['-std=c++17','-nostdinc++','-isystem',SDK/'include/c++/v1'] if cpp else ['-std=gnu11']
    r=run([*cmd,'-c',source,'-o',obj],out,source.stem);r['source']=bind(source);commands.append(r)
    if r['exitCode']==0:objects.append(bind(obj))
archive=None
if len(objects)==2:
    target=out/'libSDL3-orbis-backend-components.a';r=run([LLVM/'llvm-ar.exe','rcs',target,*[x['path'] for x in objects]],out,'archive-adapter');commands.append(r)
    if not r['exitCode']:archive=bind(target)
report('sdl3-orbis-slice-v3.json',dict(schema=1,status='actual_SDL3_adapter_cross_compile_not_a_complete_library',outputDirectory=str(out),
    sourceCommit='147a8ee32dbf9ac02f3794964490687b6bbda1bc',commands=commands,objects=objects,archive=archive,
    completeSDLLinked=False,lwjgl343JniPorted=False,consoleInputVerified=False,videoOutPresented=False,
    liveResizeImplemented=False,softwareCursorImplemented=False,oldGlfwPathChanged=False))
