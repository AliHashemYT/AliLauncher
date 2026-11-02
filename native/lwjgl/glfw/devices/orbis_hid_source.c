#include "orbis_hid_source.h"
#include "orbis_mouse_abi.h"
#include <stdbool.h>
#include <orbis/Keyboard.h>
#ifdef PS4JAVA_GLFW_PLATFORM_REFERENCE
#include "clock_reference_api.h"
#else
#include <orbis/libkernel.h>
#endif
#include <errno.h>
#include <string.h>
#include <stddef.h>
_Static_assert(sizeof(OrbisKeyboardData)==96 && offsetof(OrbisKeyboardData,keycodes)==32,"public keyboard ABI");
static int intact(const uint8_t* a,const uint8_t* b){for(int i=0;i<32;++i)if(a[i]!=0xa5 || b[i]!=0xa5)return 0;return 1;}
int ps4java_glfw_read_orbis_keyboard(void* context,Ps4JavaKeyboardSample* output){
    if(!context || !output)return EINVAL;
    memset(output,0,sizeof(*output));Ps4JavaHidSource* source=context;
    if(source->keyboard_handle<0)return ENODEV;
    struct {uint8_t before[32];OrbisKeyboardData data;uint8_t after[32];} block;
    memset(&block,0,sizeof(block));memset(block.before,0xa5,32);memset(block.after,0xa5,32);
    int code=sceKeyboardReadState(source->keyboard_handle,&block.data);
    if(!intact(block.before,block.after))return EOVERFLOW;
    if(code<0)return code;
    if(block.data.nkeys<0 || block.data.nkeys>32 || block.data.mods>255 || block.data.locks>7)return EPROTO;
    output->count=(unsigned)block.data.nkeys;output->modifiers=block.data.mods;output->locks=block.data.locks;
    memcpy(output->usages,block.data.keycodes,sizeof(output->usages));output->connected=1;
    output->received_micros=sceKernelGetProcessTime();return 0;
}
int ps4java_glfw_read_orbis_mouse(void* context,Ps4JavaMouseBatch* output){
    if(!context || !output)return EINVAL;
    memset(output,0,sizeof(*output));Ps4JavaHidSource* source=context;
    if(source->mouse_handle<0)return ENODEV;
    struct {uint8_t before[32];Ps4JavaNativeMouseData data[8];uint8_t after[32];} block;
    memset(&block,0,sizeof(block));memset(block.before,0xa5,32);memset(block.after,0xa5,32);
    int count=sceMouseRead(source->mouse_handle,block.data,8);
    if(!intact(block.before,block.after))return EOVERFLOW;
    if(count<0)return count;if(count>8)return EPROTO;
    output->count=(unsigned)count;output->received_micros=sceKernelGetProcessTime();
    for(int i=0;i<count;++i){
        const Ps4JavaNativeMouseData* in=&block.data[i];Ps4JavaMouseEvent* out=&output->events[i];
        out->connected=in->connected!=0;out->buttons=in->buttons;out->dx=in->dx;out->dy=in->dy;out->wheel=in->wheel;out->tilt=in->tilt;
    }
    return 0;
}
int ps4java_glfw_orbis_key_char(void* context,uint16_t usage,uint32_t mods,uint32_t locks,uint32_t* output){
    if(!context || !output || mods>255 || locks>7)return EINVAL;
    *output=0;Ps4JavaHidSource* source=context;if(source->keyboard_handle<0)return ENODEV;
    /* Commands/function/modifier keys have no printable text payload. */
    if(!((usage>=4 && usage<=39) || (usage>=44 && usage<=56) || (usage>=84 && usage<=100)))return 0;
    struct {uint8_t before[32];OrbisKeyboardKey2Char data;uint8_t after[32];} block;
    memset(&block,0,sizeof(block));memset(block.before,0xa5,32);memset(block.after,0xa5,32);
    int code=sceKeyboardGetKey2Char(source->keyboard_handle,false,locks,mods,usage,&block.data);
    if(!intact(block.before,block.after))return EOVERFLOW;if(code<0)return code;
    int cp=block.data.keycode;
    if(block.data.ok && cp>=32 && cp<=0x10ffff && !(cp>=0xd800 && cp<=0xdfff))*output=(uint32_t)cp;
    return 0;
}
