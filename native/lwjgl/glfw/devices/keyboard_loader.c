/* Bounded app-context loading; the internal Keyboard ID failed on FW 11.00. */
#include "keyboard_loader.h"
#include <orbis/Sysmodule.h>
#ifdef PS4JAVA_GLFW_PLATFORM_REFERENCE
#include "keyboard_loader_reference_api.h"
#else
#include <orbis/libkernel.h>
#endif
#include <errno.h>
#include <stdint.h>
int ps4java_glfw_load_keyboard(Ps4JavaKeyboardLoader* out,void (*trace)(const char*)){
    if(!out)return EINVAL;
    *out=(Ps4JavaKeyboardLoader){-1,-1,-1,-1};
    if(trace)trace("USB keyboard public module load");
    out->public_code=sceSysmoduleLoadModule(ORBIS_SYSMODULE_KEYBOARD);
    if(out->public_code==0){out->code=0;return 0;}
    /* This only asks the firmware's ordinary loader for one existing module.
     * No firmware binary is copied, patched, downloaded or redistributed. */
    if(trace)trace("USB keyboard fixed firmware module load");
    out->start_code=-1;
    out->kernel_handle=(int32_t)sceKernelLoadStartModule("/system/common/lib/libSceKeyboard.sprx",0,0,0,&out->start_code,0);
    if(out->kernel_handle<0){out->code=out->kernel_handle;return out->code;}
    if(out->start_code!=0){out->code=out->start_code<0?out->start_code:-EIO;return out->code;}
    out->code=0;return 0;
}
