#include "input.h"
#include "orbis_hid_source.h"
#include "orbis_mouse_abi.h"
#include "keyboard_loader.h"
#include "physical_reference_api.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
using namespace orbiscraft;
static uint64_t now=1;static int keyboardOpenCalls,mouseOpenCalls,keyboardCloseCalls,mouseCloseCalls;
static int keyboardInitCalls,mouseInitCalls;
static bool unplug=false,overflow=false,badClose=false,reportedMouse=false;
extern "C" {
int32_t sceKeyboardInit(){return ++keyboardInitCalls==1?0:-EBUSY;}
int32_t sceKeyboardOpen(int32_t user,int32_t,int32_t,void*){assert(user==7);return ++keyboardOpenCalls==1?-ENODEV:10;}
int32_t sceKeyboardClose(int32_t h){assert(h==10);++keyboardCloseCalls;return badClose?-EIO:0;}
int32_t sceSysmoduleLoadModule(uint16_t){return 0;}
uint64_t sceKernelGetProcessTime(){return now;}
int32_t sceMouseInit(){return ++mouseInitCalls==1?0:-EBUSY;}
int32_t sceMouseOpen(int32_t user,int32_t,int32_t,const Ps4JavaMouseOpenParam*){assert(user==7);++mouseOpenCalls;return 11;}
int32_t sceMouseClose(int32_t h){assert(h==11);++mouseCloseCalls;return 0;}
int ps4java_glfw_load_keyboard(Ps4JavaKeyboardLoader*out,void(*)(const char*)){memset(out,0,sizeof(*out));return 0;}
int ps4java_glfw_read_orbis_keyboard(void*context,Ps4JavaKeyboardSample*out){
 assert(static_cast<Ps4JavaHidSource*>(context)->keyboard_handle==10);memset(out,0,sizeof(*out));
 if(overflow)return EOVERFLOW;if(unplug)return -ENODEV;
 out->connected=1;out->count=1;out->usages[0]=4;out->received_micros=now;return 0;
}
int ps4java_glfw_read_orbis_mouse(void*context,Ps4JavaMouseBatch*out){
 assert(static_cast<Ps4JavaHidSource*>(context)->mouse_handle==11);memset(out,0,sizeof(*out));
 if(!reportedMouse){reportedMouse=true;out->count=1;out->events[0].connected=true;out->events[0].buttons=1;}return 0;
}
int ps4java_glfw_orbis_key_char(void*,uint16_t,uint32_t,uint32_t,uint32_t*out){*out='a';return 0;}
}
static unsigned count(const Events&e,EventType t){unsigned n=0;for(unsigned i=0;i<e.count;i++)n+=e.items[i].type==t;return n;}
int main(){
 PhysicalInput physical;Input model;Events events;
 assert(physical.open(-1)==EINVAL);assert(!physical.open(7));assert(physical.open(7)==EBUSY);
 assert(keyboardOpenCalls==1&&mouseOpenCalls==1);
 physical.poll(model,events);assert(!model.keyboardConnected()&&model.mouseConnected()&&count(events,PointerDown)==1);
 now=1000000;events.clear();physical.poll(model,events);assert(keyboardOpenCalls==1); // Bounded retry.
 now=2000002;events.clear();physical.poll(model,events);assert(keyboardOpenCalls==2&&model.keyboardConnected()&&count(events,Text)==1);
 unplug=true;now+=1000;events.clear();physical.poll(model,events);assert(count(events,KeyUp)==1&&keyboardCloseCalls==1&&!model.keyboardConnected());
 unplug=false;now+=2000001;events.clear();physical.poll(model,events);assert(keyboardOpenCalls==3&&count(events,Text)==1); // Real reconnect reopening route.
 overflow=true;now+=1000;events.clear();physical.poll(model,events);assert(physical.stats().keyboardQuarantined&&keyboardCloseCalls==2&&count(events,KeyUp)==1);
 now+=2000001;events.clear();physical.poll(model,events);assert(keyboardOpenCalls==3); // Canary/ABI fault may not retry.
 events.clear();assert(!physical.close(&events,&model));assert(mouseCloseCalls==1&&count(events,PointerUp)==1);
 // Failed close is retained and quarantined, never overwritten by a fresh handle.
 overflow=false;unplug=false;assert(!physical.open(7));now+=2000001;events.clear();physical.poll(model,events);badClose=true;unplug=true;now+=1000;events.clear();physical.poll(model,events);
 assert(physical.stats().keyboardQuarantined);int opens=keyboardOpenCalls;now+=4000000;physical.poll(model,events);assert(opens==keyboardOpenCalls);
 assert(physical.close()==-EIO);badClose=false;assert(!physical.close());
 assert(keyboardInitCalls==1&&mouseInitCalls==1);
 puts("PHYSICAL_INPUT_REFERENCE_PASS real_adapter_optional_device_partial_open_bounded_retry_release_hotplug_abi_quarantine_failed_close_ownership=true");
}
