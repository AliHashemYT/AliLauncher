/* Original bounded JNI ownership around the unchanged GLFW/Mesa consumer. */
#include "internal.h"
#include "java_frame_session.h"
#include <jni.h>
#include <errno.h>
#include <string.h>
static Ps4JavaJavaFrameSource source;
static int configured,attempted,opened,closed,close_attempted,install_code=-1,close_code=-1;
static JNIEnv* owner;
static Ps4JavaGlfwDeviceStats final_devices;
int ps4java_java_frame_configure(const Ps4JavaJavaFrameSource* value){
    if(_glfw.initialized || (attempted && !closed))return EBUSY;
    if(!value || !value->open || !value->close || !value->metric ||
       !value->devices.read_pad || !value->devices.now_micros || !value->devices.present_rgba ||
       (value->hardware!=0 && value->hardware!=1))return EINVAL;
    source=*value;configured=1;attempted=opened=closed=close_attempted=0;owner=NULL;
    install_code=close_code=-1;memset(&final_devices,0,sizeof(final_devices));return 0;
}
JNIEXPORT jint JNICALL Java_org_lwjgl_glfw_Ps4JavaFrame_installHooks(JNIEnv* env,jclass cls){
    (void)cls;if(!configured)return ENODEV;
    if(!_glfw.initialized || _glfw.platform.platformID!=GLFW_PLATFORM_NULL)return EINVAL;
    if(attempted)return EBUSY;
    attempted=1;owner=env;install_code=source.open(source.context);
    if(install_code)return install_code;
    opened=1;install_code=ps4java_glfw_install_devices(&source.devices);return install_code;
}
JNIEXPORT jint JNICALL Java_org_lwjgl_glfw_Ps4JavaFrame_closeDevices(JNIEnv* env,jclass cls){
    (void)cls;if(_glfw.initialized)return EBUSY;
    if(!configured || !attempted)return ENODEV;
    if(owner!=env)return EPERM;
    if(closed)return close_code;
    if(!close_attempted){final_devices=ps4java_glfw_device_stats();close_attempted=1;}
    close_code=source.close(source.context);closed=close_code==0;return close_code;
}
int64_t ps4java_java_frame_metric(int item){
    if(!configured)return -ENODEV;
    Ps4JavaGlfwDeviceStats d=close_attempted?final_devices:ps4java_glfw_device_stats();
    switch(item){
        case 0:return source.hardware;case 1:return opened;case 2:return install_code;case 3:return close_code;
        case 4:return d.presented_frames;case 5:return d.presentation_errors;case 6:return d.last_present_code;
        case 7:return d.pad_errors;case 8:return d.connections;
        default:return item>=100 && item<=107?source.metric(source.context,item):-EINVAL;
    }
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_glfw_Ps4JavaFrame_metric(JNIEnv* env,jclass cls,jint item){
    (void)env;(void)cls;return (jlong)ps4java_java_frame_metric(item);
}
