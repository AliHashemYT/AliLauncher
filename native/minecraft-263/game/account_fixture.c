/* AliLauncher PC test fixture only. No target success stub or account IO. */
#include <jni.h>
static jbyteArray fixture;static int marked;
static jbyteArray JNICALL consume(JNIEnv* e,jclass c){(void)c;return fixture?(*e)->NewLocalRef(e,fixture):0;}
static void JNICALL publish(JNIEnv* e,jclass c,jbyteArray b){(void)c;if(fixture)(*e)->DeleteGlobalRef(e,fixture);fixture=b?(*e)->NewGlobalRef(e,b):0;}
static void JNICALL clear(JNIEnv* e,jclass c){publish(e,c,0);}
static void JNICALL mark(JNIEnv* e,jclass c,jlong value){(void)e;(void)c;if(value>0)marked++;}
JNIEXPORT void JNICALL Java_org_ps4java_auth_GameAccountReference_payload(JNIEnv* e,jclass c,jbyteArray b){publish(e,c,b);}
JNIEXPORT jint JNICALL Java_org_ps4java_auth_GameAccountReference_marks(JNIEnv* e,jclass c){(void)e;(void)c;return marked;}
JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm,void* ignored){
    (void)ignored;JNIEnv* e=0;if((*vm)->GetEnv(vm,(void**)&e,JNI_VERSION_1_8)!=JNI_OK)return JNI_ERR;
    jclass c=(*e)->FindClass(e,"org/ps4java/auth/LauncherAccount");if(!c)return JNI_ERR;
    JNINativeMethod methods[]={{"consume","()[B",(void*)consume},{"publish","([B)V",(void*)publish},{"clear","()V",(void*)clear},{"markVerified","(J)V",(void*)mark}};
    return (*e)->RegisterNatives(e,c,methods,4)==JNI_OK?JNI_VERSION_1_8:JNI_ERR;
}
