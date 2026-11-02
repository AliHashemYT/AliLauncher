#include "stb_session.h"
#include <EGL/egl.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
extern "C" {
#include "../window-v117/video_trace.h"
void ps4java_gpu_trace(const char*,int,int);
int ps4java_gpu_glfw_quarantined(void);
}
static struct {
    int code=ECANCELED,phase=-1,result=0,frames=0,registered=0,returned=0,frame_pushed=0,frame_popped=0;
    jint statistics[8]={};
    unsigned char pixels[2][16]={};
    char atlas[65]={},canvas[65]={},renderer[256]={};
    bool guards=false,renderer_checked=false;
    char exception_type[128]={};bool exception_cleared=false;int exception_hint=0;
    Ps4JavaGpuVideoStats video={};
} report;
static void capture_exception(JNIEnv* env) {
    jthrowable thrown=env->ExceptionOccurred();env->ExceptionClear();
    if(thrown){
        jclass type=env->GetObjectClass(thrown);
        jclass klass=!env->ExceptionCheck()?env->FindClass("java/lang/Class"):nullptr;
        jmethodID name=klass&&!env->ExceptionCheck()?env->GetMethodID(klass,"getName","()Ljava/lang/String;"):nullptr;
        auto text=name&&!env->ExceptionCheck()?static_cast<jstring>(env->CallObjectMethod(type,name)):nullptr;
        if(text&&!env->ExceptionCheck()){
            const char* raw=env->GetStringUTFChars(text,nullptr);
            if(raw){unsigned i=0;for(;i<sizeof(report.exception_type)-1&&raw[i];++i){char c=raw[i];if(!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))break;report.exception_type[i]=c;}report.exception_type[i]=0;env->ReleaseStringUTFChars(text,raw);}
        }
        // Export only an enumerated fixture/configuration hint. Arbitrary
        // exception messages, paths and stack contents never enter the log.
        if(!env->ExceptionCheck()&&type){
            jmethodID message=env->GetMethodID(type,"getMessage","()Ljava/lang/String;");
            auto value=message&&!env->ExceptionCheck()?static_cast<jstring>(env->CallObjectMethod(thrown,message)):nullptr;
            if(value&&!env->ExceptionCheck()){
                const char* raw=env->GetStringUTFChars(value,nullptr);
                if(raw){const char* hints[]={"Error loading java.security file","missing trusted resource","pinned PNG before native decode","trusted full-font hash before native parser","PNG metadata","PNG decoded shape","font pack begin","printable ASCII atlas","STB class origin"};
                    for(unsigned i=0;i<sizeof(hints)/sizeof(hints[0]);++i)if(!strcmp(raw,hints[i]))report.exception_hint=(int)i+1;
                    env->ReleaseStringUTFChars(value,raw);}
            }
        }
    }
    if(env->ExceptionCheck())env->ExceptionClear();report.exception_cleared=!env->ExceptionCheck();
}
static int valid_phase(JNIEnv* env,jint phase,jobject samples) {
    if(phase!=report.phase+1||phase<0||phase>4)return EINVAL;
    if(phase==0){
        if(samples||ps4java_gpu_glfw_quarantined()||eglGetCurrentContext()!=EGL_NO_CONTEXT)return EINVAL;
        Ps4JavaGpuVideoStats prior;ps4java_gpu_video_stats(&prior);
        if(prior.handle!=-1||prior.last_pending||prior.errors||prior.opened!=prior.closed)return EBUSY;
        ps4java_gpu_video_reset();return 0;
    }
    if(phase==1){if(samples)return EINVAL;return ps4java_gpu_video_wait(1);}
    if(phase<4){
        if(!samples||env->GetDirectBufferCapacity(samples)!=32)return EINVAL;
        auto bytes=static_cast<unsigned char*>(env->GetDirectBufferAddress(samples));if(!bytes)return EINVAL;
        uint64_t a,b;memcpy(&a,bytes,8);memcpy(&b,bytes+24,8);
        if(a!=UINT64_C(0x634ca7296429558c)||b!=a)return EFAULT;
        const unsigned char expected[2][16]={{255,0,0,255,0,255,0,255,0,0,255,255,255,255,255,255},{10,22,36,255,80,255,190,255,80,255,190,255,255,0,0,255}};
        if(memcmp(bytes+8,expected[phase-2],16)||eglGetCurrentContext()==EGL_NO_CONTEXT)return EPROTO;
        typedef const unsigned char* (*StringQuery)(unsigned);
        auto query=reinterpret_cast<StringQuery>(eglGetProcAddress("glGetString"));if(!query)return ENOSYS;
        auto renderer=reinterpret_cast<const char*>(query(0x1f01));
        if(!renderer||strncmp(renderer,"zink Vulkan ",12)||!strstr(renderer,"Liverpool")||!strstr(renderer,"MESA_RADV")||strstr(renderer,"softpipe")||strstr(renderer,"llvmpipe")||strstr(renderer,"lavapipe"))return EPROTO;
        if(phase==2)snprintf(report.renderer,sizeof(report.renderer),"%s",renderer);
        else if(strcmp(report.renderer,renderer))return EPROTO;
        report.renderer_checked=true;
        int code=ps4java_gpu_video_wait((unsigned)phase);if(code)return code;
        memcpy(report.pixels[phase-2],bytes+8,16);++report.frames;report.guards=report.frames==2;return 0;
    }
    if(samples||eglGetCurrentContext()!=EGL_NO_CONTEXT||ps4java_gpu_glfw_quarantined())return EPROTO;
    if(!eglReleaseThread())return EIO;
    ps4java_gpu_video_stats(&report.video);const auto& v=report.video;
    if(report.frames!=2||!report.guards||!report.renderer_checked||v.submitted!=3||v.acknowledged!=3||v.last_submitted!=3||v.last_acknowledged!=3||v.last_pending||v.errors||v.handle!=-1||v.opened!=v.closed||v.opened!=1+v.registration_failures||v.registration_failures<0||v.registration_failures>1||v.registered<1||v.width!=1280||v.height!=720||v.pitch<1280||v.buffers<2||v.buffers>16||v.format!=(int)0x80002200||v.tiling!=1)return EPROTO;
    return 0;
}
static jint JNICALL observe(JNIEnv* env,jclass,jint phase,jobject samples) {
    int code=valid_phase(env,phase,samples);ps4java_gpu_trace("java-stb-phase",phase,code);if(!code)report.phase=phase;return code;
}
static int hash_string(JNIEnv* env,jclass type,const char* name,char output[65]) {
    jmethodID method=env->GetStaticMethodID(type,name,"()Ljava/lang/String;");if(!method||env->ExceptionCheck())return EIO;
    auto text=static_cast<jstring>(env->CallStaticObjectMethod(type,method));if(!text||env->ExceptionCheck()||env->GetStringLength(text)!=64)return EPROTO;
    const char* raw=env->GetStringUTFChars(text,nullptr);if(!raw)return ENOMEM;
    int code=0;for(int i=0;i<64;i++)if(!((raw[i]>='0'&&raw[i]<='9')||(raw[i]>='a'&&raw[i]<='f')))code=EPROTO;
    if(!code){memcpy(output,raw,64);output[64]=0;}env->ReleaseStringUTFChars(text,raw);return code;
}
extern "C" int ps4java_gpu_java_stb(JNIEnv* env) {
    report.code=EIO;ps4java_gpu_trace("java-stb-invoke",0,0);
    if(env->PushLocalFrame(32)!=JNI_OK)return report.code;report.frame_pushed=1;
    jclass type=env->FindClass("org/lwjgl/stb/gpu/Ps4JavaGpuStbSession");
    if(type&&!env->ExceptionCheck()){
        JNINativeMethod method={const_cast<char*>("observe"),const_cast<char*>("(ILjava/nio/ByteBuffer;)I"),reinterpret_cast<void*>(&observe)};
        if(env->RegisterNatives(type,&method,1)==JNI_OK&&!env->ExceptionCheck()){
            report.registered=1;jmethodID run=env->GetStaticMethodID(type,"run","(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I");
            jstring core=env->NewStringUTF("/app0/runtime/lwjgl-orbis-core-3.3.1.jar"),glfw=env->NewStringUTF("/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar"),gl=env->NewStringUTF("/app0/runtime/lwjgl-opengl-3.3.1.jar"),stb=env->NewStringUTF("/app0/runtime/lwjgl-orbis-stb-3.3.1.jar"),jar=env->NewStringUTF("/app0/runtime/ps4-java-gpu-stb.jar");
            if(run&&core&&glfw&&gl&&stb&&jar&&!env->ExceptionCheck()){
                report.result=env->CallStaticIntMethod(type,run,core,glfw,gl,stb,jar);report.returned=1;
                if(!env->ExceptionCheck()&&report.result==511&&report.phase==4&&report.frames==2){
                    jmethodID stats=env->GetStaticMethodID(type,"statistics","()[I");
                    if(stats&&!env->ExceptionCheck()){
                        auto values=static_cast<jintArray>(env->CallStaticObjectMethod(type,stats));
                        if(values&&!env->ExceptionCheck()&&env->GetArrayLength(values)==8){
                            env->GetIntArrayRegion(values,0,8,report.statistics);auto s=report.statistics;
                            if(!env->ExceptionCheck()&&s[0]==1&&s[1]==1&&s[2]==1&&s[3]==1&&s[4]>1000&&s[5]>100&&s[5]<s[4]&&s[4]<262144&&s[6]==95&&s[7]>=200&&!hash_string(env,type,"atlasSha256",report.atlas)&&!hash_string(env,type,"canvasSha256",report.canvas))report.code=0;
                        }
                    }
                }
            }
        }
    }
    if(env->ExceptionCheck()){capture_exception(env);report.code=EIO;}
    env->PopLocalFrame(nullptr);report.frame_popped=1;
    ps4java_gpu_trace("java-stb-returned",report.phase,report.code);return report.code;
}
extern "C" int ps4java_gpu_java_stb_verified(void){return !report.code&&report.result==511&&report.phase==4&&report.frames==2&&report.registered&&report.returned&&report.frame_pushed&&report.frame_popped&&report.guards&&report.renderer_checked;}
static void quoted(FILE* out,const char* text){fputc('"',out);for(const unsigned char* p=reinterpret_cast<const unsigned char*>(text);*p;p++){if(*p=='"'||*p=='\\'){fputc('\\',out);fputc(*p,out);}else if(*p<32)fprintf(out,"\\u%04x",*p);else fputc(*p,out);}fputc('"',out);}
extern "C" void ps4java_gpu_java_stb_json(FILE* out){
    const auto& v=report.video;auto s=report.statistics;
    fprintf(out,",\"javaStbException\":{\"type\":\"%s\",\"hint\":%d,\"cleared\":%s}",report.exception_type,report.exception_hint,report.exception_cleared?"true":"false");
    fprintf(out,",\"javaStb\":{\"code\":%d,\"phase\":%d,\"result\":%d,\"frames\":%d,\"registered\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"guards\":%s,\"nativeRendererChecked\":%s,\"submitted\":%d,\"acknowledged\":%d,\"opened\":%d,\"closed\":%d,\"handle\":%d,\"errors\":%d,\"lastPending\":%d,\"pngAllocations\":%d,\"pngFrees\":%d,\"packBegins\":%d,\"packEnds\":%d,\"atlasNonzero\":%d,\"atlasPartial\":%d,\"glyphs\":%d,\"checks\":%d,\"atlasSha256\":\"%s\",\"canvasSha256\":\"%s\",\"renderer\":",
        report.code,report.phase,report.result,report.frames,report.registered?"true":"false",report.returned?"true":"false",report.frame_pushed?"true":"false",report.frame_popped?"true":"false",report.guards?"true":"false",report.renderer_checked?"true":"false",v.submitted,v.acknowledged,v.opened,v.closed,v.handle,v.errors,v.last_pending,(int)s[0],(int)s[1],(int)s[2],(int)s[3],(int)s[4],(int)s[5],(int)s[6],(int)s[7],report.atlas,report.canvas);quoted(out,report.renderer);fputs(",\"pixels\":[",out);
    for(int f=0;f<2;f++){if(f)fputc(',',out);fputc('[',out);for(int i=0;i<16;i++){if(i)fputc(',',out);fprintf(out,"%u",report.pixels[f][i]);}fputc(']',out);}fputs("]}",out);
}
