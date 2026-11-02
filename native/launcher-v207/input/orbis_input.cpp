#include "input.h"
#include "orbis_hid_source.h"
#include "orbis_mouse_abi.h"
#include "keyboard_loader.h"
#ifdef ORBISCRAFT_INPUT_REFERENCE
#include "physical_reference_api.h"
#else
#include <stdbool.h>
#include <orbis/Keyboard.h>
#include <orbis/Sysmodule.h>
#include <orbis/libkernel.h>
#endif
#include <errno.h>
#include <new>

namespace orbiscraft {
// Init belongs to the process, while keyboard/mouse handles belong to each screen.
// The sign-in display and instance frontend close/reopen handles in the same image.
static bool keyboardApiInitialized=false,mouseApiInitialized=false;
struct PhysicalState {
 Ps4JavaHidSource hid={-1,-1};
 PhysicalStats statistics;
 int user=-1;
 bool keyboardInitialized=false,mouseInitialized=false;
 uint64_t keyboardRetry=0,mouseRetry=0;
};
static void noTrace(const char*){}
static void tryOpen(PhysicalState&s,uint64_t now){
 if(s.hid.keyboard_handle<0&&!s.statistics.keyboardQuarantined&&now>=s.keyboardRetry){
  s.keyboardRetry=now+2000000;++s.statistics.keyboardRetries;
  int code=0;if(!keyboardApiInitialized){Ps4JavaKeyboardLoader loader={};code=ps4java_glfw_load_keyboard(&loader,noTrace);if(!code)code=sceKeyboardInit();if(!code)keyboardApiInitialized=true;}s.keyboardInitialized=keyboardApiInitialized;
  if(!code){s.statistics.keyboardOpen=sceKeyboardOpen(s.user,0,0,nullptr);if(s.statistics.keyboardOpen>=0)s.hid.keyboard_handle=s.statistics.keyboardOpen;}
  else s.statistics.keyboardOpen=code;
 }
 if(s.hid.mouse_handle<0&&!s.statistics.mouseQuarantined&&now>=s.mouseRetry){
  s.mouseRetry=now+2000000;++s.statistics.mouseRetries;
  int code=0;if(!mouseApiInitialized){code=sceSysmoduleLoadModule(ORBIS_SYSMODULE_MOUSE);if(!code)code=sceMouseInit();if(!code)mouseApiInitialized=true;}s.mouseInitialized=mouseApiInitialized;
  if(!code){Ps4JavaMouseOpenParam param={};s.statistics.mouseOpen=sceMouseOpen(s.user,0,0,&param);if(s.statistics.mouseOpen>=0)s.hid.mouse_handle=s.statistics.mouseOpen;}
  else s.statistics.mouseOpen=code;
 }
}
int PhysicalInput::open(int user){
 if(state)return EBUSY;if(user<0)return EINVAL;
 PhysicalState*s=new(std::nothrow)PhysicalState;if(!s)return ENOMEM;
 s->user=user;state=s;tryOpen(*s,sceKernelGetProcessTime());
 // Optional HID failure never disables the separately owned DualShock 4.
 return 0;
}
static void dropKeyboard(PhysicalState&s,int reason,uint64_t now){
 if(reason==EOVERFLOW||reason==EPROTO)s.statistics.keyboardQuarantined=true;
 if(s.hid.keyboard_handle>=0){int code=sceKeyboardClose(s.hid.keyboard_handle);s.statistics.keyboardClose=code;if(!code)s.hid.keyboard_handle=-1;else s.statistics.keyboardQuarantined=true;}
 s.keyboardRetry=now+2000000;
}
static void dropMouse(PhysicalState&s,int reason,uint64_t now){
 if(reason==EOVERFLOW||reason==EPROTO)s.statistics.mouseQuarantined=true;
 if(s.hid.mouse_handle>=0){int code=sceMouseClose(s.hid.mouse_handle);s.statistics.mouseClose=code;if(!code)s.hid.mouse_handle=-1;else s.statistics.mouseQuarantined=true;}
 s.mouseRetry=now+2000000;
}
void PhysicalInput::poll(Input&model,Events&events){
 if(!state)return;auto&s=*static_cast<PhysicalState*>(state);uint64_t now=sceKernelGetProcessTime();tryOpen(s,now);
 Ps4JavaKeyboardSample keyboard={};int kc=s.hid.keyboard_handle<0?ENODEV:ps4java_glfw_read_orbis_keyboard(&s.hid,&keyboard);
 s.statistics.keyboardRead=kc;model.keyboardSample(keyboard,kc,now,ps4java_glfw_orbis_key_char,&s.hid,events);
 if(kc&&s.hid.keyboard_handle>=0)dropKeyboard(s,kc,now);
 Ps4JavaMouseBatch mouse={};int mc=s.hid.mouse_handle<0?ENODEV:ps4java_glfw_read_orbis_mouse(&s.hid,&mouse);
 s.statistics.mouseRead=mc;model.mouseSample(mouse,mc,events);
 if(mc&&s.hid.mouse_handle>=0)dropMouse(s,mc,now);
}
int PhysicalInput::close(Events*out,Input*model){
 if(out&&model)model->release(*out);if(!state)return 0;
 auto&s=*static_cast<PhysicalState*>(state);int first=0;
 if(s.hid.mouse_handle>=0){int code=sceMouseClose(s.hid.mouse_handle);s.statistics.mouseClose=code;if(!code)s.hid.mouse_handle=-1;else first=code;}
 if(s.hid.keyboard_handle>=0){int code=sceKeyboardClose(s.hid.keyboard_handle);s.statistics.keyboardClose=code;if(!code)s.hid.keyboard_handle=-1;else if(!first)first=code;}
 // Never reopen on top of a handle whose close failed.
 if(!first){delete static_cast<PhysicalState*>(state);state=nullptr;}
 return first;
}
PhysicalStats PhysicalInput::stats()const{return state?static_cast<const PhysicalState*>(state)->statistics:PhysicalStats{};}
PhysicalInput::~PhysicalInput(){close();}
}
