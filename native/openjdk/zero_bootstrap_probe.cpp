#include "zero_bootstrap_probe.h"
#include "zero_runtime_config.h"
#include "zero_probe_inputs.h"
#include "orbis_builtin_java.h"
#include "orbis_module_bridge.h"
#include "probe_sha256.h"
#include "orbis_semaphore.h"
#include "orbis_clock.hpp"
#include <jni.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>

extern "C" int ps4jvm_register_compiled_java(void);
namespace {
Ps4jvmZeroBootstrapReport* active_report=nullptr;
void (*active_stage)(const char*)=nullptr;
int native_error() {return errno>0?errno:EIO;}
int check_file(const char* path,uint64_t expected,const char* digest,uint64_t* actual,char hex[65],unsigned char* output=nullptr,size_t capacity=0) {
    if(output&&expected>capacity)return EINVAL;
    errno=0;int fd=open(path,O_RDONLY);if(fd<0)return native_error();
    Ps4ProbeSha256 hash;unsigned char buffer[16384];uint64_t count=0;int code=0;
    while(!code) {
        errno=0;ssize_t n=read(fd,buffer,sizeof(buffer));
        if(n<0&&errno==EINTR)continue;
        if(n<0) {code=native_error();break;} if(n==0)break;
        if(static_cast<uint64_t>(n)>expected-count) {code=EPROTO;break;}
        if(output)memcpy(output+count,buffer,n);
        count+=n;hash.update(buffer,n);
    }
    *actual=count;hash.finish(hex);errno=0;if(close(fd)&&!code)code=native_error();
    if(!code&&(count!=expected||strcmp(hex,digest)))code=EPROTO;
    return code;
}
bool exception(JNIEnv* env,Ps4jvmZeroBootstrapReport* report,int stage) {
    if(!env->ExceptionCheck())return false;
    // Stage numbers identify failures without logging account data or exception strings.
    report->exception_stage=stage;env->ExceptionClear();return true;
}
jlong JNICALL native_round_trip(JNIEnv* env,jclass,jint seed,jlong value,jbyteArray payload) {
    if(!active_report||!payload)return 0;
    jsize length=env->GetArrayLength(payload);if(env->ExceptionCheck()||length!=4)return 0;
    jbyte bytes[4]={};env->GetByteArrayRegion(payload,0,4,bytes);if(env->ExceptionCheck())return 0;
    ++active_report->callback_calls;
    jlong result=value^static_cast<jlong>(seed);
    for(unsigned i=0;i<4;++i)result+=static_cast<unsigned char>(bytes[i]);
    return result;
}
jlong JNICALL native_stress_round_trip(JNIEnv* env,jclass,jint worker,jint iteration,jlong value,jbyteArray payload) {
    // Each callback receives its own worker's JNIEnv. Report counters are the
    // only shared native mutation and use atomic operations even if Java's
    // monitor currently serializes the calls.
    Ps4jvmZeroBootstrapReport* report=active_report;
    if(!report)return 0;
    if(worker<0||worker>=4||iteration<0||iteration>=64||!payload) {
        __atomic_fetch_add(&report->stress_callback_errors,1,__ATOMIC_RELAXED);return 0;
    }
    jsize length=env->GetArrayLength(payload);
    if(env->ExceptionCheck()||length!=4) {
        __atomic_fetch_add(&report->stress_callback_errors,1,__ATOMIC_RELAXED);return 0;
    }
    jbyte bytes[4]={};env->GetByteArrayRegion(payload,0,4,bytes);
    if(env->ExceptionCheck()||static_cast<unsigned char>(bytes[0])!=worker||
       static_cast<unsigned char>(bytes[1])!=iteration||bytes[2]!=85||static_cast<unsigned char>(bytes[3])!=170) {
        __atomic_fetch_add(&report->stress_callback_errors,1,__ATOMIC_RELAXED);return 0;
    }
    __atomic_fetch_add(&report->stress_callback_calls,1,__ATOMIC_RELAXED);
    __atomic_fetch_or(&report->stress_callback_thread_mask,1<<worker,__ATOMIC_RELAXED);
    jlong result=value^(static_cast<jlong>(worker+1)<<20)^static_cast<jlong>(iteration);
    for(unsigned i=0;i<4;++i)result+=static_cast<unsigned char>(bytes[i]);
    return result;
}
void mark(const char* name) {if(active_stage)active_stage(name);}
int semaphore_preflight() {
    struct Guarded {uint64_t before;sem_t value;uint64_t after;} semaphore={};
    semaphore.before=UINT64_C(0x91ed71bd0408235a);
    semaphore.after=UINT64_C(0x3c95d1211c9abe26);
    auto intact=[&]() {return semaphore.before==UINT64_C(0x91ed71bd0408235a)&&semaphore.after==UINT64_C(0x3c95d1211c9abe26);};
    int code=0;bool initialized=false;
    auto check=[&](int result) {if(!code&&result)code=native_error();if(!intact())code=EPROTO;};
    mark("Zero native semaphore preflight begin");
    int created=ps4jvm_orbis_sem_init(&semaphore.value,0,0);initialized=created==0;check(created);
    if(!code)mark("Zero native semaphore case 1 create passed");
    if(!code) {
        errno=0;int result=ps4jvm_orbis_sem_trywait(&semaphore.value);
        if(result!=-1||errno!=EAGAIN||!intact())code=EPROTO;
        else mark("Zero native semaphore case 2 empty trywait passed");
    }
    if(!code) {
        check(ps4jvm_orbis_sem_post(&semaphore.value));
        if(!code)check(ps4jvm_orbis_sem_wait(&semaphore.value));
        if(!code)mark("Zero native semaphore case 3 post and wait passed");
    }
    struct timespec deadline={};
    if(!code)check(ps4jvm_clock_gettime(CLOCK_REALTIME,&deadline));
    if(!code) {
        deadline.tv_nsec+=2000000;
        if(deadline.tv_nsec>=1000000000){deadline.tv_nsec-=1000000000;++deadline.tv_sec;}
        errno=0;int result=ps4jvm_orbis_sem_timedwait(&semaphore.value,&deadline);
        if(result!=-1||errno!=ETIMEDOUT||!intact())code=EPROTO;
        else mark("Zero native semaphore case 4 bounded timeout passed");
    }
    if(!code) {
        check(ps4jvm_orbis_sem_post(&semaphore.value));
        if(!code)check(ps4jvm_orbis_sem_timedwait(&semaphore.value,&deadline));
        if(!code)mark("Zero native semaphore case 5 available expired deadline passed");
    }
    if(initialized) {
        int result=ps4jvm_orbis_sem_destroy(&semaphore.value);initialized=false;
        check(result);
        if(!code)mark("Zero native semaphore case 6 destroy passed");
    }
    if(!code) {
        created=ps4jvm_orbis_sem_init(&semaphore.value,0,2);initialized=created==0;check(created);
        if(!code)check(ps4jvm_orbis_sem_wait(&semaphore.value));
        if(!code)check(ps4jvm_orbis_sem_trywait(&semaphore.value));
        if(!code) {
            errno=0;int result=ps4jvm_orbis_sem_trywait(&semaphore.value);
            if(result!=-1||errno!=EAGAIN||!intact())code=EPROTO;
        }
        if(!code)mark("Zero native semaphore case 7 initial count passed");
    }
    if(initialized) {
        check(ps4jvm_orbis_sem_destroy(&semaphore.value));
        if(!code)mark("Zero native semaphore case 8 final destroy passed");
    }
    mark(code?"Zero native semaphore preflight failed":"Zero native semaphore preflight passed");
    return code;
}
}
extern "C" int ps4jvm_zero_bootstrap_probe(Ps4jvmZeroBootstrapReport* r,void (*stage)(const char*)) {
    if(!r)return EINVAL;
    *r={};r->code=r->create_code=r->destroy_code=r->arithmetic_code=r->callback_code=r->thread_code=r->file_code=r->gc_code=r->stress_code=r->zip_code=ENOSYS;
    active_report=r;active_stage=stage;
    mark("Zero source-built image SHA256");
    r->image_code=check_file("/app0/runtime/lib/modules",PS4JAVA_ZERO_IMAGE_BYTES,PS4JAVA_ZERO_IMAGE_SHA256,&r->image_bytes,r->image_sha256);
    if(r->image_code)return r->code=r->image_code;
    mark("Zero probe bytecode SHA256");
    r->jar_code=check_file("/app0/runtime/ps4-java-bootstrap-probe.jar",PS4JAVA_ZERO_JAR_BYTES,PS4JAVA_ZERO_JAR_SHA256,&r->jar_bytes,r->jar_sha256);
    if(r->jar_code)return r->code=r->jar_code;
    unsigned char class_bytes[PS4JAVA_ZERO_CLASS_BYTES];
    mark("Zero direct probe class SHA256");
    r->class_code=check_file("/app0/runtime/Ps4JavaBootstrapProbe.class",PS4JAVA_ZERO_CLASS_BYTES,PS4JAVA_ZERO_CLASS_SHA256,&r->class_bytes,r->class_sha256,class_bytes,sizeof(class_bytes));
    if(r->class_code)return r->code=r->class_code;
    r->builtin_code=ps4jvm_register_compiled_java();if(r->builtin_code)return r->code=r->builtin_code;
    char name[256];int32_t module=-1;uintptr_t base=0;
    r->locate_code=ps4jvm_address_module(reinterpret_cast<void*>(&JNI_CreateJavaVM),name,sizeof(name),&module,&base);
    if(r->locate_code)return r->code=r->locate_code;
    r->module_code=ps4jvm_set_bootstrap_module(module);if(r->module_code)return r->code=r->module_code;
    r->configuration_code=semaphore_preflight();
    if(r->configuration_code)return r->code=r->configuration_code;
    Ps4jvmPropertiesConfig config={"/app0/runtime","/data/ps4java","/data/ps4java","PS4JavaTest","en",nullptr};
    r->configuration_code=ps4jvm_configure_zero_runtime(&config,"/app0/eboot.bin",PS4JAVA_ZERO_IMAGE_BYTES);
    if(r->configuration_code)return r->code=r->configuration_code;
    JavaVMOption options[]={
        {const_cast<char*>("-Xms8m"),nullptr},{const_cast<char*>("-Xmx32m"),nullptr},
        {const_cast<char*>("-XX:MaxRAM=128m"),nullptr},{const_cast<char*>("-XX:+UseSerialGC"),nullptr},
        {const_cast<char*>("-XX:CompressedClassSpaceSize=16m"),nullptr},{const_cast<char*>("-XX:MaxMetaspaceSize=64m"),nullptr},
        {const_cast<char*>("-XX:ThreadPriorityPolicy=0"),nullptr},{const_cast<char*>("-XX:ActiveProcessorCount=1"),nullptr},
        {const_cast<char*>("-XX:-UsePerfData"),nullptr},{const_cast<char*>("-XX:+ReduceSignalUsage"),nullptr},
        {const_cast<char*>("-XX:-UseNUMA"),nullptr},{const_cast<char*>("-XX:-UseNUMAInterleaving"),nullptr},
        {const_cast<char*>("-XX:-UseLargePages"),nullptr},{const_cast<char*>("-XX:-MaxFDLimit"),nullptr},
        {const_cast<char*>("-XX:-PerfAllowAtExitRegistration"),nullptr},{const_cast<char*>("-Xshare:off"),nullptr},
        {const_cast<char*>("-Djava.class.path="),nullptr},
        {const_cast<char*>("-XX:ErrorFile=/data/ps4java/hs_err_zero.log"),nullptr}};
    JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=sizeof(options)/sizeof(options[0]);args.options=options;
    JavaVM* vm=nullptr;JNIEnv* env=nullptr;
    r->attempted=1;mark("Zero JNI_CreateJavaVM begin");
    r->create_code=JNI_CreateJavaVM(&vm,reinterpret_cast<void**>(&env),&args);
    r->create_returned=1;
    r->vm_present=vm!=nullptr;r->env_present=env!=nullptr;mark("Zero JNI_CreateJavaVM returned");
    if(r->create_code!=JNI_OK||!vm||!env)return r->code=r->create_code?r->create_code:EPROTO;
    // Define the exact bytes verified above. First bytecode execution does not
    // depend on the still separate native ZIP/JAR library port.
    mark("Zero define verified Java probe");
    jclass probe=env->DefineClass("Ps4JavaBootstrapProbe",nullptr,reinterpret_cast<const jbyte*>(class_bytes),sizeof(class_bytes));
    if(exception(env,r,1)||!probe)r->code=EPROTO;
    else {
        mark("Zero Java arithmetic");
        jmethodID arithmetic=env->GetStaticMethodID(probe,"runArithmetic","()I");
        if(exception(env,r,2)||!arithmetic)r->arithmetic_code=EPROTO;
        else {
            r->arithmetic_result=env->CallStaticIntMethod(probe,arithmetic);
            r->arithmetic_code=exception(env,r,3)||r->arithmetic_result!=229509137?EPROTO:0;
            if(!r->arithmetic_code)r->java_executed=1;
        }
        if(!r->arithmetic_code) {
            mark("Zero JNI callback registration");
            JNINativeMethod method={const_cast<char*>("nativeRoundTrip"),const_cast<char*>("(IJ[B)J"),reinterpret_cast<void*>(&native_round_trip)};
            int code=env->RegisterNatives(probe,&method,1);
            if(exception(env,r,4)||code!=JNI_OK)r->callback_code=EPROTO;
            else {
                jmethodID callback=env->GetStaticMethodID(probe,"runNativeRoundTrip","()J");
                if(exception(env,r,5)||!callback)r->callback_code=EPROTO;
                else {r->callback_result=env->CallStaticLongMethod(probe,callback);
                    r->callback_code=exception(env,r,6)||r->callback_result!=81985529216487020LL||r->callback_calls!=1?EPROTO:0;}
            }
            if(!r->callback_code) {
                mark("Zero Java thread and allocation");
                jmethodID thread=env->GetStaticMethodID(probe,"runThreadAndGc","()I");
                if(exception(env,r,7)||!thread)r->thread_code=EPROTO;
                else {r->thread_bytes=env->CallStaticIntMethod(probe,thread);r->thread_code=exception(env,r,8)||r->thread_bytes!=524288?EPROTO:0;}
                if(!r->thread_code) {
                    mark("Zero Java file roundtrip");
                    jmethodID file=env->GetStaticMethodID(probe,"runFileRoundTrip","(Ljava/lang/String;)I");
                    if(exception(env,r,9)||!file)r->file_code=EPROTO;
                    else {jstring directory=env->NewStringUTF("/data/ps4java");
                        if(exception(env,r,10)||!directory)r->file_code=EPROTO;
                        else {r->file_bytes=env->CallStaticIntMethod(probe,file,directory);r->file_code=exception(env,r,11)||r->file_bytes!=8?EPROTO:0;env->DeleteLocalRef(directory);}}
                }
                if(!r->file_code) {
                    mark("Zero Java GC collection proof");
                    jmethodID gc=env->GetStaticMethodID(probe,"runGcProof","()I");
                    if(exception(env,r,12)||!gc)r->gc_code=EPROTO;
                    else {
                        r->gc_attempted=1;r->gc_result=env->CallStaticIntMethod(probe,gc);r->gc_returned=1;
                        r->gc_code=exception(env,r,13)||r->gc_result!=7?EPROTO:0;
                        if(!r->gc_code)r->gc_collection_proven=r->gc_reference_dequeued=r->gc_referent_cleared=r->gc_strong_sentinel_preserved=1;
                    }
                }
                if(!r->gc_code) {
                    mark("Zero JNI stress callback registration");
                    JNINativeMethod stress_method={const_cast<char*>("nativeStressRoundTrip"),const_cast<char*>("(IIJ[B)J"),reinterpret_cast<void*>(&native_stress_round_trip)};
                    int stress_registered=env->RegisterNatives(probe,&stress_method,1);
                    if(exception(env,r,14)||stress_registered!=JNI_OK)r->stress_code=EPROTO;
                    else {
                        mark("Zero Java synchronization and JNI stress");
                        jmethodID stress=env->GetStaticMethodID(probe,"runSynchronizationStress","()J");
                        if(exception(env,r,15)||!stress)r->stress_code=EPROTO;
                        else {
                            r->stress_attempted=1;r->stress_result=env->CallStaticLongMethod(probe,stress);r->stress_returned=1;
                            r->stress_code=exception(env,r,16)?EPROTO:0;
                            if(!r->stress_code&&(r->stress_result!=1108823318528LL||
                               __atomic_load_n(&r->stress_callback_calls,__ATOMIC_RELAXED)!=256||
                               __atomic_load_n(&r->stress_callback_thread_mask,__ATOMIC_RELAXED)!=15||
                               __atomic_load_n(&r->stress_callback_errors,__ATOMIC_RELAXED)!=0)) {
                                r->stress_code=EPROTO;r->exception_stage=17;
                            }
                            r->stress_synchronization_proven=!r->stress_code;
                        }
                    }
                }
            }
        }
        if(!r->stress_code) {
            mark("Zero Java libzip compression checks");
            jmethodID zip=env->GetStaticMethodID(probe,"runZipRoundTrip","()I");
            if(exception(env,r,18)||!zip)r->zip_code=EPROTO;
            else {
                r->zip_attempted=1;r->zip_result=env->CallStaticIntMethod(probe,zip);r->zip_returned=1;
                r->zip_code=exception(env,r,19)||r->zip_result!=127?EPROTO:0;
            }
        }
        r->code=r->arithmetic_code?r->arithmetic_code:r->callback_code?r->callback_code:r->thread_code?r->thread_code:r->file_code?r->file_code:r->gc_code?r->gc_code:r->stress_code?r->stress_code:r->zip_code;
        env->DeleteLocalRef(probe);
    }
    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");r->destroy_code=vm->DestroyJavaVM();r->destroy_returned=1;mark("Zero DestroyJavaVM returned");
    if(!r->code&&r->destroy_code!=JNI_OK)r->code=r->destroy_code;
    active_report=nullptr;active_stage=nullptr;return r->code;
}
extern "C" void ps4jvm_zero_runtime_trace(unsigned stage) {
    char message[64];snprintf(message,sizeof(message),"Zero runtime gate %u",stage);mark(message);
}
extern "C" void ps4jvm_zero_vm_trace(unsigned phase) {
    char message[64];snprintf(message,sizeof(message),"Zero VM phase %u",phase);mark(message);
}
extern "C" void ps4jvm_zero_bootstrap_json(FILE* f,const Ps4jvmZeroBootstrapReport* r) {
    Ps4jvmZeroRuntimeReport state={};ps4jvm_get_zero_runtime_report(&state);
    const bool created=r->create_returned&&r->create_code==JNI_OK&&r->vm_present&&r->env_present;
    const bool gc_proven=created&&r->gc_attempted&&r->gc_returned&&!r->gc_code&&r->gc_result==7&&r->gc_collection_proven&&
        r->gc_reference_dequeued&&r->gc_referent_cleared&&r->gc_strong_sentinel_preserved;
    const bool stress_proven=created&&r->stress_attempted&&r->stress_returned&&!r->stress_code&&r->stress_result==1108823318528LL&&
        r->stress_synchronization_proven&&__atomic_load_n(&r->stress_callback_calls,__ATOMIC_RELAXED)==256&&
        __atomic_load_n(&r->stress_callback_thread_mask,__ATOMIC_RELAXED)==15&&__atomic_load_n(&r->stress_callback_errors,__ATOMIC_RELAXED)==0;
    char create_result[32]="null",destroy_result[32]="null";
    const bool zip_proven=created&&r->zip_attempted&&r->zip_returned&&!r->zip_code&&r->zip_result==127;
    if(r->create_returned)snprintf(create_result,sizeof(create_result),"%d",r->create_code);
    if(r->destroy_returned)snprintf(destroy_result,sizeof(destroy_result),"%d",r->destroy_code);
    fprintf(f,",\"jvmZeroBootstrap\":{\"code\":%d,\"imageCode\":%d,\"jarCode\":%d,\"classCode\":%d,\"builtinCode\":%d,\"locateCode\":%d,\"moduleCode\":%d,\"configurationCode\":%d,\"attempted\":%s,\"createReturned\":%s,\"createReturnCode\":%s,\"vmPresent\":%s,\"envPresent\":%s,\"jniVmCreated\":%s,\"javaExecuted\":%s,\"arithmeticCode\":%d,\"arithmeticResult\":%d,\"callbackCode\":%d,\"callbackCalls\":%d,\"callbackResult\":%lld,\"threadCode\":%d,\"allocatedBytes\":%d,\"gcCollectionProven\":%s,\"fileCode\":%d,\"fileBytes\":%d,\"destroyAttempted\":%s,\"destroyReturned\":%s,\"destroyCode\":%s,\"exceptionStage\":%d,\"imageBytes\":%llu,\"jarBytes\":%llu,\"classBytes\":%llu,\"imageSha256\":\"%s\",\"jarSha256\":\"%s\",\"classSha256\":\"%s\",\"probeLoading\":\"JNI_DefineClass\",\"runtimeStage\":%u,\"vmPhase\":%u,\"vmPageBytes\":%llu,\"pollingAllocationBytes\":%llu,\"pollingReservedAddress\":%llu,\"pollingBadProtectCode\":%d,\"pollingGoodProtectCode\":%d,\"mappingCode\":%d,\"signalCode\":%d,\"jumpCode\":%d,\"posixSignalsCode\":%d,\"minimumStackCode\":%d,\"imageMapCode\":%d,\"imageUnmapCode\":%d,\"imageMappedBytes\":%llu",
        r->code,r->image_code,r->jar_code,r->class_code,r->builtin_code,r->locate_code,r->module_code,r->configuration_code,
        r->attempted?"true":"false",r->create_returned?"true":"false",create_result,r->vm_present?"true":"false",r->env_present?"true":"false",
        r->create_returned&&r->create_code==JNI_OK&&r->vm_present&&r->env_present?"true":"false",r->java_executed?"true":"false",
        r->arithmetic_code,r->arithmetic_result,r->callback_code,r->callback_calls,static_cast<long long>(r->callback_result),
        r->thread_code,r->thread_bytes,gc_proven?"true":"false",r->file_code,r->file_bytes,r->destroy_attempted?"true":"false",r->destroy_returned?"true":"false",destroy_result,r->exception_stage,
        static_cast<unsigned long long>(r->image_bytes),static_cast<unsigned long long>(r->jar_bytes),static_cast<unsigned long long>(r->class_bytes),r->image_sha256,r->jar_sha256,r->class_sha256,
        state.stage,state.vm_phase,static_cast<unsigned long long>(state.vm_page_bytes),static_cast<unsigned long long>(state.polling_allocation_bytes),static_cast<unsigned long long>(state.polling_reserved_address),state.polling_bad_protect_code,state.polling_good_protect_code,state.mapping_code,state.signal_code,state.jump_code,state.posix_signals_code,state.minimum_stack_code,
        state.image_map_code,state.image_unmap_code,static_cast<unsigned long long>(state.image_mapped_bytes));
    fprintf(f,",\"gcAttempted\":%s,\"gcReturned\":%s,\"gcCode\":%d,\"gcResult\":%d,\"gcReferenceDequeued\":%s,\"gcReferentCleared\":%s,\"gcStrongSentinelPreserved\":%s,\"stressAttempted\":%s,\"stressReturned\":%s,\"stressCode\":%d,\"stressResult\":%lld,\"stressCallbackCalls\":%d,\"stressCallbackThreadMask\":%d,\"stressCallbackErrors\":%d,\"stressSynchronizationProven\":%s",
        r->gc_attempted?"true":"false",r->gc_returned?"true":"false",r->gc_code,r->gc_result,
        gc_proven?"true":"false",gc_proven?"true":"false",gc_proven?"true":"false",
        r->stress_attempted?"true":"false",r->stress_returned?"true":"false",r->stress_code,static_cast<long long>(r->stress_result),
        __atomic_load_n(&r->stress_callback_calls,__ATOMIC_RELAXED),__atomic_load_n(&r->stress_callback_thread_mask,__ATOMIC_RELAXED),__atomic_load_n(&r->stress_callback_errors,__ATOMIC_RELAXED),
        stress_proven?"true":"false");
    fprintf(f,",\"zipAttempted\":%s,\"zipReturned\":%s,\"zipCode\":%d,\"zipResult\":%d,\"zipCompressionProven\":%s,\"javaJarClasspathVerified\":false,\"javaNioMetadataVerified\":false",
        r->zip_attempted?"true":"false",r->zip_returned?"true":"false",r->zip_code,r->zip_result,zip_proven?"true":"false");
    fprintf(f,",\"canonicalizerResolveCode\":%d,\"canonicalizerNativeErrno\":%d,\"canonicalizerNativeErrnoAvailable\":false,\"canonicalizerModuleId\":%d,\"canonicalizerAdapterCode\":%d,\"canonicalizerNativeCalls\":%u,\"canonicalizerNativeReturned\":%s,\"canonicalizerNativeSucceeded\":%s,\"canonicalizerBackendAddress\":%llu}",
        state.canonicalizer_resolve_code,state.canonicalizer_native_errno,state.canonicalizer_module_id,state.canonicalizer_adapter_code,
        state.canonicalizer_native_calls,state.canonicalizer_native_returned?"true":"false",state.canonicalizer_native_succeeded?"true":"false",
        static_cast<unsigned long long>(state.canonicalizer_backend_address));
}
