"""Actual Minecraft26.3 process, using verified Java25/C1/SDL/RADV providers.

AliLauncher — created and maintained by AliHashemYT. This is a PRIVATE local
incremental build, not a reproducibility or physical-menu success claim.
"""
import importlib.util,json,os,re,shutil,sys,uuid,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-game');commands=[];sourceRows=[]
    def read(name):return json.loads((ROOT/'artifacts'/name).read_text(encoding='utf8'))
    def checked(c,label,timeout=300):
        r=run(c,out,label,timeout);commands.append(r)
        if r['exitCode']:raise RuntimeError(r['log']['path'])
        return r
    def once(t,a,b):assert t.count(a)==1,a;return t.replace(a,b,1)
    old=read('java25-lwjgl343-build-v014.json');image=read('java25-game-modules-v2.json');native=read('minecraft263-native-modules-v1.json');management=read('java25-game-management-v1.json');providers=read('minecraft263-providers-v1.json');java=read('minecraft263-java-bindings-v1.json');content=read('minecraft263-content-v1.json')
    channels=read('java25-game-channels-v1.json')
    assert content['assetsFetched'] and image['hostClassesCopied'] is False
    # Actual original bootstrap only, never a copied game class in our JAR.
    classes=out/'classes';javaSources=[HERE/'game/java/LauncherAccount.java',HERE/'game/java/Game263.java',ROOT/'native/launcher-v231/auth/AuthLogGuard.java',ROOT/'native/launcher-v231/services/Json.java']
    checked([JDK/'javac.exe','--release','25','-encoding','UTF-8','-d',classes,*javaSources],'compile-real-game-bootstrap')
    jar=out/'boot.jar';checked([JDK/'jar.exe','--create','--file',jar,'-C',classes,'.'],'archive-original-bootstrap')
    with zipfile.ZipFile(jar) as z:assert not any(n.startswith(('net/minecraft/','com/mojang/')) for n in z.namelist())
    identity='alilauncher-minecraft263-'+uuid.uuid4().hex[:16]
    runtime=image['runtimeImage'];bootstrap=bind(jar)
    packaged=[dict(target='game263/boot.jar',file=bootstrap)]
    derivatives={r['module']:r['jar'] for r in java['jars']}
    for row in java['jars']:packaged.append(dict(target='game263/'+Path(row['jar']['path']).name,file=row['jar']))
    inputs=[dict(target='/app0/jre25/lib/modules',file=runtime),*[dict(target='/app0/'+r['target'],file=r['file']) for r in packaged]]
    cp=['/app0/game263/boot.jar','/data/ps4java/port263/content/versions/26.3/client.jar']
    for row in content['files']:
        if row['kind'] not in ['client','library','asset-index']:continue
        p=Path(row['file']['path']);target='/data/ps4java/port263/content/'+p.relative_to(Path(content['directory'])).as_posix()
        inputs.append(dict(target=target,file=row['file']))
        if row['kind']=='library':
            module=row['coordinate'].split(':')[1]
            cp.append('/app0/game263/'+Path(derivatives[module]['path']).name if row['coordinate'].startswith('org.lwjgl:') and module in derivatives else target)
    for row in inputs:assert bind(row['file']['path'])==row['file']
    header='#define ALI25_BUILD_ID "'+identity+'"\n'
    for prefix,row in [('IMAGE',runtime),('JAR',bootstrap)]:header+=f'#define ALI25_{prefix}_BYTES {row["bytes"]}ULL\n#define ALI25_{prefix}_SHA "{row["sha256"]}"\n'
    header+='struct GameInput{const char*path;unsigned long long bytes;const char*sha;};\nstatic const GameInput game_inputs[]={\n'+''.join('{'+json.dumps(r['target'])+','+str(r['file']['bytes'])+'ULL,"'+r['file']['sha256']+'"},\n' for r in inputs)+'};\n'
    (out/'java25_identity.h').write_text(header,encoding='utf8');(out/'sdl_probe_identity.h').write_text('#define ALI_SDL_BUILD_ID "'+identity+'"\n',encoding='utf8')
    mainOriginal=next(r for r in old['sources'] if Path(r['path']).name=='java25_main.cpp');assert bind(mainOriginal['path'])==mainOriginal
    text=Path(mainOriginal['path']).read_text(encoding='utf8')
    text=text.replace('/app0/native25-smoke.jar','/app0/game263/boot.jar').replace('0.14','0.15')
    text=text.replace('"/data/ps4java/port263/runtime25","AliLauncher"','ali263_game_directory(),"AliLauncher"')
    text=text.replace('#include "jni.h"','#include "jni.h"\n#include "handoff.h"\nextern "C" int ali263_select_transaction();\nextern "C" const char* ali263_game_directory();\nextern "C" int ali263_finish_transaction(int);\nextern "C" [[noreturn]] void ali263_process_exit(int);')
    text=text.replace('Java_Native25Lwjgl_prepare','Java_org_alilauncher_port263_Game263_prepareGraphics').replace('Java_Native25Lwjgl_phase','Java_org_alilauncher_port263_Game263_phase')
    # No standalone regression suites or triangle drawing run before Minecraft.
    start=text.index('    jclass c=env->FindClass("Native25Smoke");');end=text.index('    event("DestroyJavaVM-begin",0);',start)
    text=text[:start]+'''    code=orbiscraft_handoff_register(env);event("register-existing-account-handoff",code);
    if(!code){
        jclass c=env->FindClass("org/alilauncher/port263/Game263");code=checkException(env,"find-real-game-bootstrap-failed");if(!code&&!c)code=EPROTO;
        JNINativeMethod bridge[]={
            {const_cast<char*>("phase"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&Java_org_alilauncher_port263_Game263_phase)},
            {const_cast<char*>("prepareGraphics"),const_cast<char*>("()I"),reinterpret_cast<void*>(&Java_org_alilauncher_port263_Game263_prepareGraphics)}};
        if(!code)code=env->RegisterNatives(c,bridge,2);
        if(!code){jmethodID run=env->GetStaticMethodID(c,"run","(Ljava/lang/String;)V");code=checkException(env,"find-game-run-failed");
            if(!code&&run){jstring directory=env->NewStringUTF(ali263_game_directory());javaInvoked=true;event("actual-Minecraft-bootstrap-begin",0);env->CallStaticVoidMethod(c,run,directory);code=checkException(env,"actual-Minecraft-bootstrap-exception");javaPassed=!code;event("actual-Minecraft-bootstrap-return",code);}}
    }
'''+text[end:]
    # Bound first failure logging to type-only. The Java wrapper emits its full
    # stack while exact-token filters are installed, before native code sees it.
    begin=text.index('int checkException(');end=text.index('void summary(',begin)
    text=text[:begin]+'''int checkException(JNIEnv* env,const char* label){if(!env->ExceptionCheck())return 0;env->ExceptionClear();event(label,EPROTO);return EPROTO;}
'''+text[end:]
    text=re.sub(r'\s*code=ps4java_entry_file_hash\("/app0/[^\n]+event\("hash-LWJGL-library-[^\n]+\n','\n',text)
    anchor='    code=ps4jvm_register_compiled_java();'
    text=once(text,anchor,'    {unsigned index=0;for(const auto& input:game_inputs){code=ps4java_entry_file_hash(input.path,input.bytes,input.sha,&observed);if(code){event("real-game-input-index",int(index));event("real-game-input-hash-failed",code);goto done;}++index;}}\n'+anchor)
    text=text.replace('"-Xms32m","-Xmx64m"','"-Xms256m","-Xmx1536m"').replace('"-XX:MaxMetaspaceSize=128m"','"-XX:MaxMetaspaceSize=192m"').replace('"-XX:CompressedClassSpaceSize=16m"','"-XX:CompressedClassSpaceSize=64m"').replace('"-XX:ActiveProcessorCount=2","-XX:CICompilerCount=1","-XX:CompileThreshold=100","-Xbatch",','"-XX:ActiveProcessorCount=4","-XX:CICompilerCount=2","-XX:CompileThreshold=500",').replace('        "-XX:CompileCommand=dontinline,Native25Smoke::arithmetic",\n','').replace('"-XX:ReservedCodeCacheSize=32m"','"-XX:ReservedCodeCacheSize=96m"')
    text=re.sub(r'"-Djava.class.path=[^"]+"',json.dumps('-Djava.class.path='+':'.join(cp)),text)
    text=text.replace('class+init=info','class+init=warning')
    text=once(text,'    options[count++].optionString=startupLog;','    options[count++].optionString=startupLog;\n    char c1log[450];snprintf(c1log,sizeof(c1log),"-Xlog:jit+compilation=debug:file=%s-c1.log:uptime,level,tags:filecount=1,filesize=256k",prefix);options[count++].optionString=c1log;')
    text=text.replace('\\"minecraftExecuted\\":false','\\"minecraftEntryInvoked\\":%s')
    text=text.replace('gate.canonicalizer_native_succeeded,lwjglInvoked?', 'gate.canonicalizer_native_succeeded,ali263_lwjgl_max_phase()>=405?"true":"false",lwjglInvoked?')
    text=text.replace('\\"javaPassed\\"','\\"mainReturnedNormally\\"')
    text=text.replace('\\"sdlInitializationPassed\\"','\\"graphicsPreparationReturned\\"').replace('ali263_lwjgl_max_phase()>=303?','ali263_lwjgl_max_phase()>=404?')
    text=once(text,'int main(){','int main(int argc,char** argv){')
    text=once(text,'    event("main-entered",systemService);','    code=orbiscraft_handoff_init(argc,const_cast<const char*const*>(argv));event("account-capability-receive",code);if(code)finish();\n    code=ali263_select_transaction();event("experimental-instance-transaction",code);if(code)finish();\n    event("main-entered",systemService);')
    start=text.index('    for(unsigned i=0;i<1800');end=text.index('    r=pthread_join(thread,nullptr);',start)
    text=text[:start]+'''    // Responsive Minecraft has no arbitrary game deadline. A slow startup is
    // reported, not silently killed; the creator can inspect live FTP evidence.
    unsigned heartbeat=0;while(!__atomic_load_n(&completed,__ATOMIC_ACQUIRE)){sceKernelUsleep(1000000);if(++heartbeat%15==0){event("game-process-alive",int(ali263_lwjgl_max_phase()));ali263_game_telemetry();}}
'''+text[end:]
    text=once(text,'    event("shell-exit-request",systemService);','    ali263_process_exit(code);\n    event("shell-exit-request",systemService);')
    text+='\nextern "C" [[noreturn]] void ali263_process_exit(int result){event("actual-process-exit",result);int release=ali263_finish_transaction(result);event("instance-transaction-release",release);if(!release){int c=orbiscraft_handoff_exec();event("return-launcher-loadexec-returned",c);}sceSystemServiceLoadExec("exit",nullptr);for(;;)sceKernelUsleep(100000);}\n'
    text=once(text,'extern "C" unsigned ali263_lwjgl_max_phase(void);','extern "C" unsigned ali263_lwjgl_max_phase(void);\nextern "C" void ali263_game_telemetry(void);')
    # The bounded early logger is retained, with honest current build identity.
    early=(HERE/'v014/early.h').read_text(encoding='utf8').replace('0.14','0.15');(out/'early.h').write_text(early,encoding='utf8')
    text=re.sub(r'#include "[^"]+/v014/early.h"','#include "early.h"',text)
    mainSource=out/'game_main.cpp';mainSource.write_text(text,encoding='utf8')
    flags=read('java25-orbis-core-v3.json')['updatedPlatformUnits'][0]['command'];flags=flags[:flags.index('-c')]
    flags[1:1]=['-I',str(out),'-I',str(ROOT/'native/launcher-v231/auth'),'-I',str(ROOT/'native/launcher-v231/core')]
    flags+=['-I',str(ROOT/'native/libjava'),'-I',str(ROOT/'native/minecraft-entry-probe-v2'),'-I',str(SOURCE/'src/java.base/share/native/libjava'),'-I',str(SOURCE/'src/java.base/unix/native/libjava')]
    objects=[]
    def compile_cpp(p,label,extra=[]):
        obj=out/(label+'.o');checked([*flags,*extra,'-c',p,'-o',obj],'compile-'+label);objects.append(bind(obj));sourceRows.append(bind(p));return obj
    mainObj=compile_cpp(mainSource,'game-main',['-DALI25_REQUIRE_C1=1','-DALI25_MODULE_PATH="/app0/game263.bin"'])
    compile_cpp(HERE/'game/transaction.cpp','transaction')
    # Reuse the proven kernel protocol; no refresh credentials enter this image.
    for p in [ROOT/'native/launcher-v231/auth/handoff.cpp',ROOT/'native/launcher-v231/auth/shared_capability.cpp',ROOT/'native/launcher-v231/core/store.cpp']:compile_cpp(p,p.stem)
    registryOriginal=Path(old['privateRegistryArchive']['path']).parent/'orbis_zero_builtin_java.cpp'
    registry=registryOriginal.read_text(encoding='utf8');needle=' && strcmp(name, "JNI_OnUnload_lwjgl")';assert registry.count(needle)==1
    registry=registry.replace(needle,needle+''.join(' && strcmp(name, "'+n+'")' for n in ['JNI_OnLoad_management','JNI_OnLoad_lwjgl_stb','JNI_OnLoad_lwjgl_vma','JNI_OnLoad_net']))
    registrySource=out/'orbis_zero_builtin_java.cpp';registrySource.write_text(registry,encoding='utf8');registryObj=compile_cpp(registrySource,'orbis_zero_builtin_java')
    registryArchive=out/'libjava25-game-bootstrap.a';shutil.copyfile(old['privateRegistryArchive']['path'],registryArchive);checked([LLVM/'llvm-ar.exe','r',registryArchive,registryObj],'extend-exact-built-in-registry')
    symbols={s for s in old['builtinSymbols'] if not s.startswith('Java_Native25Lwjgl_')}
    for row in native['modules']:symbols.update(row['symbols'])
    symbols.update(management['symbols']);symbols.update(channels['symbols']);assert len(symbols)<4096
    table=out/'builtin-table.cpp';symbols=sorted(symbols)
    table.write_text('#include "orbis_builtin_java.h"\n'+''.join('extern "C" void f'+str(i)+'() __asm__("'+s+'");\n' for i,s in enumerate(symbols))+'static const Ps4jvmBuiltinSymbol symbols[]={\n'+''.join('{"'+s+'",&f'+str(i)+'},\n' for i,s in enumerate(symbols))+'};\nextern "C" int ps4jvm_register_compiled_java(){return ps4jvm_register_builtin_java(symbols,sizeof(symbols)/sizeof(symbols[0]));}\n',encoding='utf8')
    tableObj=compile_cpp(table,'builtin-table')
    # The VM archive contains a dedicated64MiB probe policy member. Replace
    # that member in a private copy; -Xmx alone cannot override its native gate.
    policyObj=compile_cpp(HERE/'game/game_policy.cpp','java25_smoke_policy')
    oldVm=read('java25-console-smoke-build-v5.json')['archive'];assert bind(oldVm['path'])==oldVm
    vmArchive=out/'libhotspot25-game.a';shutil.copyfile(oldVm['path'],vmArchive)
    checked([LLVM/'llvm-ar.exe','r',vmArchive,policyObj],'replace-only-private-game-heap-policy')
    # Keep the native image gate bound to this exact expanded module image.
    # Leaving the old25,419,480-byte pin would reject startup before the JVM.
    bootstrapReceipt=read('java25-bootstrap-link-v5.json')
    primCommand=next(r['command'] for r in bootstrapReceipt['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='java25-hotspot-primitives.cpp')
    originalPrim=Path(primCommand[primCommand.index('-c')+1]);prim=originalPrim.read_text(encoding='utf8')
    prim=once(prim,'pinned_image_bytes = 25419480ULL','pinned_image_bytes = '+str(runtime['bytes'])+'ULL')
    primSource=out/'java25-hotspot-primitives.cpp';primSource.write_text(prim,encoding='utf8');primObj=out/'java25-hotspot-primitives.o'
    c=list(primCommand);c[c.index('-c')+1]=str(primSource);c[c.index('-o')+1]=str(primObj);checked(c,'compile-native-exact-game-image-gate')
    checked([LLVM/'llvm-ar.exe','r',vmArchive,primObj],'replace-only-private-image-gate');sourceRows.append(bind(primSource))
    fault=(HERE/'java25_fault.cpp').read_text(encoding='utf8');fault=fault.replace('extern "C" [[noreturn]] void __real_abort();','extern "C" [[noreturn]] void ali263_process_exit(int);\nextern "C" [[noreturn]] void __real_abort();').replace('__real_exit(code);','ali263_process_exit(code);').replace('__real__exit(code);','ali263_process_exit(code);')
    faultSource=out/'game-fault.cpp';faultSource.write_text(fault,encoding='utf8');faultObj=compile_cpp(faultSource,'game-fault')
    # Observation/preparation only; Java's actual game owns every Vulkan draw.
    prefix=(HERE/'sdl/present_probe.c').read_text(encoding='utf8').split('static void capture_sdl_error(void)')[0]
    observer=(HERE/'v014/observer.c').read_text(encoding='utf8');observer=observer[:observer.index('JNIEXPORT jint JNICALL Java_Native25Lwjgl_waitFrames')]
    observer=observer.replace('Java_Native25Lwjgl_prepare','Java_org_alilauncher_port263_Game263_prepareGraphics').replace('Java_Native25Lwjgl_phase','Java_org_alilauncher_port263_Game263_phase').replace('0.14','0.15')
    observer+='''
void ali263_game_telemetry(void){
    if(!trace)return;Ps4JavaGpuVideoStats v;ps4java_gpu_video_stats(&v);
    pthread_mutex_lock(&log_lock);
    fprintf(trace,"{\\"kind\\":\\"actual-game-video-snapshot\\",\\"elapsedUs\\":%llu,\\"phase\\":%u,\\"submitted\\":%d,\\"acknowledged\\":%d,\\"pending\\":%d,\\"errors\\":%d,\\"lastCode\\":%d,\\"width\\":%d,\\"height\\":%d}\\n",(unsigned long long)(sceKernelGetProcessTime()-start),ali263_lwjgl_max_phase(),v.submitted,v.acknowledged,v.last_pending,v.errors,v.last_code,v.width,v.height);
    fflush(trace);pthread_mutex_unlock(&log_lock);
}
'''
    gfx=out/'game-graphics.c';gfx.write_text(prefix+observer,encoding='utf8')
    sdl=read('sdl3-orbis-present-build-v5.json');cflags=sdl['commands'][0]['command'];cflags=cflags[:cflags.index('-c')];cflags[1:1]=['-I',str(out)];cflags+=['-I',str(SOURCE/'src/java.base/share/native/include'),'-I',str(SOURCE/'src/java.base/unix/native/include')]
    gfxObj=out/'game-graphics.o';checked([*cflags,'-c',gfx,'-o',gfxObj],'compile-real-game-graphics-preparation');sourceRows.append(bind(gfx))
    link=old['linkCommand'][:]
    def replace_file(oldPath,newPath):assert link.count(str(oldPath))==1,str(oldPath);link[link.index(str(oldPath))]=str(newPath)
    replace_file(old['objects'][0]['path'],mainObj);replace_file(old['objects'][1]['path'],gfxObj);replace_file(old['objects'][2]['path'],tableObj);replace_file(old['privateRegistryArchive']['path'],registryArchive)
    replace_file(oldVm['path'],vmArchive)
    inputRevision=read('minecraft263-input-v1.json');originalSDL=read('sdl3-orbis-library-v5.json')['archive']
    assert bind(inputRevision['archive']['path'])==inputRevision['archive']
    replace_file(originalSDL['path'],inputRevision['archive']['path'])
    originalScopes=read('lwjgl343-sdl-link-v1.json')['objects'];oldScope=next(r for r in originalScopes if Path(r['path']).name=='static_modules.o')
    replace_file(oldScope['path'],next(r['path'] for r in providers['objects'] if Path(r['path']).name=='static-modules-game.o'))
    oldFault=next(s for s in link if Path(s).name=='java25_fault.o');replace_file(oldFault,faultObj)
    # These registry/table replacements already appear above; avoid duplicate objects.
    extraObjects=[r['path'] for r in objects if Path(r['path']).name not in ['game-main.o','builtin-table.o','orbis_zero_builtin_java.o','game-fault.o','java25_smoke_policy.o']]
    extraObjects += [r['path'] for r in providers['objects'] if Path(r['path']).name!='static-modules-game.o']
    extraArchives=[r['archive']['path'] for r in native['modules']]+[management['archive']['path'],channels['archive']['path']]+[r['path'] for r in providers['libraries']]
    stable=json.loads(Path('G:/OrbisCraft-Builds/dev234/build-001/build.json').read_text(encoding='utf8'))
    stableLink=next(c['command'] for c in stable['commands'] if '-pie' in c['command']);audio=next(s for s in stableLink if s.endswith('libopenal-cwd.a'));extraArchives.append(audio)
    link[link.index('--no-whole-archive'):link.index('--no-whole-archive')]=extraObjects+extraArchives
    link.insert(link.index('-lc++'),'-lSceAudioOut')
    elf=out/'game263.elf';link[link.index('-o')+1]=str(elf);rsp=out/'link.rsp';rsp.write_text('\n'.join('"'+str(s).replace('\\','/')+'"' for s in link[1:]),encoding='utf8')
    checked([link[0],'@'+str(rsp)],'strict-real-Minecraft26-native-link',600)
    checked([LLVM/'llvm-readelf.exe','--dynamic','--program-headers',elf],'verify-game-imports-TLS')
    result=dict(schema=1,status='actual_game_native_candidate_built_not_PS4_tested',buildId=identity,outputDirectory=str(out),sourceCommit=__import__('subprocess').check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),executable=bind(elf),image=runtime,imageDirectory=image['imageDirectory'],packaged=packaged,preflight=inputs,classpath=cp,mainClass='net.minecraft.client.main.Main',javaFeature=25,heapMiB=1536,gameDataIsolation='Selected26.3 Vanilla instance only; no automatic world opening',accountTransport='Existing short-lived kernel shared capability; refresh tokens never enter game',startupProbeSuites=False,gameplayDeadline=False,objects=objects,sources=sourceRows+[bind(p) for p in javaSources],commands=commands,linkCommand=link,registrationPermissionVerified=False,distributionPermitted=False,physicalPs4Tested=False,titleScreenVerified=False)
    report('minecraft263-game-build-v1.json',result)
if __name__=='__main__':main()
