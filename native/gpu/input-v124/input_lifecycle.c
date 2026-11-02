/* Input ownership runs on the GLFW thread; EGL keeps the presentation route. */
#include "internal.h"
#include "input_lifecycle.h"
#include <errno.h>
#include <string.h>
static Ps4JavaJavaInputSource source;
static Ps4JavaGpuInputStats state;
static int pad_installed,hid_installed;
int ps4java_gpu_input_configure(const Ps4JavaJavaInputSource* value){
    if(_glfw.initialized || state.pending_close || state.quarantined)return EBUSY;
    if(!value || !value->open || !value->close || !value->metric ||
       !value->devices.read_pad || !value->devices.now_micros || value->devices.present_rgba ||
       !value->hid.read_keyboard || !value->hid.read_mouse || !value->hid.now_micros ||
       (value->hardware!=0 && value->hardware!=1))return EINVAL;
    source=*value;memset(&state,0,sizeof(state));state.configured=1;
    return 0;
}
int ps4java_gpu_input_start(void){
    if(!state.configured)return 0;
    if(!_glfw.initialized)return EINVAL;
    if(state.quarantined || state.pending_close)return EBUSY;
    ++state.starts;state.attempted=1;state.pending_close=1;
    state.install_code=0;state.close_code=0;pad_installed=hid_installed=0;
    memset(&state.hid,0,sizeof(state.hid));memset(&state.pad,0,sizeof(state.pad));
    state.open_code=source.open(source.context);
    if(state.open_code)return state.open_code;
    state.install_code=ps4java_glfw_install_devices(&source.devices);
    if(!state.install_code){pad_installed=1;state.install_code=ps4java_glfw_install_hid(&source.hid);}
    if(state.install_code)return state.install_code;
    hid_installed=1;
    state.active=1;return 0;
}
int ps4java_gpu_input_stop(void){
    /* Stop callbacks and destroy windows before releasing their input handles. */
    if(_glfw.initialized)return EBUSY;
    if(state.quarantined)return EBUSY;
    if(!state.pending_close)return state.quarantined?EBUSY:0;
    if(hid_installed)state.hid=ps4java_glfw_hid_stats();
    if(pad_installed)state.pad=ps4java_glfw_device_stats();
    state.close_code=source.close(source.context);++state.stops;state.active=0;
    if(state.close_code){state.quarantined=1;return state.close_code;}
    state.pending_close=0;return 0;
}
Ps4JavaGpuInputStats ps4java_gpu_input_stats(void){
    Ps4JavaGpuInputStats result=state;
    if(state.active){result.hid=ps4java_glfw_hid_stats();result.pad=ps4java_glfw_device_stats();}
    return result;
}
