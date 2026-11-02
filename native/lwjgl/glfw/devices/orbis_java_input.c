/* Native source ownership for Java's GLFW thread; controller handle borrowed. */
#include "java_input_session.h"
#include "orbis_pad_source.h"
#include "orbis_hid_source.h"
#include "orbis_mouse_abi.h"
#include "keyboard_loader.h"
#include <stdbool.h>
#include <orbis/Sysmodule.h>
#include <orbis/Keyboard.h>
#include <errno.h>
#include <string.h>
static struct {
    int user,pad,kinit,minit,khandle,mhandle,mmodule,kclose,mclose;
    Ps4JavaKeyboardLoader loader;
    Ps4JavaHidSource hid;
    void (*trace)(const char*);
} driver;
static void mark(const char* s){if(driver.trace)driver.trace(s);}
static int open_source(void* unused){
    (void)unused;mark("Java input native devices open");
    int code=ps4java_glfw_load_keyboard(&driver.loader,driver.trace);
    if(code)return code;
    driver.kinit=sceKeyboardInit();if(driver.kinit)return driver.kinit;
    driver.khandle=driver.hid.keyboard_handle=sceKeyboardOpen(driver.user,0,0,NULL);
    if(driver.khandle<0)return driver.khandle;
    driver.mmodule=sceSysmoduleLoadModule(ORBIS_SYSMODULE_MOUSE);if(driver.mmodule)return driver.mmodule;
    driver.minit=sceMouseInit();if(driver.minit)return driver.minit;
    Ps4JavaMouseOpenParam param={0};
    driver.mhandle=driver.hid.mouse_handle=sceMouseOpen(driver.user,0,0,&param);
    return driver.mhandle<0?driver.mhandle:0;
}
static int close_source(void* unused){
    (void)unused;mark("Java input native devices close");int code=0;
    if(driver.hid.keyboard_handle>=0){driver.kclose=sceKeyboardClose(driver.hid.keyboard_handle);driver.hid.keyboard_handle=-1;if(driver.kclose)code=driver.kclose;}
    if(driver.hid.mouse_handle>=0){driver.mclose=sceMouseClose(driver.hid.mouse_handle);driver.hid.mouse_handle=-1;if(driver.mclose && !code)code=driver.mclose;}
    mark("Java input native devices closed");return code;
}
static int64_t metric(void* unused,int item){
    (void)unused;
    switch(item){case 100:return driver.loader.code;case 101:return driver.loader.public_code;case 102:return driver.loader.kernel_handle;
        case 103:return driver.loader.start_code;case 104:return driver.kinit;case 105:return driver.khandle;case 106:return driver.mmodule;
        case 107:return driver.minit;case 108:return driver.mhandle;case 109:return driver.kclose;case 110:return driver.mclose;default:return -EINVAL;}
}
int ps4java_java_input_configure_orbis(int user,int borrowed_pad,void (*trace)(const char*)){
    if(user<0 || borrowed_pad<0)return EINVAL;
    /* Generic configuration rejects replacement while GLFW or a session lives.
     * Do this before mutating the storage borrowed by an existing session. */
    Ps4JavaJavaInputSource source={NULL,open_source,close_source,metric,
        {&driver.pad,ps4java_glfw_read_orbis_pad,ps4java_glfw_orbis_now,NULL},
        {&driver.hid,ps4java_glfw_read_orbis_keyboard,ps4java_glfw_read_orbis_mouse,ps4java_glfw_orbis_key_char,ps4java_glfw_orbis_now},1};
    int code=ps4java_java_input_configure(&source);if(code)return code;
    memset(&driver,0,sizeof(driver));driver.user=user;driver.pad=borrowed_pad;driver.trace=trace;
    driver.kinit=driver.minit=driver.khandle=driver.mhandle=driver.mmodule=driver.kclose=driver.mclose=-1;
    driver.hid.keyboard_handle=driver.hid.mouse_handle=-1;
    driver.loader=(Ps4JavaKeyboardLoader){-1,-1,-1,-1};return 0;
}
