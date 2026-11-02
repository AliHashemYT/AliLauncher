/* Public SDK call contracts with supplied outcomes, not console execution. */
#include "keyboard_loader.h"
#include "keyboard_loader_reference_api.h"
#include <orbis/Sysmodule.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
static int checks,public_code,kernel_handle,start_code,kernel_calls,public_calls;
static void require(int value,const char* name){++checks;if(!value){fprintf(stderr,"FAIL %s\n",name);exit(1);}}
int32_t sceSysmoduleLoadModule(enum OrbisSysModule id){require(id==ORBIS_SYSMODULE_KEYBOARD,"public keyboard ID");++public_calls;return public_code;}
uint32_t sceKernelLoadStartModule(const char* path,size_t args,const void* argp,uint32_t flags,void* result,void* options){
    ++kernel_calls;require(!strcmp(path,"/system/common/lib/libSceKeyboard.sprx") && !args && !argp && !flags && !options,"one fixed firmware path");
    require(result!=NULL,"module start result requested");*(int*)result=start_code;return (uint32_t)kernel_handle;
}
int main(void){
    Ps4JavaKeyboardLoader report;
    require(ps4java_glfw_load_keyboard(NULL,NULL)==EINVAL && !public_calls && !kernel_calls,"missing report rejected");
    require(ps4java_glfw_load_keyboard(&report,NULL)==0 && report.public_code==0 && report.kernel_handle==-1 && !kernel_calls,"public success needs no kernel fallback");
    public_code=(int32_t)0x805a1000;kernel_handle=7788;
    require(ps4java_glfw_load_keyboard(&report,NULL)==0 && report.public_code==public_code && report.kernel_handle==7788 && report.start_code==0 && kernel_calls==1,"ordinary firmware loader fallback");
    kernel_handle=-ENOENT;require(ps4java_glfw_load_keyboard(&report,NULL)==-ENOENT && report.code==-ENOENT,"missing firmware module preserved");
    kernel_handle=7788;start_code=-EIO;require(ps4java_glfw_load_keyboard(&report,NULL)==-EIO && report.code==-EIO,"failed module start preserved");
    start_code=1;require(ps4java_glfw_load_keyboard(&report,NULL)==-EIO && report.start_code==1,"nonzero positive start is not ready");
    public_code=0;require(ps4java_glfw_load_keyboard(&report,NULL)==0 && report.kernel_handle==-1 && report.start_code==-1,"next attempt resets prior failure fields");
    printf("KEYBOARD_LOADER_REFERENCE_PASS checks=%d hardware=0\n",checks);return 0;
}
