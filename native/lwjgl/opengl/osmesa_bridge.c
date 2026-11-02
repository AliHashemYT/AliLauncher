/* Project adapter. All OpenGL commands remain actual upstream LWJGL JNI calls. */
#include <jni.h>
#include <stdint.h>
#include <string.h>
#include <GL/osmesa.h>

static _Thread_local OSMesaContext active_context;

JNIEXPORT jint JNICALL JNI_OnLoad_lwjgl_opengl(JavaVM *vm, void *reserved) {
    (void)reserved;
    JNIEnv *env = NULL;
    if (!vm || (*vm)->GetEnv(vm, (void **)&env, JNI_VERSION_1_8) != JNI_OK || !env) return JNI_ERR;
    return JNI_VERSION_1_8;
}
#ifndef __ORBIS__
JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM *vm, void *reserved) {
    return JNI_OnLoad_lwjgl_opengl(vm, reserved);
}
#endif

JNIEXPORT jlong JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_createContext(JNIEnv *env, jclass cls, jobject pixels) {
    (void)cls;
    if (active_context || !pixels || (*env)->GetDirectBufferCapacity(env,pixels) != 640*360*4) return 0;
    void *buffer=(*env)->GetDirectBufferAddress(env,pixels);
    if (!buffer) return 0;
    const int attrs[]={OSMESA_FORMAT,OSMESA_RGBA,OSMESA_DEPTH_BITS,24,OSMESA_STENCIL_BITS,8,
        OSMESA_PROFILE,OSMESA_CORE_PROFILE,OSMESA_CONTEXT_MAJOR_VERSION,3,OSMESA_CONTEXT_MINOR_VERSION,2,0};
    OSMesaContext context=OSMesaCreateContextAttribs(attrs,NULL);
    if (!context) return 0;
    if (!OSMesaMakeCurrent(context,buffer,GL_UNSIGNED_BYTE,640,360)) { OSMesaDestroyContext(context); return 0; }
    OSMesaPixelStore(OSMESA_Y_UP,0);
    active_context=context;
    return (jlong)(uintptr_t)context;
}
JNIEXPORT jboolean JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_destroyContext(JNIEnv *env,jclass cls,jlong handle) {
    (void)env; (void)cls;
    if (!active_context || (uintptr_t)handle != (uintptr_t)active_context) return JNI_FALSE;
    OSMesaDestroyContext(active_context); active_context=NULL; return JNI_TRUE;
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_getProcAddress(JNIEnv *env,jclass cls,jobject name) {
    (void)cls;
    if (!active_context || !name) return 0;
    jlong capacity=(*env)->GetDirectBufferCapacity(env,name);
    const char *text=(*env)->GetDirectBufferAddress(env,name);
    if (!text || capacity<3 || capacity>256 || text[0]!='g' || text[1]!='l') return 0;
    jlong n; for(n=2;n<capacity && text[n];++n)
        if (!((text[n]>='a'&&text[n]<='z')||(text[n]>='A'&&text[n]<='Z')||(text[n]>='0'&&text[n]<='9')||text[n]=='_')) return 0;
    if (n==capacity) return 0;
    return (jlong)(uintptr_t)OSMesaGetProcAddress(text);
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_tablePointer(JNIEnv *env,jclass cls) {
    (void)cls; return (jlong)(uintptr_t)*env;
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_reservedAddress(JNIEnv *env,jclass cls,jint slot) {
    (void)cls;
    if(slot==2) return (jlong)(uintptr_t)(*env)->reserved2;
    if(slot==3) return (jlong)(uintptr_t)(*env)->reserved3;
    return 0;
}
