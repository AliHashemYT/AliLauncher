"""Build the actual standalone Java25 JNI/C1 console executable, not Minecraft."""
from common import *
import struct,uuid,importlib.util
verify_sources();out=output('java25-console-smoke');commands=[]
vm=json.loads((ROOT/'artifacts/java25-bootstrap-link-v5.json').read_text(encoding='utf8'));assert vm['status']=='strict_linked'
support=json.loads((ROOT/'artifacts/java25-bootstrap-support-v4.json').read_text(encoding='utf8'))
image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'));runtime=image['runtimeImage'];assert bind(runtime['path'])==runtime
engine=json.loads((ROOT/'artifacts/alilauncher-build-2.31.json').read_text(encoding='utf8'))
def checked(c,label,timeout=240):
    r=run(c,out,label,timeout);commands.append(r)
    if r['exitCode']:raise RuntimeError(r['log']['path'])
    return r
classes=out/'classes';classes.mkdir()
checked([JDK/'javac.exe','--release','25','-d',classes,HERE/'Native25Smoke.java'],'compile-major69-smoke')
data=(classes/'Native25Smoke.class').read_bytes();assert struct.unpack('>H',data[6:8])[0]==69
jar=out/'native25-smoke.jar';checked([JDK/'jar.exe','--create','--file',jar,'-C',classes,'.'],'archive-smoke')
jarBind=bind(jar);identity='alilauncher-java25-'+uuid.uuid4().hex[:16]
(out/'java25_identity.h').write_text('#define ALI25_BUILD_ID "'+identity+'"\n#define ALI25_IMAGE_BYTES '+str(runtime['bytes'])+'ULL\n#define ALI25_IMAGE_SHA "'+runtime['sha256']+'"\n#define ALI25_JAR_BYTES '+str(jarBind['bytes'])+'ULL\n#define ALI25_JAR_SHA "'+jarBind['sha256']+'"\n',encoding='utf8')
base=json.loads((ROOT/'artifacts/java25-orbis-core-v3.json').read_text(encoding='utf8'))
flags=base['updatedPlatformUnits'][0]['command'];flags=flags[:flags.index('-c')]
flags+=['-I',out,'-I',ROOT/'native/libjava','-I',ROOT/'native/minecraft-entry-probe-v2']
flags+=['-I',SOURCE/'src/java.base/share/native/libjava','-I',SOURCE/'src/java.base/unix/native/libjava']
objects=[]
modeObjects={}
for mode,requireC1,modulePath in [('interpreter',0,'/app0/eboot.bin'),('c1',1,'/app0/java25-c1.bin')]:
    obj=out/('java25_main-'+mode+'.o');checked([*flags,'-DALI25_REQUIRE_C1='+str(requireC1),'-DALI25_MODULE_PATH="'+modulePath+'"',
        '-c',HERE/'java25_main.cpp','-o',obj],'java25_main-'+mode);modeObjects[mode]=bind(obj)
for source in [HERE/'java25_compilation.cpp',HERE/'java25_fault.cpp',HERE/'java25_console_output.cpp']:
    obj=out/(source.stem+'.o');checked([*flags,'-c',source,'-o',obj],source.stem);objects.append(bind(obj))
