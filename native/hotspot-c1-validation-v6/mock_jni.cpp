#include <jni.h>
#include <cassert>
#include <cstdio>
#include <cstring>
extern "C" int ps4java_c1_validate(JNIEnv*,FILE*);
extern "C" jint JNICALL ps4java_c1_kernel_status(JNIEnv*,jclass){return 0;} // Not invoked: this models JNI failures only.
static int at,fail,pushed,popped,unregistered;static bool pending,bad_status,bad_result;
static bool step(){assert(!pending);++at;if(at==fail){pending=true;return false;}return true;}
static jboolean JNICALL exception(JNIEnv*){return pending;}
static jint JNICALL push(JNIEnv*,jint){if(!step())return -1;++pushed;return 0;}
static jobject JNICALL pop(JNIEnv*,jobject){++popped;return nullptr;}
static jclass JNICALL find(JNIEnv*,const char*){return step()?(jclass)1:nullptr;}
static jint JNICALL reg(JNIEnv*,jclass,const JNINativeMethod* m,jint n){assert(n==1&&!strcmp(m[0].signature,"()I"));return step()?JNI_OK:-1;}
static jint JNICALL unreg(JNIEnv*,jclass){++unregistered;return step()?JNI_OK:-1;}
static jmethodID JNICALL method(JNIEnv*,jclass,const char* name,const char*){assert(!strcmp(name,"run"));return step()?(jmethodID)1:nullptr;}
static jint JNICALL call(JNIEnv*,jclass,jmethodID,va_list){return step()?(bad_result?3:7):0;}
static jfieldID JNICALL field(JNIEnv*,jclass,const char* name,const char*){
 if(!step())return nullptr;
 return (jfieldID)(uintptr_t)(!strcmp(name,"lastElapsedNs")?1:!strcmp(name,"lastChecksum")?2:!strcmp(name,"lastChecks")?3:4);
}
static jlong JNICALL lng(JNIEnv*,jclass,jfieldID id){return step()?((uintptr_t)id==1?1000:-42015391744LL):0;}
static jint JNICALL integer(JNIEnv*,jclass,jfieldID id){return step()?((uintptr_t)id==3?144:(bad_status?30:31)):0;}
int main(){
 JNINativeInterface_ table={};table.ExceptionCheck=exception;table.PushLocalFrame=push;table.PopLocalFrame=pop;table.FindClass=find;table.RegisterNatives=reg;table.UnregisterNatives=unreg;table.GetStaticMethodID=method;table.CallStaticIntMethodV=call;table.GetStaticFieldID=field;table.GetStaticLongField=lng;table.GetStaticIntField=integer;JNIEnv_ env={&table};unsigned cases=0;
 for(int i=0;i<=14;++i){at=0;fail=i;pushed=popped=unregistered=0;pending=false;bad_status=bad_result=false;FILE* f=tmpfile();assert(f);int code=ps4java_c1_validate(&env,f);fclose(f);assert((i==0)==(code==0));assert(pushed==popped);assert(pending==(i!=0));++cases;}
 for(int i=0;i<2;++i){at=0;fail=0;pushed=popped=unregistered=0;pending=false;bad_status=i==0;bad_result=i==1;FILE* f=tmpfile();assert(ps4java_c1_validate(&env,f)!=0);fclose(f);assert(pushed==popped&&!pending&&unregistered==1);++cases;}
 pending=true;at=pushed=popped=0;FILE* f=tmpfile();assert(ps4java_c1_validate(&env,f)==1&&pending&&at==0&&pushed==popped);fclose(f);++cases;
 assert(ps4java_c1_validate(nullptr,stdout)==1);++cases;
 printf("C1_JNI_ERROR_CASES %u\n",cases);
}
