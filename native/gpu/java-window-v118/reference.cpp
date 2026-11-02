#include "java_window.cpp"
#include <stdlib.h>
static int checks,wait_code,current_context,quarantine,release_ok=1;
static unsigned waited;
static Ps4JavaGpuVideoStats fake;
static unsigned char bytes[32];
extern "C" void ps4java_gpu_trace(const char*,int,int){}
extern "C" int ps4java_gpu_glfw_quarantined(void){return quarantine;}
extern "C" void ps4java_gpu_video_reset(void){memset(&fake,0,sizeof(fake));fake.handle=-1;}
extern "C" void ps4java_gpu_video_stats(Ps4JavaGpuVideoStats* v){*v=fake;}
extern "C" int ps4java_gpu_video_wait(unsigned id){waited=id;return wait_code;}
extern "C" EGLContext EGLAPIENTRY eglGetCurrentContext(void){return current_context?(EGLContext)(uintptr_t)1:EGL_NO_CONTEXT;}
extern "C" EGLBoolean EGLAPIENTRY eglReleaseThread(void){return release_ok?EGL_TRUE:EGL_FALSE;}
static jlong capacity=32;
static jlong JNICALL get_capacity(JNIEnv*,jobject){return capacity;}
static void* JNICALL get_address(JNIEnv*,jobject){return bytes;}
static void check(bool value){++checks;if(!value){fprintf(stderr,"failed check %d\n",checks);exit(1);}}
static void reset(){report={};report.phase=-1;report.code=ECANCELED;quarantine=0;current_context=0;wait_code=0;waited=0;release_ok=1;capacity=32;}
int main(){
    JNINativeInterface_ functions={};functions.GetDirectBufferAddress=get_address;functions.GetDirectBufferCapacity=get_capacity;JNIEnv env={&functions};
    reset();check(observe(&env,nullptr,1,nullptr)==EINVAL);check(report.phase==-1);
    quarantine=1;check(observe(&env,nullptr,0,nullptr)==EINVAL);quarantine=0;
    check(observe(&env,nullptr,0,(jobject)1)==EINVAL);check(observe(&env,nullptr,0,nullptr)==0);check(report.phase==0);
    wait_code=ETIMEDOUT;check(observe(&env,nullptr,1,nullptr)==ETIMEDOUT);check(report.phase==0);
    wait_code=0;check(observe(&env,nullptr,1,nullptr)==0);check(waited==1);
    for(int frame=0;frame<4;frame++){
        const unsigned char colors[4][4]={{255,0,0,255},{0,255,0,255},{0,0,255,255},{255,255,0,255}};
        uint64_t guard=UINT64_C(0x634ca7296429558c);memcpy(bytes,&guard,8);memcpy(bytes+24,&guard,8);
        for(int q=0;q<4;q++)memcpy(bytes+8+q*4,colors[(q+frame)%4],4);
        int phase=frame+2;check(observe(&env,nullptr,phase,nullptr)==EINVAL);
        capacity=31;check(observe(&env,nullptr,phase,(jobject)1)==EINVAL);capacity=32;
        bytes[0]^=1;check(observe(&env,nullptr,phase,(jobject)1)==EFAULT);bytes[0]^=1;
        bytes[24]^=1;check(observe(&env,nullptr,phase,(jobject)1)==EFAULT);bytes[24]^=1;
        bytes[8]^=1;check(observe(&env,nullptr,phase,(jobject)1)==EPROTO);bytes[8]^=1;
        current_context=0;check(observe(&env,nullptr,phase,(jobject)1)==EPROTO);current_context=1;
        wait_code=ETIMEDOUT;check(observe(&env,nullptr,phase,(jobject)1)==ETIMEDOUT);check(report.frames==frame);wait_code=0;
        check(observe(&env,nullptr,phase,(jobject)1)==0);check(waited==(unsigned)phase);check(report.frames==frame+1);
        check(!memcmp(report.pixels[frame],bytes+8,16));check(observe(&env,nullptr,phase,(jobject)1)==EINVAL);
    }
    check(observe(&env,nullptr,6,nullptr)==EPROTO);current_context=0;
    release_ok=0;check(observe(&env,nullptr,6,nullptr)==EIO);release_ok=1;
    check(observe(&env,nullptr,6,nullptr)==EPROTO);
    fake.submitted=fake.acknowledged=5;fake.last_submitted=fake.last_acknowledged=5;fake.opened=fake.closed=fake.registered=1;
    fake.width=1280;fake.height=720;fake.pitch=1280;fake.buffers=4;fake.format=(int)0x80002200;fake.tiling=1;fake.handle=-1;
    fake.last_pending=1;check(observe(&env,nullptr,6,nullptr)==EPROTO);fake.last_pending=0;
    fake.errors=1;check(observe(&env,nullptr,6,nullptr)==EPROTO);fake.errors=0;
    fake.closed=0;check(observe(&env,nullptr,6,nullptr)==EPROTO);fake.closed=1;
    fake.last_acknowledged=4;check(observe(&env,nullptr,6,nullptr)==EPROTO);fake.last_acknowledged=5;
    quarantine=1;check(observe(&env,nullptr,6,nullptr)==EPROTO);quarantine=0;
    check(observe(&env,nullptr,6,nullptr)==0);check(report.phase==6);check(!ps4java_gpu_java_window_verified());
    report.code=0;report.result=511;report.registered=report.returned=report.frame_pushed=report.frame_popped=1;
    check(ps4java_gpu_java_window_verified());report.frame_popped=0;check(!ps4java_gpu_java_window_verified());
    printf("{\"status\":\"passed_actual_java_window_observer_reference\",\"checks\":%d,\"consoleTested\":false}\n",checks);
}
