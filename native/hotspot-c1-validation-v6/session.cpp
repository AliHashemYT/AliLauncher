#include <jni.h>
#include <stdio.h>
extern "C" jint JNICALL ps4java_c1_kernel_status(JNIEnv*,jclass);
// Run only in the separate x86/C1 VM, with its validation JAR on classpath.
// An existing exception is preserved. Every new JNI exception is reported as
// failure; it is not cleared to manufacture a successful result.
extern "C" int ps4java_c1_validate(JNIEnv* env,FILE* output){
  if(!env||!output||env->ExceptionCheck())return 1;
  if(env->PushLocalFrame(8)!=JNI_OK||env->ExceptionCheck())return 2;
  int code=3,result=-1,registered=0,status=-1,checks=-1;
  jlong elapsed=0,checksum=0;
  jclass klass=env->FindClass("org/ps4java/perf/C1Validation");
  if(klass&&!env->ExceptionCheck()){
    JNINativeMethod method={const_cast<char*>("compiledStatus"),const_cast<char*>("()I"),reinterpret_cast<void*>(&ps4java_c1_kernel_status)};
    if(env->RegisterNatives(klass,&method,1)==JNI_OK&&!env->ExceptionCheck()){
      registered=1;jmethodID run=env->GetStaticMethodID(klass,"run","()I");
      if(run&&!env->ExceptionCheck()){
        result=env->CallStaticIntMethod(klass,run);
        code=!env->ExceptionCheck()&&result==7?0:5;
        if(!code){
          jfieldID a=nullptr,b=nullptr,c=nullptr,d=nullptr;
          a=env->GetStaticFieldID(klass,"lastElapsedNs","J");if(!a||env->ExceptionCheck())code=8;
          if(!code){b=env->GetStaticFieldID(klass,"lastChecksum","J");if(!b||env->ExceptionCheck())code=8;}
          if(!code){c=env->GetStaticFieldID(klass,"lastChecks","I");if(!c||env->ExceptionCheck())code=8;}
          if(!code){d=env->GetStaticFieldID(klass,"lastNativeStatus","I");if(!d||env->ExceptionCheck())code=8;}
          if(!code){elapsed=env->GetStaticLongField(klass,a);if(env->ExceptionCheck())code=9;}
          if(!code){checksum=env->GetStaticLongField(klass,b);if(env->ExceptionCheck())code=9;}
          if(!code){checks=env->GetStaticIntField(klass,c);if(env->ExceptionCheck())code=9;}
          if(!code){status=env->GetStaticIntField(klass,d);if(env->ExceptionCheck())code=9;}
          if(!code&&(elapsed<=0||checksum!=-42015391744LL||checks!=144||status!=31))code=9;

        }
      }else code=4;
    }
    // JNI UnregisterNatives is not allowed with a pending exception. The
    // owning standalone VM must terminate after a failed validation run.
    if(registered&&!env->ExceptionCheck()&&env->UnregisterNatives(klass)!=JNI_OK)code=6;
  }
  int exception=env->ExceptionCheck()?1:0;
  if(exception&&!code)code=6;
  fprintf(output,"{\"probe\":\"actual_HotSpot_C1_Java_method\",\"code\":%d,\"result\":%d,\"exception\":%s,\"gameplayVerified\":false}\n",code,result,exception?"true":"false");
  fprintf(output,"{\"probe\":\"C1_integer_timing\",\"nativeMethodStatus\":%d,\"checks\":%d,\"iterations\":131072,\"repetitions\":2,\"elapsedNs\":%lld,\"checksum\":%lld,\"gameplayImprovementClaimed\":false}\n",status,checks,(long long)elapsed,(long long)checksum);
  if(fflush(output)&&!code)code=7;
  env->PopLocalFrame(nullptr);
  return code;
}
