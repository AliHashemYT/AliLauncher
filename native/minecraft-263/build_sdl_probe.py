"""Strict link genuine SDL3/Orbis input to direct RADV, without JVM/EGL/Zink."""
from common import *
import uuid
verify_sources();out=output('sdl3-orbis-present');commands=[];objects=[]
library=json.loads((ROOT/'artifacts/sdl3-orbis-library-v5.json').read_text(encoding='utf8'))
assert library['archive'] and library['failedUnits']==0 and bind(library['archive']['path'])==library['archive']
baseline=json.loads((ROOT/'artifacts/minecraft263-vulkan-build-v1.json').read_text(encoding='utf8'))
identity='alilauncher-sdl3-'+uuid.uuid4().hex[:16]
(out/'sdl_probe_identity.h').write_text('#define ALI_SDL_BUILD_ID "'+identity+'"\n',encoding='utf8')
SDL=Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14')
mesa=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d')
flags=['--target=x86_64-pc-freebsd12-elf','-O2','-g','-fno-omit-frame-pointer','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-D__PS4__=1','-D_GNU_SOURCE=1',
    '-fshort-wchar','-isysroot',SDK,'-isystem',SDK/'include','-I',SDL/'include','-I',out,'-I',mesa/'include',
    '-I',ROOT/'native/gpu/v107','-I',ROOT/'native/gpu/window-v116','-I',ROOT/'native/lwjgl/glfw/devices',
    '-I',ROOT/'native/launcher-v231/input','-I',ROOT/'native/openjdk/include','-I',ROOT/'native/openjdk','-I',HERE/'sdl']
def checked(c,label,timeout=240):
    r=run(c,out,label,timeout);commands.append(r);return r
sources=[HERE/'sdl/present_probe.c',HERE/'sdl/fault_stack.c',ROOT/'native/gpu/window-v116/video_trace.c',ROOT/'native/lwjgl/glfw/devices/orbis_hid_source.c',
    ROOT/'native/lwjgl/glfw/devices/keyboard_loader.c',ROOT/'native/launcher-v231/input/model.cpp']
for source in sources:
    obj=out/(source.name+'.o');cxx=source.suffix=='.cpp'
    c=[LLVM/('clang++.exe' if cxx else 'clang.exe'),*flags]
    c+=['-std=c++17','-nostdinc++','-isystem',SDK/'include/c++/v1'] if cxx else ['-std=gnu11']
    r=checked([*c,'-c',source,'-o',obj],'compile-'+source.name);assert not r['exitCode'],r['log']['path'];objects.append(bind(obj))
# Recompile the fatal observer with the correct package version and the new
# bounded frame hook. The original fatal signal delivery is unchanged.
fault_source=ROOT/'native/gpu/v107/fault.c';text=fault_source.read_text(encoding='utf8')
text=text.replace('1.07','0.11');anchor='        struct Buffer b={{0},0};'
assert text.count(anchor)==1
text=text.replace(anchor,'        ali_sdl_fault_stack(&observed);\n'+anchor,1)
p=out/'fault-observed.c';p.write_text('#include "fault_stack.h"\n'+text,encoding='utf8');obj=out/'fault-observed.o'
r=checked([LLVM/'clang.exe',*flags,'-std=gnu11','-c',p,'-o',obj],'compile-native-fault-observer');assert not r['exitCode'];objects.append(bind(obj))
link=baseline['linkCommand'][:];obsolete={r['path'] for r in baseline['objects']}
link=[x for x in link if x not in obsolete and not x.endswith('fault.c.o')];elf=out/'alilauncher-sdl3-present.elf';link[link.index('-o')+1]=str(elf)
link[1:1]=[x['path'] for x in objects]+['--whole-archive',library['archive']['path'],'--no-whole-archive']
link[1:1]=['--wrap='+x for x in ['sceVideoOutOpen','sceVideoOutRegisterBuffers','sceVideoOutSubmitFlip','sceVideoOutGetFlipStatus','sceVideoOutClose']]
link[1:1]=['-L'+str(SDK/'lib'),'-lSceUserService','-lScePad','-lSceKeyboard','-lSceMouse']
inputs=[bind(x) for x in link if x.endswith(('.o','.a','.ld'))]
rsp=out/'link.rsp';rsp.write_text('\n'.join('"'+str(x).replace('\\','/')+'"' for x in link[1:]),encoding='utf8')
r=checked([link[0],'@'+str(rsp)],'strict-link-SDL3-direct-Vulkan',600)
report('sdl3-orbis-present-build-v5.json',dict(schema=1,status='strict_linked_not_run' if not r['exitCode'] else 'native_link_blocked',
    outputDirectory=str(out),buildId=identity,appVersion='0.11',commands=commands,objects=objects,inputs=inputs,
    executable=bind(elf) if elf.is_file() and not r['exitCode'] else None,linkCommand=link,
    sdlLibrary=bind(ROOT/'artifacts/sdl3-orbis-library-v5.json'),driver=baseline['driver'],
    javaRuntimeLinked=False,eglLinked=False,zinkLinked=False,minecraftIncluded=False,videoOutPhysicalPass=False,
    selectedSdlArchiveWholeLinked=not r['exitCode'],
    sourceFiles=[bind(p) for p in sources]))
if r['exitCode']:raise SystemExit(1)
