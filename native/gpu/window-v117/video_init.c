/* Match the explicit service load in the working native diagnostics renderer. */
#include <orbis/Sysmodule.h>
#include <stdint.h>
extern void ps4java_gpu_trace(const char*,int,int);
int ps4java_gpu_video_initialize(void){
    ps4java_gpu_trace("videoout-module-before-init",0,0);
    int32_t code=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_VIDEO_OUT);
    ps4java_gpu_trace("videoout-module-init",0,code);
    return code;
}
