"""Combine verified Java25 C1 and SDL/RADV with genuine LWJGL3.4.3 JNI.

All overlays/archives are private. The 0.06/0.11 executables and stable launcher
are immutable inputs. This is an integration test, not a Minecraft executable.
"""
from common import *
import importlib.util,struct,uuid,shutil,re
verify_sources();out=output('java25-lwjgl343');commands=[]
def receipt(name):return json.loads((ROOT/'artifacts'/name).read_text(encoding='utf8'))
def checked(c,label,timeout=300):
    r=run(c,out,label,timeout);commands.append(r)
    if r['exitCode']:raise RuntimeError(r['log']['path'])
    return r
def once(text,a,b):
    assert text.count(a)==1,a
    return text.replace(a,b,1)
vm=receipt('java25-console-smoke-build-v5.json');support=receipt('java25-bootstrap-support-v4.json')
sdl=receipt('sdl3-orbis-present-build-v5.json');core=receipt('lwjgl343-orbis-native-v1.json')
sdlArchive=receipt('sdl3-orbis-library-v5.json')['archive']
ffi=receipt('libffi38-orbis-build-v1.json');scope=receipt('lwjgl343-sdl-link-v1.json');java=receipt('lwjgl343-java-port-v1.json')
pin=receipt('lwjgl343-source-v1.json');image=receipt('java25-source-image-v12.json')
for row in [vm['archive'],sdl['executable'],sdlArchive,core['archive'],ffi['archive'],image['runtimeImage'],*support['archives'],*scope['objects']]:assert bind(row['path'])==row
jars=[dict(target=Path(x['jar']['path']).name,file=x['jar']) for x in java['jars']]
sdlJar=next(x['local'] for x in pin['javaArtifacts'] if x['coordinate']=='org.lwjgl:lwjgl-sdl:3.4.3')
jars.append(dict(target='lwjgl-sdl-3.4.3.jar',file=sdlJar))
for row in jars:assert bind(row['file']['path'])==row['file']
classes=out/'classes';classes.mkdir()
sources=[HERE/'Native25Smoke.java',HERE/'lwjgl343/Lwjgl343Reference.java',HERE/'lwjgl343/Native25Lwjgl.java']
cp=os.pathsep.join([x['file']['path'] for x in jars]+[java['annotation']['path']])
checked([JDK/'javac.exe','--release','25','-cp',cp,'-d',classes,*sources],'compile-real-Java25-LWJGL-probe')
for p in classes.rglob('*.class'):assert struct.unpack('>H',p.read_bytes()[6:8])[0]==69
jar=out/'native25-smoke.jar';checked([JDK/'jar.exe','--create','--file',jar,'-C',classes,'.'],'archive-major69-probes')
identity='alilauncher-java25-lwjgl-'+uuid.uuid4().hex[:16];runtime=image['runtimeImage'];probe=bind(jar)
text='#define ALI25_BUILD_ID "'+identity+'"\n'
for prefix,row in [('IMAGE',runtime),('JAR',probe),*[(f'LIB{i}',x['file']) for i,x in enumerate(jars)]]:
    text+=f'#define ALI25_{prefix}_BYTES {row["bytes"]}ULL\n#define ALI25_{prefix}_SHA "{row["sha256"]}"\n'
