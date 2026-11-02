#include <jni.h>
#include <stdio.h>
#include <unistd.h>
#include <stdint.h>
extern "C" int ps4java_c1_method_status(JNIEnv*,jclass,int);
extern "C" jint JNICALL ps4java_c1_native_status(JNIEnv*,jclass,jint);
extern "C" jint JNICALL ps4java_c1_native_transform(JNIEnv*,jclass,jint);
extern "C" jlong ps4java_c1_collections(JNIEnv*);
extern "C" jlong JNICALL ps4java_c1_native_collections(JNIEnv*,jclass);
extern "C" jlong JNICALL ps4java_c1_native_young_collections(JNIEnv*,jclass);
extern "C" jlong JNICALL ps4java_c1_native_full_collections(JNIEnv*,jclass);
extern "C" jboolean JNICALL ps4java_c1_native_is_old(JNIEnv*,jclass,jobject);
extern "C" jboolean JNICALL ps4java_c1_native_is_young(JNIEnv*,jclass,jobject);
extern "C" unsigned ps4java_c1_before_case_mask(void);
extern "C" unsigned long long ps4java_c1_native_calls(void);
extern "C" unsigned ps4java_c1_native_thread_count(void);
extern "C" unsigned ps4java_c1_native_errors(void);

struct Phase {const char* name;int expected,checks,post_checks;int ids[5];unsigned count;};
static const Phase phases[]={
 {"baseline",1,288,144,{0},1},
 {"numbers",1,496,496,{1,2,3,14},4},
 {"exceptions",1,9,9,{4,5,6,7},4},
 {"objects",1,258,258,{8,10},2},
 {"gc",31,5,5,{8,9,10},3},
 {"threads",1,8,8,{0,10,11,12},4},
 {"benchmark",1,5,5,{13,15},2}
};
static int durable(FILE* output){return fflush(output)||fsync(fileno(output));}
static bool read_int(JNIEnv* env,jclass klass,const char* name,jint* value){jfieldID field=env->GetStaticFieldID(klass,name,"I");if(!field||env->ExceptionCheck())return false;*value=env->GetStaticIntField(klass,field);return !env->ExceptionCheck();}
static bool read_long(JNIEnv* env,jclass klass,const char* name,jlong* value){jfieldID field=env->GetStaticFieldID(klass,name,"J");if(!field||env->ExceptionCheck())return false;*value=env->GetStaticLongField(klass,field);return !env->ExceptionCheck();}

