#include <jni.h>
#include <stdio.h>
extern "C" jint JNICALL ps4java_c1_kernel_status(JNIEnv*,jclass);
// Run only in the separate x86/C1 VM, with its validation JAR on classpath.
// An existing exception is preserved. Every new JNI exception is reported as
// failure; it is not cleared to manufacture a successful result.
extern "C" int ps4java_c1_validate(JNIEnv* env,FILE* output){
  if(!env||!output||env->ExceptionCheck())return 1;
  if(env->PushLocalFrame(8)!=JNI_OK||env->ExceptionCheck())return 2;
  int code=3,result=-1,registered=0;
  jclass klass=env->FindClass("org/ps4java/perf/C1Validation");
  if(klass&&!env->ExceptionCheck()){
    JNINativeMethod method={const_cast<char*>("compiledStatus"),const_cast<char*>("()I"),reinterpret_cast<void*>(&ps4java_c1_kernel_status)};
    if(env->RegisterNatives(klass,&method,1)==JNI_OK&&!env->ExceptionCheck()){
      registered=1;jmethodID run=env->GetStaticMethodID(klass,"run","()I");
      if(run&&!env->ExceptionCheck()){
        result=env->CallStaticIntMethod(klass,run);
        code=!env->ExceptionCheck()&&result==7?0:5;
      }else code=4;
    }
    // JNI UnregisterNatives is not allowed with a pending exception. The
    // owning standalone VM must terminate after a failed validation run.
    if(registered&&!env->ExceptionCheck()&&env->UnregisterNatives(klass)!=JNI_OK)code=6;
  }
  int exception=env->ExceptionCheck()?1:0;
  fprintf(output,"{\"probe\":\"actual_HotSpot_C1_Java_method\",\"code\":%d,\"result\":%d,\"exception\":%s,\"gameplayVerified\":false}\n",code,result,exception?"true":"false");
  if(fflush(output)&&!code)code=7;
  env->PopLocalFrame(nullptr);
  return code;
}