(out/'java25_identity.h').write_text(text,encoding='utf8')
(out/'sdl_probe_identity.h').write_text('#define ALI_SDL_BUILD_ID "'+identity+'"\n',encoding='utf8')
spec=importlib.util.spec_from_file_location('helpers',ROOT/'native/openjdk/prepare-source.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)

# Borrow Java's window; retain genuine Vulkan rendering/ACK and cleanup code.
text=(HERE/'sdl/present_probe.c').read_text(encoding='utf8')
for signature in ['int main(void)','static void finish(void)','static void summary(void)','static void* worker(void* ignored)']:
    body=h.extract_function(text,signature);text=once(text,body,'')
text=once(text,'static int present(void){','static int ali263_present_window(SDL_Window* borrowed_window){')
text=once(text,'SDL_Window* window=NULL;','SDL_Window* window=borrowed_window;')
begin=text.index('    ps4java_gpu_video_reset();SDL_SetMainReady();result.stage=1;')
end=text.index('    Uint32 extension_count=0;',begin)
text=text[:begin]+'''    result.stage=2;result.sdl_version=SDL_GetVersion();
    if(!window||result.sdl_version!=SDL_VERSION)return EINVAL;
    result.window_ok=1;
    if(!SDL_GetWindowSizeInPixels(window,&result.width,&result.height)||result.width!=1280||result.height!=720)return EPROTO;
    ps4java_gpu_trace("LWJGL-owned-SDL-window",result.stage,0);
'''+text[end:]
text=once(text,'    if(window){SDL_StopTextInput(window);SDL_DestroyWindow(window);}if(initialized)SDL_Quit();','    /* Java retains window and SDL ownership. */')
text+='\n'+(HERE/'lwjgl343/sdl_jni_append.c').read_text(encoding='utf8')
helper=out/'java25_sdl_present.c';helper.write_text(text,encoding='utf8')
headers=Path(image['directory'])/'native-headers'
flags=sdl['commands'][0]['command'];flags=flags[:flags.index('-c')]
# Our identity must precede the historical output include directory.
flags[1:1]=['-I',str(out)]
flags+=['-I',str(headers),'-I',str(SOURCE/'src/java.base/share/native/include'),'-I',str(SOURCE/'src/java.base/unix/native/include')]
obj=out/'java25_sdl_present.o';checked([*flags,'-c',helper,'-o',obj],'compile-borrowed-window-native-renderer')
helperObj=bind(obj)

# Recompile only the checked registry constructor with two additional hook names.
row=next(x for x in support['units'] if Path(x['source']['path']).name=='orbis_zero_builtin_java.cpp')
text=Path(row['source']['path']).read_text(encoding='utf8')
text=once(text,'&& strcmp(name, "JNI_OnLoad_nio")','&& strcmp(name, "JNI_OnLoad_nio") && strcmp(name, "JNI_OnLoad_lwjgl") && strcmp(name, "JNI_OnUnload_lwjgl")')
registry=out/'orbis_zero_builtin_java.cpp';registry.write_text(text,encoding='utf8')
flags=row['command'];flags=flags[:flags.index('-c')]
obj=out/'orbis_zero_builtin_java.o';checked([*flags,'-c',registry,'-o',obj],'compile-checked-extended-native-registry')
archive=out/'libjimage25-zip-lwjgl-bootstrap.a';shutil.copyfile(support['archives'][1]['path'],archive)
checked([LLVM/'llvm-ar.exe','r',archive,obj],'replace-only-private-registry-member')
symbols=sorted(set(support['builtinSymbols'])|set(core['symbols'])|{
    'Java_org_lwjgl_system_orbis_OrbisLibrary_nopen','Java_org_lwjgl_system_orbis_OrbisLibrary_nfind','Java_org_lwjgl_system_orbis_OrbisLibrary_nstat',
    'Java_Native25Lwjgl_phase','Java_Native25Lwjgl_prepare','Java_Native25Lwjgl_present','Java_Native25Lwjgl_graphicsCleanupSafe'})
assert len(symbols)<4096 and len(symbols)>2000
table=out/'java25_builtin_table.cpp'
table.write_text('#include "orbis_builtin_java.h"\n'+''.join('extern "C" void ali25_symbol_'+str(i)+'() __asm__("'+s+'");\n' for i,s in enumerate(symbols))+
    'static const Ps4jvmBuiltinSymbol symbols[]={\n'+''.join('{"'+s+'", &ali25_symbol_'+str(i)+'},\n' for i,s in enumerate(symbols))+
    '};\nextern "C" int ps4jvm_register_compiled_java() { return ps4jvm_register_builtin_java(symbols,sizeof(symbols)/sizeof(symbols[0])); }\n',encoding='utf8')
tableObj=out/'java25_builtin_table.o';checked([*flags,'-c',table,'-o',tableObj],'compile-actual-native-symbol-table')

text=(HERE/'java25_main.cpp').read_text(encoding='utf8').replace('0.06','0.12')
text=once(text,'extern "C" int ps4jvm_register_compiled_java();','extern "C" int ps4jvm_register_compiled_java();\nextern "C" unsigned ali263_lwjgl_max_phase(void);')
text=once(text,'extern "C" unsigned ali263_lwjgl_max_phase(void);','''extern "C" unsigned ali263_lwjgl_max_phase(void);
extern "C" void JNICALL Java_Native25Lwjgl_phase(JNIEnv*,jclass,jint);
extern "C" jint JNICALL Java_Native25Lwjgl_prepare(JNIEnv*,jclass);
extern "C" jint JNICALL Java_Native25Lwjgl_present(JNIEnv*,jclass,jlong);
extern "C" jboolean JNICALL Java_Native25Lwjgl_graphicsCleanupSafe(JNIEnv*,jclass);''')
text=once(text,'extern "C" void ps4jvm_zero_runtime_trace(unsigned stage)',
    'extern "C" uint64_t ali25_parent_run_id(void){return runId;}\nextern "C" void ps4jvm_zero_runtime_trace(unsigned stage)')
text=once(text,'bool javaInvoked,javaPassed,vmCreated,vmDestroyed;','bool lwjglInvoked,lwjglPassed,javaInvoked,javaPassed,vmCreated,vmDestroyed;')
text=once(text,r'\"sdlExecuted\":false}',r'\"lwjglInvoked\":%s,\"lwjglPassed\":%s,\"lwjglPhase\":%u,\"sdlInitializationPassed\":%s}')
text=once(text,'gate.canonicalizer_native_succeeded);','gate.canonicalizer_native_succeeded,lwjglInvoked?"true":"false",lwjglPassed?"true":"false",ali263_lwjgl_max_phase(),ali263_lwjgl_max_phase()>=303?"true":"false");')
anchor='    code=ps4jvm_register_compiled_java();'
checks=''.join(f'    code=ps4java_entry_file_hash("/app0/{x["target"]}",ALI25_LIB{i}_BYTES,ALI25_LIB{i}_SHA,&observed);event("hash-LWJGL-library-{i}",code);if(code)goto done;\n' for i,x in enumerate(jars))
text=once(text,anchor,checks+anchor)
classpath=':'.join(['/app0/native25-smoke.jar']+['/app0/'+x['target'] for x in jars])
text=once(text,'-Djava.class.path=/app0/native25-smoke.jar','-Djava.class.path='+classpath)
text=once(text,'"-Dsun.nio.fs.chdirAllowed=true"','"-Dsun.nio.fs.chdirAllowed=true",\n        "--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED","--enable-native-access=ALL-UNNAMED",\n        "-Dorg.lwjgl.system.allocator=system","-Dorg.lwjgl.system.memoryBackend=unsafe"')
text=once(text,'JavaVMOption options[40]','JavaVMOption options[48]')
text=once(text,'    event("DestroyJavaVM-begin",0);','''    if(!code){
        c=env->FindClass("Native25Lwjgl");code=checkException(env,"find-LWJGL-probe-failed");if(!code&&!c)code=EPROTO;
        if(!code){
            // Bootstrap callbacks precede LWJGL's app-classloader library load.
            JNINativeMethod bridge[]={
                {const_cast<char*>("phase"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&Java_Native25Lwjgl_phase)},
                {const_cast<char*>("prepare"),const_cast<char*>("()I"),reinterpret_cast<void*>(&Java_Native25Lwjgl_prepare)},
                {const_cast<char*>("present"),const_cast<char*>("(J)I"),reinterpret_cast<void*>(&Java_Native25Lwjgl_present)},
                {const_cast<char*>("graphicsCleanupSafe"),const_cast<char*>("()Z"),reinterpret_cast<void*>(&Java_Native25Lwjgl_graphicsCleanupSafe)}};
            code=env->RegisterNatives(c,bridge,4);event("register-LWJGL-probe-natives",code);
        }
        if(!code){jmethodID run=env->GetStaticMethodID(c,"run","()J");code=checkException(env,"find-LWJGL-run-failed");if(!code&&!run)code=EPROTO;
            if(!code){lwjglInvoked=true;event("java25-LWJGL-begin",0);jlong value=env->CallStaticLongMethod(c,run);code=checkException(env,"java25-LWJGL-exception");
                if(!code&&value!=0x25343301LL)code=EPROTO;lwjglPassed=!code;event("java25-LWJGL-return",code);}}
    }
    event("DestroyJavaVM-begin",0);''')
main=out/'java25_main.cpp';main.write_text(text,encoding='utf8')
base=receipt('java25-orbis-core-v3.json');flags=base['updatedPlatformUnits'][0]['command'];flags=flags[:flags.index('-c')]
flags[1:1]=['-I',str(out)]
flags+=['-I',str(ROOT/'native/libjava'),'-I',str(ROOT/'native/minecraft-entry-probe-v2'),'-I',str(SOURCE/'src/java.base/share/native/libjava'),'-I',str(SOURCE/'src/java.base/unix/native/libjava')]
mainObj=out/'java25_main.o';checked([*flags,'-DALI25_REQUIRE_C1=1','-DALI25_MODULE_PATH="/app0/eboot.bin"','-c',main,'-o',mainObj],'compile-Java25-C1-LWJGL-bootstrap')

link=vm['modeLinks']['c1'][:]
link[link.index(vm['modeObjects']['c1']['path'])]=str(mainObj)
link[link.index(support['archives'][1]['path'])]=str(archive)
link[link.index(support['builtinTable']['path'])]=str(tableObj)
addedObjects=[helperObj,*scope['objects'],*[x for x in sdl['objects'] if Path(x['path']).name in ['video_trace.c.o','orbis_hid_source.c.o','keyboard_loader.c.o','model.cpp.o']]]
sdllink=sdl['linkCommand']
# Keep actual RADV dispatch retention, submission forwarding, driver and compat
# objects; never duplicate the old main, signal handler or startup CRT.
crt=link[link.index('--wrap=_exit')+1]
extra=[x for x in sdllink if x.startswith(('--undefined=','--wrap='))]
extra += [x for x in sdllink if x.endswith(('.o','.a')) and x!=crt and Path(x).name!='context.cpp.o' and x not in {r['path'] for r in sdl['objects']} and x not in [sdlArchive['path'],str(SDK/'lib/libclang_rt.builtins-x86_64.a')]]
extra += ['-lSceUserService','-lScePad','-lSceKeyboard','-lSceMouse','-lSceGnmDriver','-lSceVideoOut']
link[link.index('--no-whole-archive'):link.index('--no-whole-archive')]=[core['archive']['path'],ffi['archive']['path'],sdlArchive['path'],*[x['path'] for x in addedObjects]]
# RADV's actual C11 thread implementation and libc16 objects must precede the
# SDK libc archive. Otherwise a libc member is pulled before its real provider
# is encountered, causing duplicate definitions. HotSpot already owns the exact
# signal-context function; do not link the identical historical GPU copy twice.
link[link.index('-lc++'):link.index('-lc++')]=extra
elf=out/'java25-lwjgl343.elf';link[link.index('-o')+1]=str(elf)
rsp=out/'link.rsp';rsp.write_text('\n'.join('"'+str(x).replace('\\','/')+'"' for x in link[1:]),encoding='utf8')
checked([link[0],'@'+str(rsp)],'strict-Java25-LWJGL-SDL-RADV-link',600)
checked([LLVM/'llvm-readelf.exe','--dynamic','--program-headers',elf],'actual-imports-and-TLS-layout')
report('java25-lwjgl343-build-v1.json',dict(schema=1,status='native_Java25_C1_LWJGL_SDL_Vulkan_integration_built_not_executed',appVersion='0.12',buildId=identity,
    outputDirectory=str(out),commands=commands,executable=bind(elf),jar=probe,javaClassMajor=69,classes=[bind(p) for p in classes.rglob('*.class')],
    jars=jars,image=runtime,imageDirectory=str(Path(image['directory'])/'image'),sources=[bind(p) for p in [main,helper,registry,table,*sources]],
    objects=[bind(mainObj),helperObj,bind(tableObj)],privateRegistryArchive=bind(archive),builtinSymbols=symbols,linkCommand=link,
    inputs=[bind(ROOT/'artifacts'/n) for n in ['java25-console-smoke-build-v5.json','java25-bootstrap-support-v4.json','sdl3-orbis-present-build-v5.json','lwjgl343-orbis-native-v1.json','libffi38-orbis-build-v1.json','lwjgl343-sdl-link-v1.json','lwjgl343-java-port-v1.json']],
    c1RegressionRetained=True,windowCreatedBy='Java LWJGL SDL3',drawLoopOwner='native helper on borrowed Java-created window',
    javaVulkanInstanceEnumeration=True,javaVulkanDrawLoop=False,minecraftExecuted=False,consoleExecuted=False,stableRuntimeModified=False))
