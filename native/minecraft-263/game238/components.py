"""AliLauncher by AliHashemYT. Genuine OpenGL bootstrap and Java25 mutations.

Use the preserved Mesa function provider for upstream's eager OpenGL probe;
Minecraft's explicitly selected Vulkan renderer remains the gameplay target.
No unsupported symbol, GL context or filesystem operation is fabricated.
"""
import json,os,re,sys,tarfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def prepare():
    out=output('minecraft263-components238');commands=[];sources=[]
    def checked(c,label):
        row=run(c,out,label,300);commands.append(row);assert not row['exitCode'],row['log']['path'];return Path(row['log']['path']).read_text(encoding='utf8')
    read=lambda name:json.loads((ROOT/'artifacts'/name).read_text(encoding='utf8'))
    native=read('lwjgl343-orbis-native-v1.json');config=native['configuration'];assert bind(config['path'])==config
    pin=json.loads((HERE/'lwjgl343-source.lock.json').read_text(encoding='utf8'));src=Path(pin['sourceDirectory']);assert bind(pin['archive']['path'])==pin['archive']
    generated=sorted((src/'modules/lwjgl/opengl/src/generated/c').rglob('*.c'))
    assert len(generated)==194
    # WGL is the Windows desktop context API, never an Orbis capability.
    cfiles=[p for p in generated if p.name!='org_lwjgl_opengl_WGL.c']
    # Verify all compiled upstream C and Java seams against the pinned archive.
    javaPins=[src/'modules/lwjgl/opengl/src/main/java/org/lwjgl/opengl/GL.java',src/'modules/lwjgl/opengl/src/main/c/opengl.h']
    with tarfile.open(pin['archive']['path'],'r:gz') as archive:
        members={m.name.split('/',1)[1]:m for m in archive.getmembers() if m.isfile() and '/' in m.name}
        for p in [*cfiles,*javaPins]:assert p.read_bytes()==archive.extractfile(members[p.relative_to(src).as_posix()]).read(),p
    image=read('java25-source-image-v12.json');headers=Path(image['directory'])/'native-headers'
    flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-ffunction-sections','-fdata-sections','-D__ORBIS__=1','-D_GNU_SOURCE=1','-fshort-wchar','-include',config['path'],'-isysroot',SDK,'-isystem',SDK/'include','-I',headers,'-I',SOURCE/'src/java.base/share/native/include','-I',SOURCE/'src/java.base/unix/native/include','-I',src/'modules/lwjgl/core/src/main/c','-I',src/'modules/lwjgl/opengl/src/main/c']
    objects=[]
    for p in cfiles:
        obj=out/(p.stem+'.o');checked([LLVM/'clang.exe',*flags,'-c',p,'-o',obj],'compile-'+p.stem);objects.append(bind(obj));sources.append(bind(p))
    # Generated OpenGL methods share the already initialized genuine core JNI
    # helper/TLS implementation; this module has no additional upstream state.
    hook=out/'opengl-module.c';hook.write_text('#include <jni.h>\nJNIEXPORT jint JNICALL JNI_OnLoad_lwjgl_opengl(JavaVM* vm,void* ignored){(void)ignored;JNIEnv* env=0;return vm&&(*vm)->GetEnv(vm,(void**)&env,JNI_VERSION_1_8)==JNI_OK&&env?JNI_VERSION_1_8:JNI_ERR;}\n',encoding='utf8')
    obj=out/'opengl-module.o';checked([LLVM/'clang.exe',*flags,'-c',hook,'-o',obj],'compile-OpenGL-module-hook');objects.append(bind(obj));sources.append(bind(hook))
    archive=out/'liblwjgl343-opengl-orbis.a';checked([LLVM/'llvm-ar.exe','rcs',archive,*[p['path'] for p in objects]],'archive-genuine-OpenGL-JNI')
    text=checked([LLVM/'llvm-nm.exe','--defined-only','--extern-only','--format=posix',archive],'enumerate-genuine-OpenGL-JNI')
    symbols=sorted({l.split()[0] for l in text.splitlines() if len(l.split())>=3 and l.split()[1]=='T' and l.split()[0].startswith(('Java_org_lwjgl_opengl_','JNI_OnLoad_lwjgl_opengl'))});assert len(symbols)>2200
    table=out/'opengl-jni-table.cpp';table.write_text('#include <stdint.h>\n#include <string.h>\n'+''.join('extern "C" void f'+str(i)+'() __asm__("'+n+'");\n' for i,n in enumerate(symbols))+'struct Entry{const char*name;void(*p)();};\nstatic const Entry entries[]={\n'+''.join('{"'+n+'",f'+str(i)+'},\n' for i,n in enumerate(symbols))+'};\nextern "C" void* ali238_find_opengl_jni(const char*n){if(!n)return nullptr;size_t l=0,r=sizeof(entries)/sizeof(entries[0]);while(l<r){size_t m=l+(r-l)/2;int c=strcmp(n,entries[m].name);if(!c)return reinterpret_cast<void*>(entries[m].p);if(c<0)r=m;else l=m+1;}return nullptr;}\n',encoding='utf8')
    # Java25 mutation descriptors are checked against its generated header. The
    # established kernel adapter and logic are recompiled, not Java17 VM objects.
    header=(headers/'sun_nio_fs_UnixNativeDispatcher.h').read_text(encoding='utf8');descriptors=dict(re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)',header))
    expected={'mkdir0':'(JI)V','rmdir0':'(J)V','unlink0':'(J)V','rename0':'(JJ)V','chmod0':'(JI)V','lstat0':'(JLsun/nio/fs/UnixFileAttributes;)V'}
    assert {k:descriptors[k] for k in expected}==expected
    game=read('minecraft263-game-build-v1.json');old=next(r for r in game['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name=='transaction.o')
    cppflags=old['command'][:old['command'].index('-c')];cppflags[1:1]=['-I',str(headers),'-I',str(ROOT/'native/nio-mutation-v2')]
    support=[]
    for name,p in [('opengl-jni-table',table),*[("mutation238-"+n,ROOT/'native/nio-mutation-v2'/(n+'.cpp')) for n in ['kernel_api','mutation','mutation_jni']]]:
        obj=out/(name+'.o');checked([*cppflags,'-c',p,'-o',obj],'compile-'+name);support.append(bind(obj));sources.append(bind(p))
    # Real Mesa provider. eglGetProcAddress performs the actual driver lookup;
    # no context/capability/presentation success is synthesized here.
    provider=out/'opengl-provider.c';provider.write_text('#include <stdint.h>\n#include <string.h>\nextern void(*eglGetProcAddress(const char*))(void);\nuintptr_t ali238_gl_symbol(const char*n){if(!n)return 0;if(!strcmp(n,"eglGetProcAddress"))return(uintptr_t)&eglGetProcAddress;return(uintptr_t)eglGetProcAddress(n);}\n',encoding='utf8')
    obj=out/'opengl-provider.o';checked([LLVM/'clang.exe',*flags,'-c',provider,'-o',obj],'compile-real-Mesa-function-provider');support.append(bind(obj));sources.append(bind(provider))
    # Recompile only the actual Java library seams, keeping upstream methods.
    java=read('minecraft263-java-bindings-v1.json');core=next(r['jar'] for r in java['jars'] if r['module']=='lwjgl');assert bind(core['path'])==core
    libSource=Path(next(r['path'] for r in java['sources'] if Path(r['path']).name=='Library.java'));lib=libSource.read_text(encoding='utf8')
    needle='&& !"lwjgl_vma".equals(name))';assert lib.count(needle)==1;lib=lib.replace(needle,'&& !"lwjgl_vma".equals(name) && !"lwjgl_opengl".equals(name))')
    orbisSource=Path(next(r['path'] for r in java['sources'] if Path(r['path']).name=='OrbisLibrary.java'));orbis=orbisSource.read_text(encoding='utf8');needle='        throw new UnsatisfiedLinkError("Unported Orbis native library: "+module+" / "+name);';assert orbis.count(needle)==1
    orbis=orbis.replace(needle,'        if("org.lwjgl.opengl".equals(module)&&("GL".equals(name)||"libGL.so".equals(name)||"libGL.so.1".equals(name)))return new OrbisLibrary("opengl");\n'+needle)
    gl=javaPins[0].read_text(encoding='utf8');needle='        SharedLibrary GL = null;';assert gl.count(needle)==1;gl=gl.replace(needle,'        if(Platform.get()==Platform.ORBIS){create(org.lwjgl.system.orbis.OrbisLibrary.open("org.lwjgl.opengl","GL"));return;}\n'+needle)
    altered=[]
    for name,body in [('Library.java',lib),('OrbisLibrary.java',orbis),('GL.java',gl)]:
        p=out/name;p.write_text(body,encoding='utf8');altered.append(p);sources.append(bind(p))
    content=read('minecraft263-content-v1.json');original=next(r['file'] for r in content['files'] if r.get('coordinate')=='org.lwjgl:lwjgl-opengl:3.4.3');assert bind(original['path'])==original
    annotation=ROOT/'.deps/jspecify-1.0.0.jar';classes=out/'classes'
    checked([JDK/'javac.exe','--release','8','-encoding','UTF-8','-implicit:none','-cp',os.pathsep.join([core['path'],original['path'],str(annotation)]),'-d',classes,*altered],'compile-real-Orbis-OpenGL-Java-seams')
    jars=[]
    for module,base in [('lwjgl',core),('lwjgl-opengl',original)]:
        with zipfile.ZipFile(base['path']) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
        changes=[]
        for p in classes.rglob('*.class'):
            name=p.relative_to(classes).as_posix()
            if name.startswith('org/lwjgl/opengl/') != (module=='lwjgl-opengl'):continue
            entries[name]=p.read_bytes();changes.append(name)
        jar=out/(module+'-orbis-game-3.4.3.jar')
        with zipfile.ZipFile(jar,'x',zipfile.ZIP_DEFLATED) as z:
            for name,data in sorted(entries.items()):
                i=zipfile.ZipInfo(name,(2026,11,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
        jars.append(dict(module=module,jar=bind(jar),upstream=base,changedEntries=changes))
    result=dict(schema=1,status='genuine_OpenGL_and_mutation_components_compiled_not_PS4_verified',outputDirectory=str(out),archive=bind(archive),objects=objects,supportObjects=support,symbols=symbols,mutationSymbols=['Java_sun_nio_fs_UnixNativeDispatcher_'+n for n in sorted(expected)],mutationDescriptors=expected,jars=jars,sources=sources,commands=commands,openglUpstreamCModified=False,java17VmObjectsReused=False,rendererRequested='vulkan',OpenGLContextVerified=False,physicalPS4Tested=False)
    report('minecraft263-components-v238.json',result)
if __name__=='__main__':prepare()