# Low-frequency before/after startup markers in genuine Threads::create_vm.
# No init call is removed, bypassed or declared successful by this overlay.
row=next(x for x in base['units'] if Path(x['source']['path']).name=='threads.cpp');text=Path(row['source']['path']).read_text(encoding='utf8')
spec=importlib.util.spec_from_file_location('helpers',ROOT/'native/openjdk/prepare-source.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
original=h.extract_function(text,'jint Threads::create_vm(');function=original
anchors=['VM_Version::early_initialize();','ThreadLocalStorage::init();','ostream_init();','os::init();',
    'Arguments::init_system_properties();','JDK_Version_init();','jint parse_result = Arguments::parse(args);',
    'os::init_before_ergo();','jint ergo_result = Arguments::apply_ergo();','SafepointMechanism::initialize();','vm_init_globals();',
    'main_thread->record_stack_base_and_size();','main_thread->stack_overflow_state()->create_stack_guard_pages();',
    'jint status = init_globals();','WatcherThread::start();','status = init_globals2();',
    'VMThread::create();','initialize_java_lang_classes(main_thread, CHECK_JNI_ERR);','set_init_completed();',
    'LogConfiguration::post_initialize();','Metaspace::post_initialize();','MutexLockerImpl::post_initialize();',
    'Management::record_vm_init_completed();','os::initialize_jdk_signal_support(CHECK_JNI_ERR);','AttachListener::vm_start();',
    'ServiceThread::initialize();','MonitorDeflationThread::initialize();','CompileBroker::compilation_init(CHECK_JNI_ERR);',
    'initialize_jsr292_core_classes(CHECK_JNI_ERR);','call_initPhase2(CHECK_JNI_ERR);','call_initPhase3(CHECK_JNI_ERR);',
    'SystemDictionary::compute_java_loaders(CHECK_JNI_ERR);','Management::initialize(THREAD);','call_postVMInitHook(THREAD);']
traceNames={}
for i,anchor in enumerate(anchors,1):
    # Leading whitespace excludes the local extern declaration of JDK_Version_init.
    needle='  '+anchor;assert function.count(needle)==1,anchor
    function=function.replace(needle,'  ali25_vm_stage('+str(i*2)+'); '+anchor+' ali25_vm_stage('+str(i*2+1)+');',1)
    traceNames[str(i*2)]=anchor+' begin';traceNames[str(i*2+1)]=anchor+' complete'
text='extern "C" void ali25_vm_stage(unsigned);\n'+text.replace(original,function,1)
source=out/'threads.cpp';source.write_text(text,encoding='utf8');obj=out/'threads.o';checked([*flags,'-c',source,'-o',obj],'instrument-real-java25-startup')
replacements={row['object']['path']:bind(obj)}
# Also bound class-loader, code-cache, CPU stubs, heap, continuations,
# interpreter and compiler startup independently for the next hardware run.
init=next(x for x in base['units'] if Path(x['source']['path']).name=='init.cpp')
text=Path(init['source']['path']).read_text(encoding='utf8')
groups={
    'jint init_globals()': ['management_init();','bytecodes_init();','classLoader_init1();','compilationPolicy_init();','codeCache_init();',
        'VM_Version_init();','icache_init2();','initial_stubs_init();','SharedRuntime::generate_initial_stubs();','jint status = universe_init();',
        'continuations_init();','continuation_stubs_init();','interpreter_init_stub();','SharedRuntime::generate_stubs();','SharedRuntime::init_adapter_library();'],
    'jint init_globals2()': ['universe2_init();','javaClasses_init();','interpreter_init_code();','referenceProcessor_init();','jni_handles_init();',
        'vtableStubs_init();','dependencyContext_init();','dependencies_init();','compiler_stubs_init(false /* in_compiler_thread */);',
        'final_stubs_init();','MethodHandles::generate_adapters();']}
phase=200
for signature,anchors in groups.items():
    original=h.extract_function(text,signature);function=original
    for anchor in anchors:
        needle='  '+anchor;assert function.count(needle)==1,anchor
        function=function.replace(needle,'  ali25_vm_stage('+str(phase)+'); '+anchor+' ali25_vm_stage('+str(phase+1)+');',1)
        traceNames[str(phase)]=anchor+' begin';traceNames[str(phase+1)]=anchor+' complete';phase+=2
    text=text.replace(original,function,1)
source=out/'init.cpp';source.write_text('extern "C" void ali25_vm_stage(unsigned);\n'+text,encoding='utf8')
obj=out/'init.o';checked([*flags,'-c',source,'-o',obj],'instrument-real-java25-subsystems');replacements[init['object']['path']]=bind(obj)
signals=next(x for x in base['units'] if Path(x['source']['path']).name=='signals_posix.cpp')
text=Path(signals['source']['path']).read_text(encoding='utf8')
anchor='  // Preserve errno value over signal handler.';assert text.count(anchor)==1
text=text.replace(anchor,'  if (sig==SIGSEGV || sig==SIGBUS || sig==SIGFPE || sig==SIGILL || sig==SIGTRAP)\n'
    '    ali25_observe_fault(1,sig,info,ucVoid,0,abort_if_unrecognized);\n'+anchor,1)
anchor='    VMError::report_and_die(t, sig, pc, info, ucVoid);';assert text.count(anchor)==1
text=text.replace(anchor,'    ali25_observe_fault(2,sig,info,ucVoid,0,abort_if_unrecognized);\n'+anchor,1)
text='#include <stdint.h>\nextern "C" void ali25_observe_fault(unsigned,int,void*,void*,uintptr_t,int);\n'+text
source=out/'signals_posix.cpp';source.write_text(text,encoding='utf8');obj=out/'signals_posix.o'
checked([*flags,'-c',source,'-o',obj],'instrument-unmodified-signal-dispatch-path');replacements[signals['object']['path']]=bind(obj)
# Reconstruct separate archive; do not let a second Threads definition coexist.
members=[replacements.get(x['path'],x) for x in vm['objects']]
assert len(members)==len(vm['objects'])
archive=out/'libhotspot25-instrumented.a';rsp=out/'archive.rsp';rsp.write_text('\n'.join('"'+x['path'].replace('\\','/')+'"' for x in members),encoding='utf8')
checked([LLVM/'llvm-ar.exe','rcs',archive,'@'+str(rsp)],'archive-instrumented-hotspot')
old=next(x['command'] for x in engine['commands'] if '-pie' in x['command']);script=old[old.index('--script')+1]
crt=engine['crtObject'];assert bind(crt['path'])==crt
executables={};modeLinks={}
for mode in ['interpreter','c1']:
 elf=out/('java25-'+mode+'.elf')
 c=[LLVM/'ld.lld.exe','-m','elf_x86_64','-pie','--script',script,'--eh-frame-hdr','--no-rosegment','--no-undefined',
    '--wrap=stat','--wrap=fstat','--wrap=lstat','--wrap=handleWrite','--wrap=abort','--wrap=exit','--wrap=_exit',crt['path'],modeObjects[mode]['path'],*[x['path'] for x in objects],
    '--start-group','--whole-archive',archive,*[a['path'] for a in support['archives']],support['builtinTable']['path'],
    '--no-whole-archive',support['zlib']['path'],SDK/'lib/libclang_rt.builtins-x86_64.a',
    '-L'+str(SDK/'lib'),'-lc++','-lc++abi','-lc','-lkernel','-lm','-lSceSystemService','-lSceSysmodule','--end-group','-o',elf]
 rsp=out/('link-'+mode+'.rsp');rsp.write_text('\n'.join('"'+str(x).replace('\\','/')+'"' for x in c[1:]),encoding='utf8')
 checked([c[0],'@'+str(rsp)],'strict-executable-link-'+mode,600)
 checked([LLVM/'llvm-readelf.exe','--dynamic','--program-headers',elf],'native-ELF-imports-and-layout-'+mode)
 executables[mode]=bind(elf);modeLinks[mode]=list(map(str,c))
report('java25-console-smoke-build-v5.json',dict(schema=1,status='native_Java25_two_process_differential_smoke_built_not_run',outputDirectory=str(out),
    buildId=identity,executable=executables['interpreter'],executables=executables,modeLinks=modeLinks,modeObjects=modeObjects,
    jar=jarBind,javaClassMajor=69,classes=[bind(p) for p in classes.rglob('*.class')],
    image=runtime,imageDirectory=str(Path(image['directory'])/'image'),commands=commands,objects=objects,archive=bind(archive),
    startupTracePhases=traceNames,vmReceipt=bind(ROOT/'artifacts/java25-bootstrap-link-v5.json'),
    sourceTree=[bind(p) for p in sorted(HERE.rglob('*')) if p.is_file() and '__pycache__' not in p.parts],
    gameIncluded=False,java17VmObjectsReused=0,consoleJava25Executed=False,minecraftExecuted=False))
