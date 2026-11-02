/* Production Orbis source with supplied public firmware calls on PC. */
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
#include <stdlib.h>
#include <string.h>
extern int ps4java_gpu_input_configure_orbis(void);
extern void ps4java_gpu_input_json(FILE*);
static Ps4JavaJavaInputSource saved;
static int mode,calls,closes,checks;
static int check_call(void){++calls;return calls==mode?-EIO:0;}
static void check(int good){++checks;if(!good){fprintf(stderr,"source check %d mode %d calls %d\n",checks,mode,calls);exit(1);}}
void ps4java_gpu_trace(const char* op,int stage,int code){check(strncmp(op,"gpu-input-",10)==0&&stage==0);(void)code;}
int ps4java_gpu_input_configure(const Ps4JavaJavaInputSource* s){saved=*s;return 0;}
Ps4JavaGpuInputStats ps4java_gpu_input_stats(void){return (Ps4JavaGpuInputStats){0};}
uint32_t sceSysmoduleLoadModuleInternal(enum OrbisSysModuleInternal id){(void)id;return check_call();}
int32_t sceSysmoduleLoadModule(enum OrbisSysModule id){(void)id;return check_call();}
int32_t sceUserServiceInitialize(void* p){check(p!=NULL);return check_call();}
int32_t sceUserServiceGetInitialUser(int32_t* u){*u=17;return check_call();}
int32_t scePadInit(void){return check_call();}
int32_t sceKeyboardInit(void){return check_call();}
int32_t sceMouseInit(void){return check_call();}
int ps4java_glfw_load_keyboard(Ps4JavaKeyboardLoader* l,void (*trace)(const char*)){*l=(Ps4JavaKeyboardLoader){0};trace("supplied loader");return check_call();}
int32_t scePadOpen(int32_t u,int32_t t,int32_t i,void* p){check(u==17&&!t&&!i&&!p);return check_call()?-EIO:101;}
int32_t sceKeyboardOpen(int32_t u,int32_t t,int32_t i,void* p){check(u==17&&!t&&!i&&!p);return check_call()?-EIO:102;}
int sceMouseOpen(int u,int t,int i,const Ps4JavaMouseOpenParam* p){check(u==17&&!t&&!i&&p);return check_call()?-EIO:103;}
static int close_handle(int h,int expected){check(h==expected);++closes;return mode==100+expected?-EIO:0;}
int32_t scePadClose(int32_t h){return close_handle(h,101);}
int32_t sceKeyboardClose(int32_t h){return close_handle(h,102);}
int sceMouseClose(int h){return close_handle(h,103);}
uint64_t ps4java_glfw_orbis_now(void* p){(void)p;return 1;}
int ps4java_glfw_read_orbis_pad(void* p,Ps4JavaPadSample* o){(void)p;(void)o;return 0;}
int ps4java_glfw_read_orbis_keyboard(void* p,Ps4JavaKeyboardSample* o){(void)p;(void)o;return 0;}
int ps4java_glfw_read_orbis_mouse(void* p,Ps4JavaMouseBatch* o){(void)p;(void)o;return 0;}
int ps4java_glfw_orbis_key_char(void* p,uint16_t u,uint32_t m,uint32_t l,uint32_t* o){(void)p;(void)u;(void)m;(void)l;(void)o;return 0;}
int main(int argc,char** argv){
    mode=argc>1?atoi(argv[1]):0;check(!ps4java_gpu_input_configure_orbis());check(saved.hardware==1&&!saved.devices.present_rgba);
    int code=saved.open(saved.context);check((mode>=1&&mode<=12&&mode!=2)?code==-EIO:code==0);
    int close=saved.close(saved.context);check(mode>=201?close==-EIO:close==0);
    if(!mode || mode==2){int before=calls;check(!saved.open(saved.context)&&calls==before+3);check(!saved.close(saved.context)&&closes==6);}
    if(mode>=201){check(saved.open(saved.context)==EBUSY);mode=0;check(!saved.close(saved.context));}
    FILE* f=tmpfile();check(f!=NULL);ps4java_gpu_input_json(f);check(ftell(f)>300);fclose(f);
    printf("{\"status\":\"passed_production_orbis_input_source_reference\",\"checks\":%d,\"firmwareSupplied\":true}\n",checks);return 0;
}
