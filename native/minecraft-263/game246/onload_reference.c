/* AliLauncher — created and maintained by AliHashemYT.
 * Executes the pinned upstream initializer and old/new original adapters.
 * JNI/platform boundaries are controlled fixtures, not PS4 networking.
 */
#include <stdio.h>
#include <string.h>
#include "jni_util.h"
static int IPv4_available,IPv6_available,REUSEPORT_available;
static int platformFailure,getEnvFailure,classFailure,pendingException;
static unsigned platformCalls,classCalls,checks;
static jint preferIPv4=1;
static JNIEnv environment;
static int NET_PlatformInit(void){++platformCalls;return platformFailure;}
static int IPv4_supported(void){return 1;}
static int IPv6_supported(void){return 1;}
static int reuseport_supported(int ipv6){return 1;}
static jint JNICALL getEnvironment(JavaVM*vm,void**out,jint v){
    (void)vm;if(getEnvFailure||!(v==JNI_VERSION_1_2||v==JNI_VERSION_1_8))return JNI_EVERSION;
    *out=&environment;return JNI_OK;
}
static jclass JNICALL findClass(JNIEnv*e,const char*n){
    (void)e;++classCalls;if(classFailure){pendingException=1;return NULL;}
    return strcmp(n,"java/lang/Boolean")?NULL:(jclass)1;
}
static jmethodID JNICALL findMethod(JNIEnv*e,jclass c,const char*n,const char*s){
    (void)e;(void)c;return !strcmp(n,"getBoolean")&&!strcmp(s,"(Ljava/lang/String;)Z")?(jmethodID)2:NULL;
}
static jstring JNICALL newString(JNIEnv*e,const char*n){(void)e;return !strcmp(n,"java.net.preferIPv4Stack")?(jstring)3:NULL;}
static jboolean JNICALL callBoolean(JNIEnv*e,jclass c,jmethodID m,...){(void)e;(void)c;(void)m;return preferIPv4;}
static jboolean JNICALL hasException(JNIEnv*e){(void)e;return pendingException;}
#define JNI_OnLoad_net ali245_upstream_net_onload
#include "upstream_onload_body.h"
#undef JNI_OnLoad_net
#include "old_adapter.h"
#define JNI_OnLoad_net ali246_checked_net_onload
#include "net_onload_adapter.h"
#undef JNI_OnLoad_net
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"ONLOAD246_FAILED line=%d\n",__LINE__);return 2;}}while(0)
int main(void){
    struct JNINativeInterface_ functions={0};functions.FindClass=findClass;functions.GetStaticMethodID=findMethod;
    functions.NewStringUTF=newString;functions.CallStaticBooleanMethod=callBoolean;functions.ExceptionCheck=hasException;
    environment=&functions;struct JNIInvokeInterface_ invoke={0};invoke.GetEnv=getEnvironment;JavaVM vm=&invoke;
    CHECK(ali245_checked_net_onload(&vm,NULL)==JNI_ERR);CHECK(platformCalls==1&&classCalls==1);
    platformCalls=classCalls=0;CHECK(ali246_checked_net_onload(&vm,NULL)==JNI_VERSION_1_8);
    CHECK(platformCalls==1&&classCalls==1);CHECK(IPv4_available==1&&IPv6_available==0&&REUSEPORT_available==1);
    preferIPv4=0;CHECK(ali246_checked_net_onload(&vm,NULL)==JNI_VERSION_1_8);CHECK(IPv6_available==1);
    platformFailure=1;CHECK(ali246_checked_net_onload(&vm,NULL)==JNI_ERR);platformFailure=0;
    getEnvFailure=1;unsigned before=platformCalls;CHECK(ali246_checked_net_onload(&vm,NULL)==JNI_ERR);CHECK(platformCalls==before);getEnvFailure=0;
    CHECK(ali246_checked_net_onload(NULL,NULL)==JNI_ERR);
    classFailure=1;CHECK(ali246_checked_net_onload(&vm,NULL)==JNI_ERR);CHECK(pendingException==1);classFailure=0;pendingException=0;
    CHECK(ali246_checked_net_onload(&vm,NULL)==JNI_VERSION_1_8);
    printf("ONLOAD246_REFERENCE_PASSED checks=%u oldVersionMismatchReproduced=true upstreamBodyExecuted=true failuresPreserved=true fixtureBoundaries=true\n",checks);return 0;
}
