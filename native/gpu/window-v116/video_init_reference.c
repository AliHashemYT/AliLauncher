#include <orbis/Sysmodule.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern int ps4java_gpu_video_initialize(void);
static uint32_t response;static int events,calls,checks;
#define CHECK(x) do {++checks;if(!(x))abort();}while(0)
uint32_t sceSysmoduleLoadModuleInternal(enum OrbisSysModuleInternal module){
    CHECK(module==ORBIS_SYSMODULE_INTERNAL_VIDEO_OUT && (uint32_t)module==0x80000022U);
    CHECK(events==1 && calls==0);++calls;return response;
}
void ps4java_gpu_trace(const char* name,int stage,int code){
    CHECK(stage==0);CHECK(events<2);
    CHECK(!strcmp(name,events?"videoout-module-init":"videoout-module-before-init"));
    CHECK(code==(events?(int32_t)response:0));++events;
}
int main(void){
    const uint32_t values[]={0,0x80010002U,UINT32_MAX,7};
    for(unsigned i=0;i<sizeof(values)/sizeof(values[0]);++i){response=values[i];events=calls=0;
        CHECK(ps4java_gpu_video_initialize()==(int32_t)response);CHECK(events==2 && calls==1);}
    printf("{\"status\":\"passed_actual_video_service_initialization_reference\",\"cases\":4,\"checks\":%d,\"consoleTested\":false}\n",checks);
    return 0;
}
