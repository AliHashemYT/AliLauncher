/* Ordinary public firmware device services; handles owned by the GLFW thread. */
#include "input_lifecycle.h"
#include "orbis_pad_source.h"
#include "orbis_hid_source.h"
#include "orbis_mouse_abi.h"
#include "keyboard_loader.h"
#include <stdbool.h>
#include <orbis/Pad.h>
#include <orbis/Keyboard.h>
#include <orbis/UserService.h>
#include <orbis/Sysmodule.h>
#include <errno.h>
#include <stdio.h>
extern void ps4java_gpu_trace(const char*,int,int);
static int pad=-1,user=-1,prepared,prepare_code;
static Ps4JavaHidSource hid={-1,-1};
static unsigned pad_opened,pad_closed,keyboard_opened,keyboard_closed,mouse_opened,mouse_closed;
static void mark(const char* text){(void)text;} /* Loader diagnostics use bounded operation/code records below. */
static int prepare(void){
    if(prepared)return prepare_code;
    prepared=1;int c=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_USER_SERVICE);
    ps4java_gpu_trace("gpu-input-user-module",0,c);if(c)return prepare_code=c;
    OrbisUserServiceInitializeParams param={0};param.priority=ORBIS_KERNEL_PRIO_FIFO_LOWEST;
    c=sceUserServiceInitialize(&param);ps4java_gpu_trace("gpu-input-user-init",0,c);
    /* Canonical OpenOrbis route: GetInitialUser determines service usability. */
    c=sceUserServiceGetInitialUser(&user);ps4java_gpu_trace("gpu-input-user-query",0,c);if(c || user<0)return prepare_code=c?c:EINVAL;
    c=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_PAD);
    ps4java_gpu_trace("gpu-input-pad-module",0,c);if(c)return prepare_code=c;
    c=scePadInit();ps4java_gpu_trace("gpu-input-pad-init",0,c);if(c)return prepare_code=c;
    Ps4JavaKeyboardLoader loader;c=ps4java_glfw_load_keyboard(&loader,mark);
    ps4java_gpu_trace("gpu-input-keyboard-module",0,c);if(c)return prepare_code=c;
    c=sceKeyboardInit();ps4java_gpu_trace("gpu-input-keyboard-init",0,c);if(c)return prepare_code=c;
    c=sceSysmoduleLoadModule(ORBIS_SYSMODULE_MOUSE);ps4java_gpu_trace("gpu-input-mouse-module",0,c);if(c)return prepare_code=c;
    c=sceMouseInit();ps4java_gpu_trace("gpu-input-mouse-init",0,c);return prepare_code=c;
}
static int open_source(void* unused){
    (void)unused;if(pad>=0 || hid.keyboard_handle>=0 || hid.mouse_handle>=0)return EBUSY;
    int c=prepare();if(c)return c;
    pad=scePadOpen(user,0,0,NULL);ps4java_gpu_trace("gpu-input-pad-open",0,pad);if(pad<0)return pad;++pad_opened;
    hid.keyboard_handle=sceKeyboardOpen(user,0,0,NULL);ps4java_gpu_trace("gpu-input-keyboard-open",0,hid.keyboard_handle);if(hid.keyboard_handle<0)return hid.keyboard_handle;++keyboard_opened;
    Ps4JavaMouseOpenParam param={0};hid.mouse_handle=sceMouseOpen(user,0,0,&param);ps4java_gpu_trace("gpu-input-mouse-open",0,hid.mouse_handle);if(hid.mouse_handle<0)return hid.mouse_handle;++mouse_opened;
    return 0;
}
static int close_source(void* unused){
    (void)unused;int first=0,c;
    if(hid.mouse_handle>=0){c=sceMouseClose(hid.mouse_handle);ps4java_gpu_trace("gpu-input-mouse-close",0,c);if(!c){hid.mouse_handle=-1;++mouse_closed;}else first=c;}
    if(hid.keyboard_handle>=0){c=sceKeyboardClose(hid.keyboard_handle);ps4java_gpu_trace("gpu-input-keyboard-close",0,c);if(!c){hid.keyboard_handle=-1;++keyboard_closed;}else if(!first)first=c;}
    if(pad>=0){c=scePadClose(pad);ps4java_gpu_trace("gpu-input-pad-close",0,c);if(!c){pad=-1;++pad_closed;}else if(!first)first=c;}
    return first;
}
static int64_t metric(void* p,int n){(void)p;(void)n;return -EINVAL;}
int ps4java_gpu_input_configure_orbis(void){
    Ps4JavaJavaInputSource source={NULL,open_source,close_source,metric,
        {&pad,ps4java_glfw_read_orbis_pad,ps4java_glfw_orbis_now,NULL},
        {&hid,ps4java_glfw_read_orbis_keyboard,ps4java_glfw_read_orbis_mouse,ps4java_glfw_orbis_key_char,ps4java_glfw_orbis_now},1};
    int c=ps4java_gpu_input_configure(&source);ps4java_gpu_trace("gpu-input-configured",0,c);return c;
}
void ps4java_gpu_input_json(FILE* out){
    Ps4JavaGpuInputStats s=ps4java_gpu_input_stats();
    fprintf(out,",\"gpuInput\":{\"configured\":%s,\"attempted\":%s,\"active\":%s,\"pendingClose\":%s,\"quarantined\":%s,\"openCode\":%d,\"installCode\":%d,\"closeCode\":%d,\"starts\":%u,\"stops\":%u,\"padOpened\":%u,\"padClosed\":%u,\"keyboardOpened\":%u,\"keyboardClosed\":%u,\"mouseOpened\":%u,\"mouseClosed\":%u,\"padHandle\":%d,\"keyboardHandle\":%d,\"mouseHandle\":%d,\"keyboardReads\":%u,\"mouseReads\":%u,\"padReads\":%u,\"keyboardErrors\":%u,\"mouseErrors\":%u,\"characterErrors\":%u,\"padErrors\":%u}",
        s.configured?"true":"false",s.attempted?"true":"false",s.active?"true":"false",s.pending_close?"true":"false",s.quarantined?"true":"false",s.open_code,s.install_code,s.close_code,s.starts,s.stops,pad_opened,pad_closed,keyboard_opened,keyboard_closed,mouse_opened,mouse_closed,pad,hid.keyboard_handle,hid.mouse_handle,s.hid.keyboard_reads,s.hid.mouse_reads,s.pad.pad_reads,s.hid.keyboard_errors,s.hid.mouse_errors,s.hid.character_errors,s.pad.pad_errors);
}
