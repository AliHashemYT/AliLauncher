#include <jni.h>
#include <EGL/egl.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern "C" {
#include "../window-v117/video_trace.h"
}
extern "C" void ps4java_gpu_trace(const char*,int,int);
extern "C" int ps4java_gpu_glfw_quarantined(void);
static struct {
    int code=ECANCELED,phase=-1,result=0,frames=0,registered=0,returned=0,frame_pushed=0,frame_popped=0;
    unsigned char pixels[4][16]={};
    Ps4JavaGpuVideoStats video={};
} report;
static jint JNICALL observe(JNIEnv* env,jclass,jint phase,jobject samples) {
    if(phase!=report.phase+1 || phase<0 || phase>6)return EINVAL;
    int code=0;
    if(phase==0){if(samples || ps4java_gpu_glfw_quarantined())return EINVAL;ps4java_gpu_video_reset();}
    else if(phase==1){if(samples)return EINVAL;code=ps4java_gpu_video_wait(1);}
    else if(phase<=5){
        if(!samples || env->GetDirectBufferCapacity(samples)!=32)return EINVAL;
        auto bytes=static_cast<unsigned char*>(env->GetDirectBufferAddress(samples));if(!bytes)return EINVAL;
        uint64_t a,b;memcpy(&a,bytes,8);memcpy(&b,bytes+24,8);
        if(a!=UINT64_C(0x634ca7296429558c)||b!=a)return EFAULT;
        const unsigned char colors[4][4]={{255,0,0,255},{0,255,0,255},{0,0,255,255},{255,255,0,255}};
        unsigned frame=(unsigned)phase-2;
        for(unsigned q=0;q<4;q++)if(memcmp(bytes+8+q*4,colors[(frame+q)%4],4))return EPROTO;
        if(eglGetCurrentContext()==EGL_NO_CONTEXT)return EPROTO;
        code=ps4java_gpu_video_wait((unsigned)phase);
        if(!code){memcpy(report.pixels[frame],bytes+8,16);++report.frames;}
    } else {
        if(samples||eglGetCurrentContext()!=EGL_NO_CONTEXT||ps4java_gpu_glfw_quarantined())return EPROTO;
        if(!eglReleaseThread())return EIO;
        ps4java_gpu_video_stats(&report.video);const auto& v=report.video;
        if(report.frames!=4||v.submitted!=5||v.acknowledged!=5||v.last_submitted!=5||v.last_acknowledged!=5||
           v.last_pending||v.errors||v.handle!=-1||v.opened!=v.closed||v.opened!=1+v.registration_failures||
           v.registration_failures<0||v.registration_failures>1||v.registered<1||v.width!=1280||v.height!=720||v.pitch<1280||
           v.buffers<2||v.buffers>16||v.format!=(int)0x80002200||v.tiling!=1)return EPROTO;
    }
    ps4java_gpu_trace("java-glfw-window-phase",phase,code);
    if(!code)report.phase=phase;return code;
}
extern "C" int ps4java_gpu_java_window(JNIEnv* env) {
    report.code=EIO;ps4java_gpu_trace("java-glfw-window-invoke",0,0);
    if(env->PushLocalFrame(8)!=JNI_OK)return report.code;report.frame_pushed=1;
    jclass type=env->FindClass("org/lwjgl/glfw/Ps4JavaGpuWindowSession");
    if(type&&!env->ExceptionCheck()){
        JNINativeMethod method={const_cast<char*>("observe"),const_cast<char*>("(ILjava/nio/ByteBuffer;)I"),reinterpret_cast<void*>(&observe)};
        if(env->RegisterNatives(type,&method,1)==JNI_OK&&!env->ExceptionCheck()){
            report.registered=1;jmethodID run=env->GetStaticMethodID(type,"run","(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I");
            jstring core=env->NewStringUTF("/app0/runtime/lwjgl-orbis-core-3.3.1.jar");
            jstring glfw=env->NewStringUTF("/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar");
            jstring gl=env->NewStringUTF("/app0/runtime/lwjgl-opengl-3.3.1.jar");
            if(run&&core&&glfw&&gl&&!env->ExceptionCheck()){
                report.result=env->CallStaticIntMethod(type,run,core,glfw,gl);report.returned=1;
                if(!env->ExceptionCheck()&&report.result==511&&report.phase==6&&report.frames==4)report.code=0;
            }
        }
    }
    if(env->ExceptionCheck()){env->ExceptionDescribe();env->ExceptionClear();report.code=EIO;}
    env->PopLocalFrame(nullptr);report.frame_popped=1;
    ps4java_gpu_trace("java-glfw-window-returned",report.phase,report.code);return report.code;
}
extern "C" int ps4java_gpu_java_window_verified(void){return !report.code&&report.phase==6&&report.result==511&&report.frames==4&&report.registered&&report.returned&&report.frame_pushed&&report.frame_popped;}
extern "C" void ps4java_gpu_java_window_json(FILE* out){
    const auto& v=report.video;
    fprintf(out,",\"javaWindow\":{\"code\":%d,\"phase\":%d,\"result\":%d,\"frames\":%d,\"registered\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"submitted\":%d,\"acknowledged\":%d,\"opened\":%d,\"closed\":%d,\"handle\":%d,\"errors\":%d,\"lastPending\":%d,\"pixels\":[",
        report.code,report.phase,report.result,report.frames,report.registered?"true":"false",report.returned?"true":"false",report.frame_pushed?"true":"false",report.frame_popped?"true":"false",v.submitted,v.acknowledged,v.opened,v.closed,v.handle,v.errors,v.last_pending);
    for(int f=0;f<4;f++){if(f)fputc(',',out);fputc('[',out);for(int i=0;i<16;i++){if(i)fputc(',',out);fprintf(out,"%u",report.pixels[f][i]);}fputc(']',out);}fputs("]}",out);
}
