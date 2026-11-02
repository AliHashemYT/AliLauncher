#include <jni.h>
#include <errno.h>
#include <string.h>
#include <stdlib.h>
#include "audio_observer.h"
#include "audio_identity.h"
extern "C" void ps4java_gpu_trace(const char*,int,int);
static int result_code=ECANCELED,pushed,popped,returned,result_verified;
extern "C" int ps4java_gpu_java_audio(JNIEnv* env){
    ps4java_gpu_trace("java-audio-invoke",0,0);result_code=EIO;
    if(setenv("ALSOFT_DRIVERS","orbis",1)||setenv("ALSOFT_LOGLEVEL","0",1))return result_code;
    if(env->PushLocalFrame(8)!=JNI_OK)return result_code;pushed=1;
    jclass type=env->FindClass("org/lwjgl/openal/Ps4JavaAudioSession");
    if(type&&!env->ExceptionCheck()){
        auto method=env->GetStaticMethodID(type,"run","(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;");
        jstring core=env->NewStringUTF("/app0/runtime/lwjgl-orbis-core-3.3.1.jar");
        jstring audio=env->NewStringUTF("/app0/runtime/lwjgl-orbis-openal-3.3.1.jar");
        if(method&&core&&audio&&!env->ExceptionCheck()){
            jstring text=(jstring)env->CallStaticObjectMethod(type,method,core,audio);returned=1;
            if(text&&!env->ExceptionCheck()&&env->GetStringUTFLength(text)<512){
                const char* bytes=env->GetStringUTFChars(text,nullptr);
                if(bytes){result_verified=!strcmp(bytes,PS4JAVA_EXPECTED_AUDIO_RESULT);env->ReleaseStringUTFChars(text,bytes);}
                if(result_verified&&ps4java_gpu_audio_verified())result_code=0;
            }
        }
    }
    if(env->ExceptionCheck()){env->ExceptionDescribe();env->ExceptionClear();result_code=EIO;}
    env->PopLocalFrame(nullptr);popped=1;ps4java_gpu_trace("java-audio-returned",0,result_code);return result_code;
}
extern "C" int ps4java_gpu_java_audio_verified(void){return !result_code&&pushed&&popped&&returned&&result_verified&&ps4java_gpu_audio_verified();}
extern "C" void ps4java_gpu_java_audio_json(FILE* out){
    fprintf(out,",\"javaAudio\":{\"code\":%d,\"localFramePushed\":%s,\"localFramePopped\":%s,\"callReturned\":%s,\"resultVerified\":%s}",result_code,pushed?"true":"false",popped?"true":"false",returned?"true":"false",result_verified?"true":"false");ps4java_gpu_audio_json(out);
}
