#include <stdbool.h>
#include <orbis/Keyboard.h>
#include "orbis_hid_source.h"
#include "orbis_mouse_abi.h"
#include "clock_reference_api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
static int checks,kcode,mcount,ccode,koverflow,moverflow;
static uint64_t micros=10000;
static OrbisKeyboardData keyboard;
static Ps4JavaNativeMouseData mouse[8];
static OrbisKeyboardKey2Char character;
static void require(int value,const char* name){++checks;if(!value){fprintf(stderr,"FAIL %s\n",name);exit(1);}}
uint64_t sceKernelGetProcessTime(void){return micros;}
int32_t sceKeyboardReadState(int32_t handle,OrbisKeyboardData* out){require(handle==7,"keyboard native handle");*out=keyboard;if(koverflow)((uint8_t*)out)[sizeof(*out)]=0;return kcode;}
int32_t sceKeyboardGetKey2Char(int32_t handle,bool option,int32_t locks,int32_t mods,int32_t key,OrbisKeyboardKey2Char* out){
    require(handle==7 && !option && locks==2 && mods==2 && key==4,"native char conversion arguments");*out=character;return ccode;
}
int32_t sceMouseRead(int32_t handle,Ps4JavaNativeMouseData* out,int32_t count){require(handle==8 && count==8,"mouse bounded native read");if(mcount>=0 && mcount<=8)memcpy(out,mouse,mcount*sizeof(*out));if(moverflow)((uint8_t*)out)[8*sizeof(*out)]=0;return mcount;}
int main(void){
    Ps4JavaHidSource source={7,8};Ps4JavaKeyboardSample k;Ps4JavaMouseBatch m;uint32_t cp;
    require(ps4java_glfw_read_orbis_keyboard(NULL,&k)==EINVAL && ps4java_glfw_read_orbis_mouse(NULL,&m)==EINVAL,"missing source rejected");
    source.keyboard_handle=-1;require(ps4java_glfw_read_orbis_keyboard(&source,&k)==ENODEV,"invalid keyboard handle");source.keyboard_handle=7;
    keyboard.nkeys=2;keyboard.keycodes[0]=26;keyboard.keycodes[1]=4;keyboard.mods=2;keyboard.locks=2;
    require(ps4java_glfw_read_orbis_keyboard(&source,&k)==0 && k.count==2 && k.connected && k.usages[0]==26 && k.usages[1]==4 && k.modifiers==2 && k.locks==2 && k.received_micros==micros,"actual keyboard ABI conversion");
    kcode=-EIO;require(ps4java_glfw_read_orbis_keyboard(&source,&k)==-EIO && !k.connected && k.count==0,"keyboard error clears state");kcode=0;
    keyboard.nkeys=33;require(ps4java_glfw_read_orbis_keyboard(&source,&k)==EPROTO,"oversized native key count");keyboard.nkeys=-1;require(ps4java_glfw_read_orbis_keyboard(&source,&k)==EPROTO,"negative native key count");keyboard.nkeys=0;
    koverflow=1;require(ps4java_glfw_read_orbis_keyboard(&source,&k)==EOVERFLOW,"keyboard ABI canary");koverflow=0;
    character.ok=1;character.keycode='A';require(ps4java_glfw_orbis_key_char(&source,4,2,2,&cp)==0 && cp=='A',"native printable char");
    character.keycode=0xd800;require(ps4java_glfw_orbis_key_char(&source,4,2,2,&cp)==0 && cp==0,"native surrogate rejected");
    ccode=-EIO;require(ps4java_glfw_orbis_key_char(&source,4,2,2,&cp)==-EIO && cp==0,"native char error");ccode=0;
    require(ps4java_glfw_orbis_key_char(&source,58,2,2,&cp)==0 && cp==0,"function key no text");
    source.mouse_handle=-1;require(ps4java_glfw_read_orbis_mouse(&source,&m)==ENODEV,"invalid mouse handle");source.mouse_handle=8;
    mcount=2;mouse[0]=(Ps4JavaNativeMouseData){.connected=1,.buttons=1,.dx=4,.dy=-7};mouse[1]=(Ps4JavaNativeMouseData){.connected=1,.buttons=0,.wheel=1,.tilt=-1};
    require(ps4java_glfw_read_orbis_mouse(&source,&m)==0 && m.count==2 && m.events[0].buttons==1 && m.events[1].buttons==0 && m.events[0].dx==4 && m.events[0].dy==-7 && m.events[1].wheel==1 && m.events[1].tilt==-1,"mouse ordered batch conversion");
    mcount=0;require(ps4java_glfw_read_orbis_mouse(&source,&m)==0 && m.count==0 && m.received_micros==micros,"idle mouse queue has no invented movement");
    mcount=9;require(ps4java_glfw_read_orbis_mouse(&source,&m)==EPROTO,"oversized mouse count");
    mcount=-EIO;require(ps4java_glfw_read_orbis_mouse(&source,&m)==-EIO && m.count==0,"native mouse error clears batch");
    mcount=0;moverflow=1;require(ps4java_glfw_read_orbis_mouse(&source,&m)==EOVERFLOW,"mouse ABI canary");
    printf("GLFW_HID_SOURCE_REFERENCE_PASS checks=%d physicalUSB=0\n",checks);return 0;
}
