#include <jni.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <string>
#include <vector>
extern "C" int ps4java_c1_validate(JNIEnv*,FILE*);
// This fixture provides synthetic native observations solely to execute the
// exact session's error/cleanup contract. It does not run HotSpot or Java.
static int at,fail_at,pushed,popped,registered,unregistered,phase;
static bool pending,raise_exception;
static int status_at,status_fail,durable_at,durable_fail,bad_checks,bad_result;
static int no_gc,no_calls,thread_count,identity_errors,bad_mask;
static int collection_calls,call_counter;
static std::string corrupt_field;
static std::vector<std::string> fields;
static const char* phases[]={"baseline","numbers","exceptions","objects","gc","threads","benchmark"};
static const int checks[]={288,496,9,258,5,8,5};
static bool step(){assert(!pending);++at;if(at==fail_at){pending=raise_exception;return false;}return true;}
static jboolean JNICALL exception(JNIEnv*){return pending;}
static jint JNICALL push(JNIEnv*,jint n){assert(n==16);if(!step())return JNI_ERR;++pushed;return JNI_OK;}
static jobject JNICALL pop(JNIEnv*,jobject){++popped;return nullptr;}
static jclass JNICALL find(JNIEnv*,const char* n){assert(!strcmp(n,"org/ps4java/perf/C1Validation"));return step()?(jclass)1:nullptr;}
static jint JNICALL reg(JNIEnv*,jclass,const JNINativeMethod* methods,jint n){
 assert(n==7);for(int i=0;i<n;i++)assert(methods[i].fnPtr&&methods[i].name&&methods[i].signature);
 if(!step())return JNI_ERR;++registered;return JNI_OK;
}
static jint JNICALL unreg(JNIEnv*,jclass){++unregistered;return step()?JNI_OK:JNI_ERR;}
static jmethodID JNICALL method(JNIEnv*,jclass,const char* name,const char* descriptor){
 assert(!strcmp(descriptor,"()I"));if(!step())return nullptr;
 for(int i=0;i<7;i++)if(!strcmp(name,phases[i])){phase=i;return (jmethodID)(uintptr_t)(i+1);}assert(false);return nullptr;
}
static jint JNICALL call(JNIEnv*,jclass,jmethodID id,va_list){
 assert((int)(uintptr_t)id==phase+1);if(!step())return -1;
 return phase==bad_result?-7:phase==4?31:1;
}
static jfieldID JNICALL field(JNIEnv*,jclass,const char* name,const char* descriptor){
 assert(!strcmp(descriptor,"I")||!strcmp(descriptor,"J"));if(!step())return nullptr;
 fields.emplace_back(name);return (jfieldID)(uintptr_t)fields.size();
}
static std::string name(jfieldID id){assert((uintptr_t)id>0&&(uintptr_t)id<=fields.size());return fields[(uintptr_t)id-1];}
static jint JNICALL integer(JNIEnv*,jclass,jfieldID id){
 if(!step())return -1;std::string n=name(id);if(n==corrupt_field)return 0;
 if(n=="lastChecks")return phase==bad_checks?checks[phase]-1:checks[phase];
 if(n=="barrierOwnerOld"||n=="barrierValueYoung")return 1;
 assert(false);return -1;
}
static jlong JNICALL lng(JNIEnv*,jclass,jfieldID id){
 if(!step())return -1;std::string n=name(id);if(n==corrupt_field)return -1;
 if(n=="youngBefore")return 4;if(n=="youngAfter")return 5;
 if(n=="fullBefore"||n=="fullAfter")return 2;
 if(n=="pressureBytes")return 131072;
 if(n=="concurrentGcBefore")return 10;if(n=="concurrentGcAfter")return 11;
 if(n=="workerBefore0"||n=="workerBefore1")return 3;
 if(n=="workerAfter0"||n=="workerAfter1")return 7;
 if(n=="compiledNs")return 5000;if(n=="interpretedNs")return 500000;
 if(n=="compiledMinNs")return 900;if(n=="compiledMaxNs")return 1100;
 if(n=="interpretedMinNs")return 90000;if(n=="interpretedMaxNs")return 110000;
 if(n=="benchmarkChecksum")return 531600759969LL;assert(false);return -1;
}
extern "C" int ps4java_c1_method_status(JNIEnv*,jclass,int id){assert(!pending);++status_at;return status_at==status_fail?0:id==15?1:31;}
extern "C" jint JNICALL ps4java_c1_native_status(JNIEnv*,jclass,jint){return 0;}
extern "C" jint JNICALL ps4java_c1_native_transform(JNIEnv*,jclass,jint){return 0;}
extern "C" jlong ps4java_c1_collections(JNIEnv*){assert(!pending);int index=collection_calls++;return index/2*10+((index%2)&&phase!=no_gc?1:0);}
extern "C" jlong JNICALL ps4java_c1_native_collections(JNIEnv*,jclass){return 0;}
extern "C" jlong JNICALL ps4java_c1_native_young_collections(JNIEnv*,jclass){return 0;}
extern "C" jlong JNICALL ps4java_c1_native_full_collections(JNIEnv*,jclass){return 0;}
extern "C" jboolean JNICALL ps4java_c1_native_is_old(JNIEnv*,jclass,jobject){return false;}
extern "C" jboolean JNICALL ps4java_c1_native_is_young(JNIEnv*,jclass,jobject){return false;}
extern "C" unsigned ps4java_c1_before_case_mask(void){return bad_mask?0:32767;}
extern "C" unsigned long long ps4java_c1_native_calls(void){int index=call_counter++;return index/2*1000+((index%2)&&phase!=no_calls?100:0);}
extern "C" unsigned ps4java_c1_native_thread_count(void){return thread_count;}
extern "C" unsigned ps4java_c1_native_errors(void){return identity_errors;}
extern "C" int c1_test_fsync(int){return ++durable_at==durable_fail?-1:0;}
static void reset(){
 at=fail_at=pushed=popped=registered=unregistered=status_at=status_fail=durable_at=durable_fail=collection_calls=call_counter=0;
 phase=-1;bad_checks=bad_result=no_gc=no_calls=-1;thread_count=3;identity_errors=bad_mask=0;
 pending=false;raise_exception=true;fields.clear();corrupt_field.clear();
}
static int execute(JNIEnv* env){FILE* f=tmpfile();assert(f);int code=ps4java_c1_validate(env,f);assert(fclose(f)==0);assert(pushed==popped);if(pending)assert(unregistered==0||at==fail_at);return code;}
int main(){
 JNINativeInterface_ table={};table.ExceptionCheck=exception;table.PushLocalFrame=push;table.PopLocalFrame=pop;table.FindClass=find;table.RegisterNatives=reg;table.UnregisterNatives=unreg;table.GetStaticMethodID=method;table.CallStaticIntMethodV=call;table.GetStaticFieldID=field;table.GetStaticIntField=integer;table.GetStaticLongField=lng;JNIEnv_ env={&table};
 unsigned cases=0;reset();assert(execute(&env)==0);int steps=at,statuses=status_at,flushes=durable_at;assert(registered==1&&unregistered==1);++cases;
 for(int ex=0;ex<2;ex++)for(int i=1;i<=steps;i++){
  reset();raise_exception=ex!=0;fail_at=i;assert(execute(&env)!=0);assert(pending==(ex!=0));++cases;
 }
 for(int i=1;i<=statuses;i++){reset();status_fail=i;assert(execute(&env)!=0&&!pending);++cases;}
 for(int i=1;i<=flushes;i++){reset();durable_fail=i;assert(execute(&env)!=0&&!pending);++cases;}
 for(int i=0;i<7;i++){reset();bad_checks=i;assert(execute(&env)!=0);++cases;reset();bad_result=i;assert(execute(&env)!=0);++cases;}
 for(int i=4;i<=5;i++){reset();no_gc=i;assert(execute(&env)!=0);++cases;}
 for(int i=3;i<=5;i++){reset();no_calls=i;assert(execute(&env)!=0);++cases;}
 for(int i=0;i<3;i++){reset();if(i==0)thread_count=2;else if(i==1)identity_errors=1;else bad_mask=1;assert(execute(&env)!=0);++cases;}
 const char* bad[]={"barrierOwnerOld","barrierValueYoung","youngBefore","youngAfter","fullBefore","fullAfter","pressureBytes","concurrentGcBefore","concurrentGcAfter","workerBefore0","workerBefore1","workerAfter0","workerAfter1","compiledNs","interpretedNs","compiledMinNs","interpretedMinNs","compiledMaxNs","interpretedMaxNs","benchmarkChecksum"};
 for(auto n:bad){reset();corrupt_field=n;assert(execute(&env)!=0);++cases;}
 reset();pending=true;assert(execute(&env)==1&&at==0&&pending);++cases;
 reset();assert(ps4java_c1_validate(nullptr,stdout)==1&&at==0);++cases;
 reset();assert(ps4java_c1_validate(&env,nullptr)==1&&at==0);++cases;
 printf("{\"cases\":%u,\"jniFailureSites\":%d,\"statusFailureSites\":%d,\"durabilityFailureSites\":%d,\"syntheticOnly\":true,\"targetVmExecuted\":false}\n",cases,steps,statuses,flushes);
}
