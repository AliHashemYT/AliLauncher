"""Generate actual SDL symbol provider and strict-link all new core/FFI code.
This is an ELF link audit only, not a runnable Java25 integration candidate.
"""
from common import *
import re
out=output('lwjgl343-sdl-link');commands=[]
core=json.loads((ROOT/'artifacts/lwjgl343-orbis-native-v1.json').read_text(encoding='utf8'))
ffi=json.loads((ROOT/'artifacts/libffi38-orbis-build-v1.json').read_text(encoding='utf8'))
baseline=json.loads((ROOT/'artifacts/sdl3-orbis-present-build-v5.json').read_text(encoding='utf8'))
for p in [core['archive'],ffi['archive'],baseline['executable']]:assert bind(p['path'])==p
image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'));headers=Path(image['directory'])/'native-headers'
r=run([LLVM/'llvm-nm.exe','--defined-only','--format=posix',baseline['executable']['path']],out,'defined-SDL-symbols');commands.append(r);assert not r['exitCode']
defined={x.split()[0] for x in Path(r['log']['path']).read_text(encoding='utf8').splitlines() if len(x.split())>=3 and x.split()[1]=='T'}
proc=Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14/src/dynapi/SDL_dynapi_procs.h')
public=set(re.findall(r'SDL_DYNAPI_PROC\([^,]+,\s*(SDL_\w+),',proc.read_text(encoding='utf8')))
names=sorted(public&defined);assert len(names)>800 and {'SDL_Init','SDL_CreateWindow','SDL_Vulkan_GetVkGetInstanceProcAddr','SDL_PollEvent'}<=set(names)
source=out/'sdl343-symbols.c';text='/* AliLauncher generated real SDL public symbols, never stubbed addresses. */\n#include <stdint.h>\n#include <string.h>\n'
for n,name in enumerate(names):text+='extern void sdl343_symbol_'+str(n)+'(void) __asm__("'+name+'");\n'
text+='typedef struct {const char *name; void(*address)(void);} Entry;\nstatic const Entry entries[]={\n'
text+=''.join('{"'+name+'",sdl343_symbol_'+str(n)+'},\n' for n,name in enumerate(names))+'};\n'
text+='''uintptr_t ali343_find_sdl_symbol(const char *name){
    if(!name)return 0;
    unsigned left=0,right=sizeof(entries)/sizeof(entries[0]);
    while(left<right){unsigned mid=left+(right-left)/2;int c=strcmp(name,entries[mid].name);
        if(!c)return (uintptr_t)entries[mid].address;if(c<0)right=mid;else left=mid+1;}
    return 0;
}
''';source.write_text(text,encoding='utf8')
flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-isysroot',SDK,'-isystem',SDK/'include',
    '-I',headers,'-I',SOURCE/'src/java.base/share/native/include','-I',SOURCE/'src/java.base/unix/native/include']
objects=[]
for p in [source,HERE/'lwjgl343/static_modules.c']:
    obj=out/(p.stem+'.o');r=run([LLVM/'clang.exe',*flags,'-c',p,'-o',obj],out,p.stem);commands.append(r);assert not r['exitCode'];objects.append(bind(obj))
link=baseline['linkCommand'][:];elf=out/'native-component-link-audit.elf';link[link.index('-o')+1]=str(elf)
link[1:1]=[x['path'] for x in objects]+['--whole-archive',core['archive']['path'],ffi['archive']['path'],'--no-whole-archive']
rsp=out/'link.rsp';rsp.write_text('\n'.join('"'+str(x).replace('\\','/')+'"' for x in link[1:]),encoding='utf8')
r=run([link[0],'@'+str(rsp)],out,'strict-link-all-new-native-components',600);commands.append(r)
report('lwjgl343-sdl-link-v1.json',dict(schema=1,status='strict_linked_native_component_audit_not_console_candidate' if not r['exitCode'] else 'native_component_link_blocked',
    outputDirectory=str(out),commands=commands,core=bind(ROOT/'artifacts/lwjgl343-orbis-native-v1.json'),ffi=bind(ROOT/'artifacts/libffi38-orbis-build-v1.json'),
    sdlBuild=bind(ROOT/'artifacts/sdl3-orbis-present-build-v5.json'),publicHeader=bind(proc),generatedSymbolSource=bind(source),
    publicSdlSymbols=len(names),unavailablePublicSdlSymbols=sorted(public-defined),objects=objects,linkCommand=link,
    executable=bind(elf) if not r['exitCode'] else None,packaged=False,java25Integrated=False,consoleExecuted=False,minecraftExecuted=False))
if r['exitCode']:raise SystemExit(1)
