"""One additive gameplay candidate: release startup, resource budget and audio."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,shutil,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8/bin';SDK=ROOT/'.deps/openorbis-0.5.4'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.72-v2.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.71-v1.json';base=json.loads(bp.read_text());previous=Path(base['outputDirectory']);out=Path('D:/PS4-Java-Builds/minecraft-c1-1.72')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);build=str(uuid.uuid4());commands=[];objects={};sources=[];replacements={}
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,label,timeout=300):
  c=list(map(str,c));execution=c
  if '-pie'in c:
   args=[s.replace('\\','/')for s in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([s])for s in args)+'\n');assert shlex.split(rsp.read_text())==args;execution=[c[0],'@'+str(rsp)]
  p=subprocess.run(execution,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
 def template(name,report=base):return list(next(c['command']for c in report['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name==name))
 def compile(src,name,cmd):
  c=[s.replace(str(previous),str(out))for s in cmd];c[1:1]=['-I',str(HERE),'-I',str(out),'-I',str(ROOT/'native/openjdk')];c[c.index('-c')+1]=str(src);obj=out/(name+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+name);sources.append(bind(src));objects[name]=bind(obj);return bind(obj)
 def generated(name,text,command):
  p=out/name;p.write_text(text,encoding='utf-8');return compile(p,p.stem,command)
 # Actual original-game bridge. Static providers persist for the complete game.
 java=[]
 audio='''    private static AutoCloseable openAudioProvider(ClassLoader loader)throws ReflectiveOperationException {
        Class<?> alc=Class.forName("org.lwjgl.openal.ALC",true,loader);
        Method current=alc.getMethod("getFunctionProvider");Object provider;
        try {provider=current.invoke(null);}catch(InvocationTargetException unavailable){
            if(!(unavailable.getCause() instanceof IllegalStateException))throw unavailable;
            alc.getMethod("create").invoke(null);provider=current.invoke(null);
        }
        if(!provider.getClass().getName().equals("org.lwjgl.openal.OrbisOpenALLibrary"))throw new IllegalStateException("Unexpected OpenAL provider");
        final Object owned=provider;event("persistent_original_OpenAL_provider_installed",0);
        return ()->{try {if(current.invoke(null)==owned){alc.getMethod("destroy").invoke(null);event("owned_OpenAL_provider_released_after_game",0);}}catch(InvocationTargetException gone){if(!(gone.getCause() instanceof IllegalStateException))throw gone;}};
    }
'''
 for row in base['javaSources']:
  p=Path(row['path']);
  if p.name=='NettyWorldProbe.java':continue
  t=p.read_text()
  if p.name=='RealMinecraftStart.java':
   t=edit(t,'    private static native void checkpoint(int value);','    private static native void checkpoint(int value);\n    private static native int terminationSignal();')
   t=edit(t,'    public static int run(',audio+'    public static int run(')
   t=edit(t,'                Object current = screen.get(client);','                if(!stopRequested&&terminationSignal()==15){stopRequested=true;event("delivered_SIGTERM_cooperative_original_stop_requested",5);stop.invoke(client);}\n                Object current = screen.get(client);')
   a=t.index('            try { CpuScaling.run();');z=t.index('            event(diagnostic?',a)
   t=t[:a]+'            if(Boolean.getBoolean("ps4java.developer")){\n'+t[a:z]+'            } else event("legacy_Java_JNI_crypto_GPU_compatibility_suites_skipped_gameplay_mode",0);\n'+t[z:]
   t=t.replace('"--height", "720"','"--height", System.getProperty("ps4java.height","720")').replace('"--width", "1280"','"--width", System.getProperty("ps4java.width","1280")')
   t=edit(t,'try (AutoCloseable provider = openGlProvider(loader)) {','try (AutoCloseable audioProvider = openAudioProvider(loader); AutoCloseable provider = openGlProvider(loader)) {')
  path=out/p.name;path.write_text(t);java.append(path)
 classes=out/'classes';image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.management','-XDstringConcat=inline','-d',classes,*java],'compile-gameplay-bridge')
 jar=out/'ps4-real-minecraft-launch.jar';run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-gameplay-bridge');bridge=bind(jar)
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','identity.h','minecraft_inputs.h'):
  t=(previous/name).read_text().replace(base['buildId'],build)
  if name=='minecraft_inputs.h':t=edit(t,str(base['observerJar']['bytes'])+'ULL',str(bridge['bytes'])+'ULL');t=edit(t,base['observerJar']['sha256'],bridge['sha256'])
  (out/name).write_text(t)
 # Native admission and observability, no scheduler pinning or success stubs.
 for name in ['runtime_v2.c','thread_budget.c','shutdown.c','budget.cpp']:
  compile(HERE/name,Path(name).stem,template('zero_bootstrap_gpu.cpp'if name.endswith('cpp')else'main.c'))
 vk=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/include');c=template('main.c');c[1:1]=['-I',str(vk)];compile(HERE/'gpu_budget.c','gpu_budget',c)
 perf=(previous/'performance.c').read_text();perf='#include "runtime.h"\n'+perf;perf=perf.replace('affinity.cores<4?affinity.cores:4','affinity.cores<ps4java_runtime_cpu()?affinity.cores:ps4java_runtime_cpu()');generated('performance.c',perf,template('performance.c'));replacements[base['objects']['native_performance']['path']]=objects['performance']['path']
 # Module initialization without synthetic rendering/Java workloads.
 boot=(previous/'zero_bootstrap_gpu.cpp').read_text().replace('v171','v172').replace('1.71','1.72').replace(base['buildId'],build)
 boot='#include "runtime.h"\n#include "native_net.hpp"\nextern "C" int ps4java_select_heap(void);\nextern "C" uint64_t ps4java_selected_heap_bytes(void);\n'+boot
 boot=edit(boot,'    r->configuration_code=semaphore_preflight();','    r->configuration_code=ps4java_developer_mode()?semaphore_preflight():0;')
 boot=edit(boot,'    JavaVMOption options[]={','    if(ps4java_select_heap())return r->code=ENOMEM;\n    char heap_option[64],width_option[64],height_option[64];snprintf(heap_option,sizeof(heap_option),"-Xmx%llum",(unsigned long long)(ps4java_selected_heap_bytes()/1048576));snprintf(width_option,sizeof(width_option),"-Dps4java.width=%d",ps4java_runtime_width());snprintf(height_option,sizeof(height_option),"-Dps4java.height=%d",ps4java_runtime_height());\n    JavaVMOption options[]={\n        {heap_option,nullptr},{width_option,nullptr},{height_option,nullptr},\n        {const_cast<char*>(ps4java_developer_mode()?"-Dps4java.developer=true":"-Dps4java.developer=false"),nullptr},')
 boot=edit(boot,'{const_cast<char*>("-Xbatch"),nullptr},','{const_cast<char*>(ps4java_developer_mode()?"-Xbatch":"-XX:+BackgroundCompilation"),nullptr},\n        {const_cast<char*>("-XX:CICompilerCount=1"),nullptr},')
 boot=boot.replace('"-Xms8m"','"-Xms128m"').replace('"-Xss8m"','"-Xss2m"').replace('{const_cast<char*>("-Xmx1024m"),nullptr},','')
 boot=boot.replace('ps4java_native_performance_enable_thread_detail(1);','ps4java_native_performance_enable_thread_detail(ps4java_developer_mode());\n    ps4java_performance_processor_count();')
 boot=edit(boot,'    r->attempted=1;mark("C1 JNI_CreateJavaVM begin");','    r->attempted=1;ps4java_startup_marker("JNI_CreateJavaVM_begin");mark("C1 JNI_CreateJavaVM begin");')
 boot=edit(boot,'r->env_present=env!=nullptr;mark("C1 JNI_CreateJavaVM returned");','r->env_present=env!=nullptr;ps4java_startup_marker("JNI_CreateJavaVM_returned");mark("C1 JNI_CreateJavaVM returned");')
 a=boot.index('    // Define the exact bytes verified above.');z=boot.index('    if(!r->code){r->code=ps4java_gpu_pre_game_snapshot()',a)
 boot=boot[:a]+'    if(ps4java_developer_mode()){\n'+boot[a:z]+'    } else {\n        Ps4NetSetup net; r->code=ps4java_net_acquire(net,stage);ps4java_net_release(net,stage);\n        if(!r->code)stage("Gameplay mode: legacy suites skipped, network initialized");\n    }\n    int termination_setup=ps4java_shutdown_install();{char m[80];snprintf(m,sizeof(m),"Cooperative SIGTERM handler install code %d",termination_setup);stage(m);}\n    ps4java_startup_marker("essential_initialization_complete");\n'+boot[z:]
 c=template('zero_bootstrap_gpu.cpp');c[1:1]=['-I',str(ROOT/'native/network-prerequisites-v3')];generated('zero_bootstrap_gpu.cpp',boot,c);replacements[base['objects']['zero_bootstrap_gpu.cpp']['path']]=objects['zero_bootstrap_gpu']['path']
 status=(previous/'game_status.cpp').read_text().replace('v171','v172').replace('1.71','1.72').replace(base['buildId'],build);status='#include "runtime.h"\n'+status
 status=edit(status,'  validation_started=1;','  if(!ps4java_developer_mode()){if(stage)stage("Developer C1 suites skipped; actual game metadata registered");return ps4java_c1_game_register(env);}\n  validation_started=1;')
 generated('game_status.cpp',status,template('game_status.cpp'));replacements[base['objects']['game_status.cpp']['path']]=objects['game_status']['path']
 # Same game adapter, with one explicit native query for cooperative termination.
 session=(ROOT/'native/minecraft-interactive-v1/session.cpp').read_text();session='#include "runtime.h"\n'+session
 session=edit(session,'void JNICALL checkpoint(', 'jint JNICALL termination(JNIEnv*,jclass){return ps4java_shutdown_signal();}\nvoid JNICALL checkpoint(')
 session=edit(session,'JNINativeMethod method={const_cast<char*>("checkpoint"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&checkpoint)};\n        int registration=env->RegisterNatives(cls,&method,1);','JNINativeMethod methods[]={{const_cast<char*>("checkpoint"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&checkpoint)},{const_cast<char*>("terminationSignal"),const_cast<char*>("()I"),reinterpret_cast<void*>(&termination)}};\n        int registration=env->RegisterNatives(cls,methods,2);')
 generated('session.cpp',session,template('session.cpp'));replacements[base['objects']['minecraft_session']['path']]=objects['session']['path']
 main=(previous/'main.c').read_text().replace('v171','v172').replace('1.71','1.72').replace(base['buildId'],build);main='#include "runtime.h"\n'+main
 a=main.index('else {worker_code=ps4java_gpu_probe(');z=main.index('        if(!worker_code){worker_code=ps4java_gpu_fault_restore()',a)
 main=main[:a]+'else {if(ps4java_developer_mode()){'+main[a+6:z]+'        }\n'+main[z:]
 main=main.replace('if(!worker_code)worker_code=ps4java_jit_execution_run','if(!worker_code&&ps4java_developer_mode())worker_code=ps4java_jit_execution_run')
 main=edit(main,'    /* Service initialization','    int configuration_code=ps4java_runtime_load();ps4java_startup_marker("main_entered");\n    /* Service initialization')
 main=edit(main,'if(module_code)finish(0,module_code);','if(module_code)finish(0,module_code);if(configuration_code)finish(0,configuration_code);')
 main=edit(main,'    if(setenv("ORBIS_EGL_MODE","1280x720",1)', '    char resolution[40];snprintf(resolution,sizeof(resolution),"%dx%d",ps4java_runtime_width(),ps4java_runtime_height());\n    if(setenv("ALSOFT_DRIVERS","orbis",1)||setenv("ALSOFT_LOGLEVEL","0",1))finish(0,EIO);\n    if(setenv("ORBIS_EGL_MODE",resolution,1)')
 main=main.replace('setenv("ORBIS_TRACE_SUBMITS","1",1)','setenv("ORBIS_TRACE_SUBMITS",ps4java_developer_mode()?"1":"0",1)')
 main=edit(main,'    while(atomic_flag_test_and_set_explicit(&trace_lock,memory_order_acquire))sceKernelUsleep(100);\n    if(trace_file && ps4java_phase_trace_keep(stage))','    if(!ps4java_developer_mode()&&stage&&!strncmp(stage,"C1 VM phase ",12))return;\n    while(atomic_flag_test_and_set_explicit(&trace_lock,memory_order_acquire))sceKernelUsleep(100);\n    if(trace_file && ps4java_phase_trace_keep(stage))')
 main=edit(main,'void ps4java_gpu_trace(const char* op,int stage,int code){','void ps4java_gpu_trace(const char* op,int stage,int code){\n    if(!ps4java_developer_mode()&&ps4java_mc_invoked()&&!code&&op&&!strncmp(op,"java-audio-",11))return;')
 generated('main.c',main,template('main.c'));replacements[base['objects']['main.c']['path']]=objects['main']['path']
 for name in ['fault.c','telemetry.c','codecache.cpp','dispatch.cpp']:
  t=(previous/name).read_text().replace('v171','v172').replace('1.71','1.72').replace(base['buildId'],build)
  if name=='telemetry.c':t='#include <stdio.h>\nextern void ps4java_gpu_audio_json(FILE*);\n'+t;t=t.replace('ps4java_budget_json(file);','ps4java_budget_json(file);ps4java_gpu_audio_json(file);')
  generated(name,t,template(name));replacements[base['objects'][name if name in base['objects']else Path(name).stem]['path']]=objects[Path(name).stem]['path']
 # Increase ONLY the bounded heap policy primitive in a private VM archive.
 primitive=Path(base['primitivesSource']['path']).read_text();primitive='#include "runtime.h"\nextern "C" uint64_t ps4java_selected_heap_bytes(void);\n'+primitive
 primitive=edit(primitive,'const uint64_t probe_heap_bytes = 1024ULL * 1024ULL * 1024ULL;','// Actual selected/admitted size, never inferred from system RAM.\n#define probe_heap_bytes ps4java_selected_heap_bytes()')
 primitive=edit(primitive,'const uint64_t probe_audit_bytes = 128ULL * 1024ULL * 1024ULL;','#define probe_audit_bytes ps4java_runtime_mapping_audit_bytes()')
 primitive=edit(primitive,'const int direct_heap_code = ps4java_game_heap_audit(probe_heap_bytes);','const int direct_heap_code = ps4java_developer_mode()?ps4java_game_heap_audit(probe_heap_bytes):0;')
 core=json.loads((ROOT/'artifacts/hotspot-world-o3-safe-v3.json').read_text())if(ROOT/'artifacts/hotspot-world-o3-safe-v3.json').exists()else None
 # Find the exact original source compile command in the preserved ancestor.
 ancestor=json.loads((ROOT/'artifacts/minecraft-c1-build-1.69-v1.json').read_text());cmd=next(c['command']for c in ancestor['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name=='c1-game-primitives.cpp')
 generated('zero-hotspot-primitives.cpp',primitive,cmd);primitive_object=out/'zero-hotspot-primitives.o';archive=out/'libhotspot-orbis-c1-gameplay.a';shutil.copyfile(base['activeJvmArchive']['path'],archive);run([LLVM/'llvm-ar.exe','r',archive,primitive_object],'replace-bounded-game-heap-policy')
 def entries(a):return subprocess.check_output([LLVM/'llvm-ar.exe','t',a],text=True).splitlines()
 retained=[];changed=[]
 for member in entries(archive):
  before=subprocess.check_output([LLVM/'llvm-ar.exe','p',base['activeJvmArchive']['path'],member]);after=subprocess.check_output([LLVM/'llvm-ar.exe','p',archive,member]);(retained if before==after else changed).append(member)
 assert len(retained)==567 and changed==['zero-hotspot-primitives.o']
 # Expanded direct heap allocator limits remain below the requested 4GiB goal.
 d=(ROOT/'native/minecraft-memory-reuse-v1/direct_heap.cpp').read_text().replace('maximum=1280ULL*1024ULL*1024ULL,budget=1536ULL*1024ULL*1024ULL','maximum=2052ULL*1024ULL*1024ULL,budget=2112ULL*1024ULL*1024ULL')
 o=(ROOT/'native/minecraft-memory-reuse-v1/orbis_heap.cpp').read_text().replace('if(bytes!=1024ULL*1024ULL*1024ULL)','if(bytes!=1024ULL*1024ULL*1024ULL&&bytes!=1536ULL*1024ULL*1024ULL&&bytes!=2048ULL*1024ULL*1024ULL)')
 # Source receipts contain the exact matching compile includes for both objects.
 heap_report=json.loads((ROOT/'artifacts/minecraft-start-session-build-1.57.json').read_text())if(ROOT/'artifacts/minecraft-start-session-build-1.57.json').exists()else None
 cmdmap={}
 for rp in (ROOT/'artifacts').glob('*1.57*.json'):
  rr=json.loads(rp.read_text())
  for c in rr.get('commands',[]):
   cc=c.get('command',[])
   if '-c'in cc and Path(cc[cc.index('-c')+1]).name in ['direct_heap.cpp','orbis_heap.cpp']:cmdmap[Path(cc[cc.index('-c')+1]).name]=cc
 assert len(cmdmap)==2
 generated('direct_heap.cpp',d,cmdmap['direct_heap.cpp']);generated('orbis_heap.cpp',o,cmdmap['orbis_heap.cpp'])
 # Correct attr failure handling in the original BSD lifecycle, retain raw rc.
 threadsrc=ROOT/'build/openjdk-ps4/overlays/orbis_threads.cpp';threads=threadsrc.read_text()
 threads=edit(threads,'  pthread_attr_init(&attr);\n  pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);','  int attr_code=pthread_attr_init(&attr);\n  if(attr_code){log_warning(os,thread)("pthread_attr_init failed raw=%d",attr_code);thread->set_osthread(NULL);delete osthread;return false;}\n  attr_code=pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);\n  if(attr_code){pthread_attr_destroy(&attr);thread->set_osthread(NULL);delete osthread;return false;}')
 threads=edit(threads,'    thread->set_osthread(NULL);\n    delete osthread;\n    return false;\n  }\n\n  ThreadState state;','    pthread_attr_destroy(&attr);\n    thread->set_osthread(NULL);\n    delete osthread;\n    return false;\n  }\n\n  ThreadState state;')
 cr=json.loads((ROOT/'artifacts/hotspot-c1-orbis-core-v5.json').read_text());unit=next(u for u in cr['units']if u['member']=='generated-orbis_threads.o');generated('generated-orbis_threads.cpp',threads,unit['command']);run([LLVM/'llvm-ar.exe','r',archive,out/'generated-orbis_threads.o'],'replace-checked-thread-attrs');changed.append('generated-orbis_threads.o');retained.remove('generated-orbis_threads.o')
 # Public MIT CRT with the independently documented internal pthread-object
 # pool parameter at libc-param offset0x58. It requests headroom; no claimed
 # runtime pool size without observation. Original entry/allocator ABI retained.
 compat=Path('D:/PS4-Java-Builds/gpu-sources/orbis-compat-91732677835cbe35f6da1f35464a2fb0352996db');crt=(compat/'crt/orbis_crt1.c').read_text()
 crt=edit(crt,'    .malloc_replace_for_tls = &sceLibcMallocReplaceForTls,','    .malloc_replace_for_tls = &sceLibcMallocReplaceForTls,\n    .unknown_40 = {0,0,0,&ps4java_kernel_internal_memory_bytes},')
 crt=edit(crt,'static ORBIS_RELRO("_sceLibcParam")','static const uint64_t ps4java_kernel_internal_memory_bytes=4ULL*1024ULL*1024ULL;\nstatic ORBIS_RELRO("_sceLibcParam")')
 cp=out/'orbis_crt1.c';cp.write_text(crt);cc=[LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-ffunction-sections','-I',compat/'crt','-isysroot',SDK,'-isystem',SDK/'include','-c',cp,'-o',out/'orbis_crt1.o'];run(cc,'compile-public-crt-pthread-pool');sources+=[bind(cp),bind(compat/'crt/orbis_sce_params.h')]
 link=list(next(c['command']for c in base['commands']if '-pie'in c['command']))
 replacements.update({base['activeJvmArchive']['path']:str(archive),base['objects']['budget']['path']:objects['budget']['path']})
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 for name in ['direct_heap.o','orbis_heap.o']:
  old=next(x for x in link if x.endswith(name));link[link.index(old)]=str(out/name)
 oldcrt=next(x for x in link if x.endswith('/crt/crt1.o')or x.endswith('\\crt\\crt1.o'));link[link.index(oldcrt)]=str(out/'orbis_crt1.o')
 link[link.index(str(archive)):link.index(str(archive))]=[objects[n]['path']for n in ['runtime_v2','thread_budget','shutdown','gpu_budget']]
 link += ['--wrap='+n for n in ['pthread_create','pthread_attr_init','pthread_attr_destroy','pthread_mutex_init','pthread_mutex_destroy','pthread_cond_init','pthread_cond_destroy','radv_AllocateMemory','radv_FreeMemory','vk_common_WaitForFences','vk_common_QueueSubmit2','radv_CreateGraphicsPipelines']]
 link=[s for s in link if not s.startswith('--Map=')];elf=out/'minecraft-c1.elf';link[link.index('-o')+1]=str(elf);link+=['--Map='+str(out/'link.map')];run(link,'strict-gameplay-resource-audio-link',600)
 payloads=dict(base['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=bridge
 result=dict(base);result.update(schema=1,status='normal_gameplay_startup_resource_and_audio_candidate_console_pending',appVersion='1.72',buildId=build,outputDirectory=str(out),executable=bind(elf),objects=objects,activeJvmArchive=bind(archive),primitivesSource=bind(out/'zero-hotspot-primitives.cpp'),baseline=bind(bp),minecraftLaunchPayloads=payloads,observerJar=bridge,javaSources=[bind(p)for p in java],metadataSource=bind(out/'game_status.cpp'),metadataObject=objects['game_status'],sources=sources+[bind(__file__),bind(HERE/'runtime.h'),bind(HERE/'orbiscraft-1.72.ini')],commands=commands,linkMap=bind(out/'link.map'),retainedMembersByteIdentical=retained,changedArchiveMembers=changed,archiveMemberCount=568,heapChoicesMiB=[1024,1536,2048],defaultHeapMiB=1536,heapIncreaseIsUnverifiedExperiment=True,heap4GiBEnabled=False,javaThreadStackMiB=2,processorChoices=[3,4,5,6],cpuAffinityChanged=False,defaultProcessorExperiment=4,defaultMode='gameplay',heavyProbesDefault=False,backgroundCompilationDefault=True,compilerThreads=1,normalGameplayTimer=False,originalSignedJarModified=False,consoleTested=False,playableWorldVerifiedInThisCandidate=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),buildId=build,elf=str(elf))))
if __name__=='__main__':main()
