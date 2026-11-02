/* Original JNI lifecycle around the same GLFW device/HID event dispatchers. */
#include "internal.h"
#include "java_input_session.h"
#include <jni.h>
#include <errno.h>
#include <string.h>
static Ps4JavaJavaInputSource source;
static int configured,attempted,opened,closed,install_code=-1,close_code=-1;
static Ps4JavaHidStats final_hid;
static Ps4JavaGlfwDeviceStats final_devices;
int ps4java_java_input_configure(const Ps4JavaJavaInputSource* value){
    if(_glfw.initialized || (attempted && !closed))return EBUSY;
    if(!value || !value->open || !value->close || !value->metric ||
       !value->devices.read_pad || !value->devices.now_micros ||
       !value->hid.read_keyboard || !value->hid.read_mouse || !value->hid.now_micros ||
       (value->hardware!=0 && value->hardware!=1))return EINVAL;
    source=*value;configured=1;attempted=opened=closed=0;install_code=close_code=-1;
    memset(&final_hid,0,sizeof(final_hid));memset(&final_devices,0,sizeof(final_devices));return 0;
}
JNIEXPORT jint JNICALL Java_org_lwjgl_glfw_Ps4JavaPhysicalInput_installHooks(JNIEnv* env,jclass cls){
    (void)env;(void)cls;
    if(!configured)return ENODEV;
    if(!_glfw.initialized || _glfw.platform.platformID!=GLFW_PLATFORM_NULL)return EINVAL;
    if(attempted)return EBUSY;
    attempted=1;install_code=source.open(source.context);
    if(install_code)return install_code;
    opened=1;install_code=ps4java_glfw_install_devices(&source.devices);
    if(!install_code)install_code=ps4java_glfw_install_hid(&source.hid);
    return install_code;
}
JNIEXPORT jint JNICALL Java_org_lwjgl_glfw_Ps4JavaPhysicalInput_closeDevices(JNIEnv* env,jclass cls){
    (void)env;(void)cls;
    if(_glfw.initialized)return EBUSY; /* callbacks must stop before native handles close */
    if(!configured || !attempted)return ENODEV;
    if(closed)return close_code;
    final_hid=ps4java_glfw_hid_stats();final_devices=ps4java_glfw_device_stats();
    close_code=source.close(source.context);closed=1;return close_code;
}
int64_t ps4java_java_input_metric(int item){
    if(!configured)return -ENODEV;
    Ps4JavaHidStats h=closed?final_hid:ps4java_glfw_hid_stats();
    Ps4JavaGlfwDeviceStats d=closed?final_devices:ps4java_glfw_device_stats();
    switch(item){
        case 0:return source.hardware;case 1:return opened;case 2:return install_code;case 3:return close_code;
        case 4:return h.movement_mask;case 5:return h.mouse_press_mask;
        case 6:return h.key_events;case 7:return h.character_events;case 8:return h.mouse_events;case 9:return h.scroll_events;
        case 10:return h.keyboard_errors;case 11:return h.mouse_errors;case 12:return h.character_errors;case 13:return h.stale_samples;
        case 14:return h.last_keyboard_code;case 15:return h.last_mouse_code;case 16:return h.last_character_code;
        case 17:return d.pad_errors;case 18:return d.connections;
        default:return item>=100 && item<=110?source.metric(source.context,item):-EINVAL;
    }
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_glfw_Ps4JavaPhysicalInput_metric(JNIEnv* env,jclass cls,jint item){
    (void)env;(void)cls;return (jlong)ps4java_java_input_metric(item);
}
