"""Build genuine LWJGL3.4.3 VMA/STB Orbis modules for the real client.

AliLauncher — created and maintained by AliHashemYT. Allocator state is private
to each module; upstream generated sources and notices remain unchanged.
"""
import json,re,sys,tarfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-native-modules');commands=[];units=[]
    pin=json.loads((HERE/'lwjgl343-source.lock.json').read_text(encoding='utf8'))
    assert bind(pin['archive']['path'])==pin['archive'];src=Path(pin['sourceDirectory'])
    core=json.loads((ROOT/'artifacts/lwjgl343-orbis-native-v1.json').read_text(encoding='utf8'))
    config=core['configuration'];assert bind(config['path'])==config
    image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
    headers=Path(image['directory'])/'native-headers'
    base=['--target=x86_64-pc-freebsd12-elf','-O2','-g','-fno-omit-frame-pointer','-fPIC','-fno-stack-protector','-ffunction-sections','-fdata-sections','-D__ORBIS__=1','-D_GNU_SOURCE=1','-fshort-wchar','-include',config['path'],'-isysroot',SDK,'-isystem',SDK/'include','-I',headers,'-I',SOURCE/'src/java.base/share/native/include','-I',SOURCE/'src/java.base/unix/native/include','-I',src/'modules/lwjgl/core/src/main/c','-I',src/'modules/lwjgl/vulkan/src/main/c']
    results=[]
    with tarfile.open(pin['archive']['path'],'r:gz') as archive:
        members={m.name.split('/',1)[1]:m for m in archive.getmembers() if m.isfile() and '/' in m.name}
        for module in ['vma','stb']:
            folder=src/'modules/lwjgl'/module/'src'
            sources=sorted((folder/'generated/c').glob('*'))
            sources=[p for p in sources if p.suffix in ['.c','.cpp']];assert sources
            for p in [*sources,*[x for x in (folder/'main/c').rglob('*') if x.is_file()]]:
                assert p.read_bytes()==archive.extractfile(members[p.relative_to(src).as_posix()]).read(),p
            aliases=['-Dorg_lwjgl_'+name+'=ali263_'+module+'_'+name for name in ['malloc','calloc','realloc','free','aligned_alloc','aligned_free']]
            objects=[]
            for p in sources:
                obj=out/(module+'-'+p.stem+'.o')
                language=['-std=gnu++17','-nostdinc++','-isystem',SDK/'include/c++/v1'] if p.suffix=='.cpp' else ['-std=gnu11']
                flags=[*base,*language,'-include','string.h','-I',folder/'main/c',*aliases]
                r=run([LLVM/'clang.exe',*flags,'-c',p,'-o',obj],out,module+'-'+p.stem,300);commands.append(r)
                if r['exitCode']:raise RuntimeError(r['log']['path'])
                raw=obj.read_bytes();assert raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==62
                objects.append(bind(obj));units.append(dict(source=bind(p),object=bind(obj)))
            hook=out/(module+'-module.c');hook.write_text('/* AliLauncher built-in library lifecycle; genuine module bindings. */\n#include <jni.h>\nJNIEXPORT jint JNICALL JNI_OnLoad_lwjgl_'+module+'(JavaVM* vm,void* ignored){(void)ignored;JNIEnv* env=0;return vm&&(*vm)->GetEnv(vm,(void**)&env,JNI_VERSION_1_8)==JNI_OK&&env?JNI_VERSION_1_8:JNI_ERR;}\n',encoding='utf8')
            obj=out/(module+'-module.o');r=run([LLVM/'clang.exe',*base,'-std=gnu11','-c',hook,'-o',obj],out,module+'-module',120);commands.append(r);assert not r['exitCode'];objects.append(bind(obj))
            library=out/('liblwjgl343-orbis-'+module+'.a')
            r=run([LLVM/'llvm-ar.exe','rcs',library,*[p['path'] for p in objects]],out,module+'-archive');commands.append(r);assert not r['exitCode']
            r=run([LLVM/'llvm-nm.exe','--defined-only','--extern-only','--format=posix',library],out,module+'-exports');commands.append(r);assert not r['exitCode']
            names=sorted({x.split()[0] for x in Path(r['log']['path']).read_text(encoding='utf8').splitlines() if len(x.split())>=3 and x.split()[1]=='T' and x.split()[0].startswith(('Java_','JNI_OnLoad_'))})
            assert 'JNI_OnLoad_lwjgl_'+module in names and len(names)>20
            results.append(dict(module=module,archive=bind(library),objects=objects,symbols=names,generatedSourcesModified=False,allocatorNamespaced=True))
    report('minecraft263-native-modules-v1.json',dict(schema=1,status='genuine_modules_compiled_not_console_verified',outputDirectory=str(out),sourcePin=bind(HERE/'lwjgl343-source.lock.json'),modules=results,units=units,commands=commands,ps4Executed=False,minecraftExecuted=False))
if __name__=='__main__':main()
