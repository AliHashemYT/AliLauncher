#include <jni.h>
#include <stdio.h>
#include <errno.h>
#include <stdint.h>
extern "C" int ps4java_zero_fastbits_set_enabled(int);
extern "C" int ps4java_zero_fastbits_get_enabled(void);
extern "C" unsigned long long ps4java_mc_run_id(void);
namespace {
struct State {int started=0,code=ECANCELED,arithmetic=0,results[2]={},checks[2]={},enabled=0,exception=0; jlong raw[2]={},buffer[2]={},checksum[2]={};} state;
bool exception(JNIEnv* env){if(!env->ExceptionCheck())return false;env->ExceptionDescribe();env->ExceptionClear();state.exception=1;return true;}
int measure(JNIEnv* env,void(*stage)(const char*)) {
    ps4java_zero_fastbits_set_enabled(0);
    if(ps4java_zero_fastbits_get_enabled()!=0)return EPROTO;
    char path[288];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v164-%llu-cpu-benchmarks.jsonl",ps4java_mc_run_id());
    jclass capture=env->FindClass("PerformanceBenchmarkCapture");
    if(exception(env)||!capture)return EPROTO;
    jmethodID run=env->GetStaticMethodID(capture,"run","(Ljava/lang/String;)I");
    if(exception(env)||!run)return EPROTO;
    jstring file=env->NewStringUTF(path);
    if(exception(env)||!file)return EPROTO;
    if(stage)stage("CPU Java arithmetic benchmark begin; not a JIT");
    state.arithmetic=env->CallStaticIntMethod(capture,run,file);
    if(exception(env)|| (state.arithmetic!=7 && state.arithmetic!=-1))return EPROTO;
    jclass bits=env->FindClass("org/ps4java/launch/FloatBitsProbe");
    if(exception(env)||!bits)return EPROTO;
    jmethodID bitsRun=env->GetStaticMethodID(bits,"run","()I");if(exception(env)||!bitsRun)return EPROTO;
    jmethodID raw=env->GetStaticMethodID(bits,"lastRawBitRoundtripNs","()J");if(exception(env)||!raw)return EPROTO;
    jmethodID buffer=env->GetStaticMethodID(bits,"lastDirectBufferPutFloatNs","()J");if(exception(env)||!buffer)return EPROTO;
    jmethodID checksum=env->GetStaticMethodID(bits,"lastChecksum","()J");if(exception(env)||!checksum)return EPROTO;
    jmethodID checks=env->GetStaticMethodID(bits,"lastChecks","()I");if(exception(env)||!checks)return EPROTO;
    for(int enabled=0;enabled<2;++enabled){
        ps4java_zero_fastbits_set_enabled(enabled);
        if(ps4java_zero_fastbits_get_enabled()!=enabled)return EPROTO;
        if(stage)stage(enabled?"CPU fast raw-bit leaf benchmark":"CPU original native-FFI raw-bit benchmark");
        state.results[enabled]=env->CallStaticIntMethod(bits,bitsRun);
        if(exception(env))return EPROTO;
        state.raw[enabled]=env->CallStaticLongMethod(bits,raw);if(exception(env))return EPROTO;
        state.buffer[enabled]=env->CallStaticLongMethod(bits,buffer);if(exception(env))return EPROTO;
        state.checksum[enabled]=env->CallStaticLongMethod(bits,checksum);if(exception(env))return EPROTO;
        state.checks[enabled]=env->CallStaticIntMethod(bits,checks);if(exception(env))return EPROTO;
        if(state.results[enabled]!=96||state.checks[enabled]!=96||state.checksum[enabled]!=INT64_C(9516446150656)||state.raw[enabled]<=0||state.buffer[enabled]<=0)return EPROTO;
    }
    FILE* output=fopen(path,"ab");if(!output)return EIO;int code=0;
    for(int i=0;i<2;++i)if(fprintf(output,"FLOAT_BITS_METRIC {\"fastLeaf\":%s,\"result\":%d,\"checks\":%d,\"rawRoundtripNs\":%lld,\"directBufferPutFloatNs\":%lld,\"checksum\":%lld,\"sameVmComparison\":true}\n",i?"true":"false",state.results[i],state.checks[i],(long long)state.raw[i],(long long)state.buffer[i],(long long)state.checksum[i])<0)code=EIO;
    if(fflush(output))code=EIO;if(fclose(output))code=EIO;return code;
}
}
extern "C" int ps4java_performance_benchmarks(JNIEnv* env,void(*stage)(const char*)) {
    if(!env||state.started)return EINVAL;state.started=1;
    if(env->PushLocalFrame(16)<0){exception(env);ps4java_zero_fastbits_set_enabled(0);return state.code=ENOMEM;}
    state.code=measure(env,stage);
    env->PopLocalFrame(nullptr);if(exception(env))state.code=EPROTO;
    if(state.code)ps4java_zero_fastbits_set_enabled(0);
    state.enabled=ps4java_zero_fastbits_get_enabled();if(state.enabled!=(state.code?0:1))state.code=EPROTO;
    if(stage)stage(state.code?"CPU benchmark correctness failed":"CPU benchmark correctness passed; target timings saved");return state.code;
}
extern "C" void ps4java_performance_benchmarks_json(FILE* f){fprintf(f,",\"cpuBenchmarks\":{\"code\":%d,\"arithmeticResult\":%d,\"arithmeticBudgetExceeded\":%s,\"rawBitsChecks\":[%d,%d],\"rawRoundtripNs\":[%lld,%lld],\"directBufferPutFloatNs\":[%lld,%lld],\"checksum\":[%lld,%lld],\"fastLeafEnabled\":%s,\"exceptionObserved\":%s,\"jitEnabled\":false}",state.code,state.arithmetic,state.arithmetic==-1?"true":"false",state.checks[0],state.checks[1],(long long)state.raw[0],(long long)state.raw[1],(long long)state.buffer[0],(long long)state.buffer[1],(long long)state.checksum[0],(long long)state.checksum[1],state.enabled?"true":"false",state.exception?"true":"false");}
