#include <jni.h>
#include <errno.h>
#include <stdint.h>
#include "loading_screen.h"
extern "C" uint64_t ps4java_mc_now_us(void);
extern "C" void ps4java_session_poll(uint64_t);
static void status(JNIEnv*e,jclass,jstring value){
 if(!value)return;const char*s=e->GetStringUTFChars(value,nullptr);if(!s)return;char safe[161];unsigned n=0;for(;n<160&&s[n];++n)safe[n]=(s[n]>=32&&s[n]<127)?s[n]:'_';safe[n]=0;e->ReleaseStringUTFChars(value,s);
 orbiscraft_loading_stage(safe);ps4java_session_poll(ps4java_mc_now_us());
}
extern "C" int orbiscraft_legacy189_register(JNIEnv*e){jclass c=e->FindClass("org/ps4java/legacy/LegacyNative");if(!c)return EPROTO;JNINativeMethod m={const_cast<char*>("status"),const_cast<char*>("(Ljava/lang/String;)V"),reinterpret_cast<void*>(&status)};int code=e->RegisterNatives(c,&m,1);e->DeleteLocalRef(c);return code==JNI_OK?0:EPROTO;}
