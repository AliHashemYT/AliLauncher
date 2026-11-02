#include "orbis_pad_source.h"
#include <orbis/Pad.h>
#ifdef PS4JAVA_GLFW_PLATFORM_REFERENCE
#include "clock_reference_api.h"
#else
#include <orbis/libkernel.h>
#endif
#include <errno.h>
#include <string.h>
uint64_t ps4java_glfw_orbis_now(void* unused){(void)unused;return sceKernelGetProcessTime();}
int ps4java_glfw_read_orbis_pad(void* handle_pointer,Ps4JavaPadSample* output) {
    if(!handle_pointer || !output)return EINVAL;
    memset(output,0,sizeof(*output));int handle=*(const int*)handle_pointer;
    if(handle<0)return ENODEV;
    OrbisPadData pad;memset(&pad,0,sizeof(pad));int code=scePadReadState(handle,&pad);
    if(code<0)return code;
    output->buttons=pad.buttons;output->connected=pad.connected;
    output->sticks[0]=pad.leftStick.x;output->sticks[1]=pad.leftStick.y;
    output->sticks[2]=pad.rightStick.x;output->sticks[3]=pad.rightStick.y;
    output->triggers[0]=pad.analogButtons.l2;output->triggers[1]=pad.analogButtons.r2;
    output->received_micros=sceKernelGetProcessTime();return 0;
}
