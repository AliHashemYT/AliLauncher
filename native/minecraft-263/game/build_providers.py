"""AliLauncher by AliHashemYT: real symbol scopes for game native libraries."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-providers');commands=[];objects=[];libraries=[]
    graphics=json.loads((ROOT/'artifacts/minecraft263-graphics-build-v1.json').read_text(encoding='utf8'))
    pin=json.loads((HERE/'lwjgl343-source.lock.json').read_text(encoding='utf8'));src=Path(pin['sourceDirectory'])
    image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
    flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-isysroot',SDK,'-isystem',SDK/'include','-I',Path(image['directory'])/'native-headers','-I',SOURCE/'src/java.base/share/native/include','-I',SOURCE/'src/java.base/unix/native/include']
    scopes=[]
    for name,component,archiveName,prefix,mod in [('freetype','freetype','libfreetype.a','FT','freetype'),('shaderc','shaderc','libshaderc_combined.a','shaderc_','shaderc'),('spvc','spirv-cross','libspirv-cross-c.a','spvc_','spvc')]:
        row=next(r for r in graphics['components'] if r['name']==component)
        if mod=='spvc':archives=row['archives']
        else:archives=[r for r in row['archives'] if Path(r['path']).name==archiveName]
        assert archives
        names=set()
        for archive in archives:
            assert bind(archive['path'])==archive;libraries.append(archive)
            r=run([LLVM/'llvm-nm.exe','--defined-only','--extern-only','--format=posix',archive['path']],out,mod+'-'+Path(archive['path']).stem+'-exports');commands.append(r);assert not r['exitCode']
            names.update(x.split()[0] for x in Path(r['log']['path']).read_text(encoding='utf8').splitlines() if len(x.split())>=3 and x.split()[1]=='T' and x.split()[0].startswith(prefix))
        java=next((src/'modules/lwjgl'/mod/'src/generated/java').rglob({'freetype':'FreeType.java','shaderc':'Shaderc.java','spvc':'Spvc.java'}[mod])).read_text(encoding='utf8')
        required=set(re.findall(r'apiGetFunctionAddress\([^,]+,\s*"([^"]+)"\)',java))
        assert required and not required-names,(mod,sorted(required-names))
        text='/* AliLauncher real upstream symbol table; no fabricated addresses. */\n#include <stdint.h>\n#include <string.h>\n'
        names=sorted(names)
        for i,n in enumerate(names):text+='extern void f'+str(i)+'(void) __asm__("'+n+'");\n'
        text+='typedef struct{const char* name;void(*p)(void);}Entry;\nstatic const Entry rows[]={\n'+''.join('{"'+n+'",f'+str(i)+'},\n' for i,n in enumerate(names))+'};\n'
        text+='uintptr_t ali263_find_'+mod+'_symbol(const char* n){if(!n)return 0;unsigned l=0,r=sizeof(rows)/sizeof(rows[0]);while(l<r){unsigned m=l+(r-l)/2;int c=strcmp(n,rows[m].name);if(!c)return(uintptr_t)rows[m].p;if(c<0)r=m;else l=m+1;}return 0;}\n'
        source=out/(mod+'-scope.c');source.write_text(text,encoding='utf8');obj=out/(mod+'-scope.o');r=run([LLVM/'clang.exe',*flags,'-c',source,'-o',obj],out,mod+'-compile');commands.append(r);assert not r['exitCode'];objects.append(bind(obj));scopes.append(dict(module=mod,symbols=names,requiredSymbols=len(required)))
    original=(HERE/'lwjgl343/static_modules.c').read_text(encoding='utf8')
    original=original.replace('static const Scope sdl={"SDL3",1},vulkan={"vulkan",2};','static const Scope sdl={"SDL3",1},vulkan={"vulkan",2},openal={"openal",3},freetype={"freetype",4},shaderc={"shaderc",5},spvc={"spirv-cross",6};\nextern void* alcGetProcAddress(void*,const char*);\nextern uintptr_t ali263_find_freetype_symbol(const char*);\nextern uintptr_t ali263_find_shaderc_symbol(const char*);\nextern uintptr_t ali263_find_spvc_symbol(const char*);')
    original=original.replace('!strcmp(s,"vulkan")?&vulkan:NULL;','!strcmp(s,"vulkan")?&vulkan:!strcmp(s,"openal")?&openal:!strcmp(s,"freetype")?&freetype:!strcmp(s,"shaderc")?&shaderc:!strcmp(s,"spirv-cross")?&spvc:NULL;')
    original=original.replace('(scope!=&sdl&&scope!=&vulkan)','(scope!=&sdl&&scope!=&vulkan&&scope!=&openal&&scope!=&freetype&&scope!=&shaderc&&scope!=&spvc)')
    anchor='    else if(!strcmp(s,"vkGetInstanceProcAddr"))address=(uintptr_t)&vkGetInstanceProcAddr;'
    assert original.count(anchor)==1
    original=original.replace(anchor,'    else if(scope==&vulkan&&!strcmp(s,"vkGetInstanceProcAddr"))address=(uintptr_t)&vkGetInstanceProcAddr;\n    else if(scope==&openal)address=(uintptr_t)alcGetProcAddress(NULL,s);\n    else if(scope==&freetype)address=ali263_find_freetype_symbol(s);\n    else if(scope==&shaderc)address=ali263_find_shaderc_symbol(s);\n    else if(scope==&spvc)address=ali263_find_spvc_symbol(s);')
    source=out/'static-modules-game.c';source.write_text(original,encoding='utf8');obj=out/'static-modules-game.o';r=run([LLVM/'clang.exe',*flags,'-c',source,'-o',obj],out,'compile-checked-scopes');commands.append(r);assert not r['exitCode'];objects.append(bind(obj))
    report('minecraft263-providers-v1.json',dict(schema=1,status='all_required_graphics_scope_symbols_present',outputDirectory=str(out),libraries=libraries,objects=objects,scopes=scopes,commands=commands,consoleExecuted=False,gameExecuted=False))
if __name__=='__main__':main()
