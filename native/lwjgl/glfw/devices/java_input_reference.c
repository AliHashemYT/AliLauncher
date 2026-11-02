/* Supplied samples for PC verification only; never linked into the PS4 package. */
#include "java_input_session.h"
#include <jni.h>
#include <errno.h>
#include <string.h>
static struct {int mode,polls,mouse_reads,opens,closes;} driver;
static uint64_t now(void* unused){(void)unused;return 100000;}
static int open_source(void* unused){(void)unused;++driver.opens;return driver.mode==2?EIO:0;}
static int close_source(void* unused){(void)unused;++driver.closes;return 0;}
static int64_t metric(void* unused,int item){(void)unused;return item==100?driver.opens:item==101?driver.closes:-EINVAL;}
static int pad(void* unused,Ps4JavaPadSample* out){
    (void)unused;memset(out,0,sizeof(*out));out->connected=1;memset(out->sticks,128,4);out->received_micros=now(NULL);return 0;
}
static int keyboard(void* unused,Ps4JavaKeyboardSample* out){
    (void)unused;memset(out,0,sizeof(*out));out->connected=1;out->received_micros=now(NULL);
    if(driver.mode==3)return EIO;
    if(driver.mode==0 && driver.polls++==0){out->count=4;out->usages[0]=26;out->usages[1]=4;out->usages[2]=22;out->usages[3]=7;}return 0;
}
static int mouse(void* unused,Ps4JavaMouseBatch* out){
    (void)unused;memset(out,0,sizeof(*out));out->received_micros=now(NULL);if(driver.mode==3)return EIO;
    if(driver.mode==0){out->count=1;out->events[0]=(Ps4JavaMouseEvent){1,driver.mouse_reads++==0?3:0,4,5,1,0};}return 0;
}
static int character(void* unused,uint16_t usage,uint32_t mods,uint32_t locks,uint32_t* cp){
    (void)unused;(void)mods;(void)locks;*cp=usage>=4 && usage<=29?'a'+usage-4:0;return 0;
}
JNIEXPORT jint JNICALL Java_PhysicalInputReference_prepare(JNIEnv* env,jclass cls,jint mode){
    (void)env;(void)cls;if(mode<0 || mode>3)return EINVAL;
    Ps4JavaJavaInputSource s={NULL,open_source,close_source,metric,{NULL,pad,now,NULL},{NULL,keyboard,mouse,character,now},0};
    int code=ps4java_java_input_configure(&s);if(!code){memset(&driver,0,sizeof(driver));driver.mode=mode;}return code;
}
