/* AliLauncher by AliHashemYT. Host-only scope boundary fixture. Never linked
 * into Orbis. It supplies actual Windows OpenGL addresses through the generic
 * get-proc-address ABI; this is not an EGL implementation or a hardware test. */
#include <jni.h>
#include <windows.h>
#include <stdint.h>
#include <string.h>
static const int token=238;
static HMODULE library;
static void* lookup(const char* name){return library?reinterpret_cast<void*>(GetProcAddress(library,name)):nullptr;}
extern "C" JNIEXPORT jlong JNICALL Java_org_lwjgl_system_orbis_OrbisLibrary_nopen(JNIEnv* env,jclass,jstring name){
    const char* text=env->GetStringUTFChars(name,nullptr);bool ok=text&&!strcmp(text,"opengl");if(text)env->ReleaseStringUTFChars(name,text);
    if(!ok){env->ThrowNew(env->FindClass("java/lang/UnsatisfiedLinkError"),"Unsupported host fixture scope");return 0;}
    library=LoadLibraryA("opengl32.dll");return library?reinterpret_cast<jlong>(&token):0;
}
extern "C" JNIEXPORT jlong JNICALL Java_org_lwjgl_system_orbis_OrbisLibrary_nfind(JNIEnv* env,jclass,jlong handle,jstring name){
    if(handle!=reinterpret_cast<jlong>(&token))return 0;
    const char* text=env->GetStringUTFChars(name,nullptr);if(!text)return 0;
    void* result=!strcmp(text,"eglGetProcAddress")?reinterpret_cast<void*>(&lookup):lookup(text);
    env->ReleaseStringUTFChars(name,text);return reinterpret_cast<jlong>(result);
}
extern "C" JNIEXPORT jint JNICALL Java_org_lwjgl_system_orbis_OrbisLibrary_nstat(JNIEnv*,jclass,jint){return 0;}
