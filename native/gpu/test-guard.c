/* Host checks for rejection policy only. No driver or synthetic GPU pass. */
#include "probe.h"
#include <string.h>
#include <stdio.h>
static int checks;
#define CHECK(x) do { ++checks; if(!(x)){fprintf(stderr,"GPU guard failure line %d\n",__LINE__);return 1;} } while(0)
int main(void){
    VkPhysicalDeviceProperties p;memset(&p,0,sizeof(p));p.vendorID=0x1002;p.deviceType=VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU;
    p.apiVersion=VK_API_VERSION_1_0;strcpy(p.deviceName,"PlayStation 4 Liverpool (RADV ORBIS)");
    CHECK(ps4java_gpu_hardware_identity(&p)==1);CHECK(ps4java_gpu_hardware_identity(NULL)==0);
    VkPhysicalDeviceProperties bad=p;bad.vendorID=0x10de;CHECK(!ps4java_gpu_hardware_identity(&bad));bad=p;
    bad.deviceType=VK_PHYSICAL_DEVICE_TYPE_CPU;CHECK(!ps4java_gpu_hardware_identity(&bad));bad=p;
    bad.deviceType=VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU;CHECK(!ps4java_gpu_hardware_identity(&bad));bad=p;
    bad.apiVersion=0;CHECK(!ps4java_gpu_hardware_identity(&bad));bad=p;
    strcpy(bad.deviceName,"AMD Radeon desktop");CHECK(!ps4java_gpu_hardware_identity(&bad));bad=p;
    const char* names[]={"Liverpool llvmpipe","Liverpool softpipe","Liverpool lavapipe","Liverpool LLVM","Liverpool Software"};
    for(int i=0;i<5;++i){strcpy(bad.deviceName,names[i]);CHECK(!ps4java_gpu_hardware_identity(&bad));}bad=p;
    memset(bad.deviceName,'x',sizeof(bad.deviceName));CHECK(!ps4java_gpu_hardware_identity(&bad));
    CHECK(ps4java_gpu_probe(NULL)!=0);Ps4JavaGpuReport report;memset(&report,0xa5,sizeof(report));
    CHECK(ps4java_gpu_probe(&report)!=0);CHECK(report.native_build==0 && report.device_selected==0 && report.software_rejected==1);
    CHECK(report.draw_submitted==0 && report.draw_completed==0 && report.readback_verified==0);
    CHECK(report.cleanup_complete==0 && report.stage==0 && report.device_name[0]==0);
    printf("GPU_GUARD_PASS checks=%d console=0 gpu=0\n",checks);return 0;
}