extern "C" int ps4java_c1_validate(JNIEnv* env,FILE* output){
 if(!env||!output||env->ExceptionCheck())return 1;
 if(env->PushLocalFrame(16)!=JNI_OK||env->ExceptionCheck())return 2;
 int code=3,registered=0,completed=0;unsigned after_mask=0;const char* failed="registration";
 jclass klass=env->FindClass("org/ps4java/perf/C1Validation");
 if(klass&&!env->ExceptionCheck()){
  JNINativeMethod natives[]={
   {const_cast<char*>("nativeStatus"),const_cast<char*>("(I)I"),reinterpret_cast<void*>(&ps4java_c1_native_status)},
   {const_cast<char*>("nativeTransform"),const_cast<char*>("(I)I"),reinterpret_cast<void*>(&ps4java_c1_native_transform)},
   {const_cast<char*>("nativeCollections"),const_cast<char*>("()J"),reinterpret_cast<void*>(&ps4java_c1_native_collections)},
   {const_cast<char*>("nativeYoungCollections"),const_cast<char*>("()J"),reinterpret_cast<void*>(&ps4java_c1_native_young_collections)},
   {const_cast<char*>("nativeIsOld"),const_cast<char*>("(Ljava/lang/Object;)Z"),reinterpret_cast<void*>(&ps4java_c1_native_is_old)},
   {const_cast<char*>("nativeFullCollections"),const_cast<char*>("()J"),reinterpret_cast<void*>(&ps4java_c1_native_full_collections)},
   {const_cast<char*>("nativeIsYoung"),const_cast<char*>("(Ljava/lang/Object;)Z"),reinterpret_cast<void*>(&ps4java_c1_native_is_young)}
  };
  if(env->RegisterNatives(klass,natives,7)==JNI_OK&&!env->ExceptionCheck()){
   registered=1;code=0;
   for(unsigned index=0;index<7&&!code;index++){
    const Phase& phase=phases[index];failed=phase.name;
    fprintf(output,"{\"probe\":\"C1_expanded_phase\",\"phase\":\"%s\",\"event\":\"begin\",\"index\":%u}\n",phase.name,index);
    if(durable(output)){code=4;break;}
    jlong gc_before=ps4java_c1_collections(env);unsigned long long calls_before=ps4java_c1_native_calls();
    jmethodID method=env->GetStaticMethodID(klass,phase.name,"()I");int result=-1;int statuses[5]={};jint checks=-1;
    if(!method||env->ExceptionCheck())code=5;
    if(!code){result=env->CallStaticIntMethod(klass,method);if(env->ExceptionCheck()||result!=phase.expected)code=6;}
    if(!code&&(!read_int(env,klass,"lastChecks",&checks)||checks!=phase.checks))code=7;
    for(unsigned i=0;i<phase.count&&!code;i++){
     int id=phase.ids[i];statuses[i]=ps4java_c1_method_status(env,klass,id);
     if(env->ExceptionCheck()||statuses[i]!=(id==15?1:31))code=8;
     else if(id<15)after_mask|=1U<<id;
    }
    jlong gc_after=gc_before;unsigned long long calls_after=ps4java_c1_native_calls();
    if(!env->ExceptionCheck())gc_after=ps4java_c1_collections(env);
    if(!code&&((index==4||index==5)&&gc_after<=gc_before))code=9;
    if(!code&&index>=3&&index<=5&&calls_after<=calls_before)code=10;
    if(!code&&index==5&&ps4java_c1_native_thread_count()<3)code=11;
    if(!code&&ps4java_c1_native_errors())code=26;
    fprintf(output,"{\"probe\":\"C1_expanded_phase\",\"phase\":\"%s\",\"event\":\"result\",\"index\":%u,\"code\":%d,\"result\":%d,\"checks\":%d,\"checksAfterCompilation\":%d,\"exception\":%s,\"gcCollectionsBefore\":%lld,\"gcCollectionsAfter\":%lld,\"nativeCallsBefore\":%llu,\"nativeCallsAfter\":%llu,\"nativeThreadCount\":%u,\"methodStatuses\":[",phase.name,index,code,result,checks,phase.post_checks,env->ExceptionCheck()?"true":"false",(long long)gc_before,(long long)gc_after,calls_before,calls_after,ps4java_c1_native_thread_count());
    for(unsigned i=0;i<phase.count;i++)fprintf(output,"%s{\"id\":%d,\"status\":%d}",i?",":"",phase.ids[i],statuses[i]);fprintf(output,"],\"nativeThreadIdentityErrors\":%u}\n",ps4java_c1_native_errors());
    if(durable(output)&&!code)code=12;
    if(!code&&index==4){
     jint old=0,young=0;jlong before=-1,after=-1,full_before=-1,full_after=-1,pressure=-1;
     if(!read_int(env,klass,"barrierOwnerOld",&old)||!read_int(env,klass,"barrierValueYoung",&young)||!read_long(env,klass,"youngBefore",&before)||!read_long(env,klass,"youngAfter",&after)||!read_long(env,klass,"pressureBytes",&pressure))code=13;
     if(!code&&(!read_long(env,klass,"fullBefore",&full_before)||!read_long(env,klass,"fullAfter",&full_after)))code=13;
     if(!code&&(old!=1||young!=1||before<0||after<=before||full_before<0||full_after!=full_before||pressure<=0||pressure>33554432))code=14;
     fprintf(output,"{\"probe\":\"C1_gc_barrier\",\"code\":%d,\"ownerOld\":%d,\"storedValueYoung\":%d,\"youngBefore\":%lld,\"youngAfter\":%lld,\"fullBefore\":%lld,\"fullAfter\":%lld,\"pressureBytes\":%lld}\n",code,old,young,(long long)before,(long long)after,(long long)full_before,(long long)full_after,(long long)pressure);
     if(durable(output)&&!code)code=15;
    }
    if(!code&&index==5){
     const char* fields[]={"concurrentGcBefore","concurrentGcAfter","workerBefore0","workerBefore1","workerAfter0","workerAfter1"};jlong values[6]={};
     for(unsigned i=0;i<6&&!code;i++)if(!read_long(env,klass,fields[i],values+i))code=16;
     if(!code&&(values[0]<0||values[1]<=values[0]||values[2]<=0||values[3]<=0||values[4]<=values[2]||values[5]<=values[3]))code=17;
     fprintf(output,"{\"probe\":\"C1_concurrent_gc\",\"code\":%d,\"gcBefore\":%lld,\"gcAfter\":%lld,\"workerBefore0\":%lld,\"workerBefore1\":%lld,\"workerAfter0\":%lld,\"workerAfter1\":%lld}\n",code,(long long)values[0],(long long)values[1],(long long)values[2],(long long)values[3],(long long)values[4],(long long)values[5]);
     if(durable(output)&&!code)code=18;
    }
    if(!code&&index==6){
     const char* fields[]={"compiledNs","interpretedNs","compiledMinNs","interpretedMinNs","compiledMaxNs","interpretedMaxNs","benchmarkChecksum"};jlong values[7]={};
     for(unsigned i=0;i<7&&!code;i++)if(!read_long(env,klass,fields[i],values+i))code=19;
     if(!code&&(values[0]<=0||values[1]<=0||values[2]<=0||values[3]<=0||values[4]<values[2]||values[5]<values[3]||values[6]!=531600759969LL))code=20;
     fprintf(output,"{\"probe\":\"C1_paired_loop_timing\",\"code\":%d,\"iterations\":65536,\"rounds\":5,\"compiledNs\":%lld,\"interpretedNs\":%lld,\"compiledMinNs\":%lld,\"interpretedMinNs\":%lld,\"compiledMaxNs\":%lld,\"interpretedMaxNs\":%lld,\"checksum\":%lld,\"identicalWorkloadBytecode\":true,\"outerLoopMethodStatus\":31,\"interpretedLoopMethodStatus\":1,\"gameplayImprovementClaimed\":false}\n",code,(long long)values[0],(long long)values[1],(long long)values[2],(long long)values[3],(long long)values[4],(long long)values[5],(long long)values[6]);
     if(durable(output)&&!code)code=21;
    }
    if(!code)completed++;
   }
  }
  if(registered&&!env->ExceptionCheck()&&env->UnregisterNatives(klass)!=JNI_OK&&!code)code=22;
 }
 bool exception=env->ExceptionCheck();if(exception&&!code)code=23;
 unsigned before_mask=ps4java_c1_before_case_mask();if(!code&&(before_mask!=32767||after_mask!=32767||completed!=7||ps4java_c1_native_errors()))code=24;
 fprintf(output,"{\"probe\":\"C1_expanded_summary\",\"code\":%d,\"expectedStages\":7,\"completedStages\":%d,\"expectedMethodCount\":15,\"beforeCaseMethodMask\":%u,\"afterMethodMask\":%u,\"failedStage\":",code,completed,before_mask,after_mask);
 if(code)fprintf(output,"\"%s\"",failed);else fputs("null",output);
 fprintf(output,",\"exception\":%s,\"nativeThreadCount\":%u,\"nativeThreadIdentityErrors\":%u,\"gameplayVerified\":false}\n",exception?"true":"false",ps4java_c1_native_thread_count(),ps4java_c1_native_errors());
 if(durable(output)&&!code)code=25;
 env->PopLocalFrame(nullptr);return code;
}
