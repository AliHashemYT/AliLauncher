/* Standalone probe log entry point; hardware deployment is a later gate. */
#include "probe.h"
#include <orbis/libkernel.h>
#include <orbis/SystemService.h>
#include <stdio.h>
#include <sys/stat.h>
#include <string.h>
static void quoted(FILE* output,const char* input){
    fputc('"',output);for(size_t i=0;i<VK_MAX_PHYSICAL_DEVICE_NAME_SIZE && input[i];++i){unsigned char c=(unsigned char)input[i];
        if(c=='"' || c=='\\'){fputc('\\',output);fputc(c,output);}else if(c>=32 && c<127)fputc(c,output);else fprintf(output,"\\u%04x",c);}
    fputc('"',output);
}
static int finish(int code){
    int returned=sceSystemServiceLoadExec("exit",NULL);
    if(returned<0)for(;;)sceKernelUsleep(100000);
    return code;
}
int main(void){
    mkdir("/data/ps4java",0700);mkdir("/data/ps4java/gpu-probe",0700);
    char path[256];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/run-%llu.json",(unsigned long long)sceKernelGetProcessTime());
    FILE* output=fopen(path,"wb");if(!output)return finish(1);
    /* The startup record is flushed before any driver call. */
    fputs("{\"schema\":1,\"status\":\"starting_native_gpu_probe\",\"consoleTested\":false,\"nativePlay\":false}\n",output);fflush(output);
    Ps4JavaGpuReport report;int code=ps4java_gpu_probe(&report);
    fclose(output);output=fopen(path,"wb");if(!output)return finish(1);
    fprintf(output,"{\"schema\":1,\"status\":\"native_gpu_probe_returned\",\"targetFirmware\":\"11.00 (user target; not automatically attested)\",\"code\":%d,\"stage\":%d,\"nativeBuild\":%s,\"deviceSelected\":%s,\"softwareRejected\":%s,\"deviceName\":",
        code,report.stage,report.native_build?"true":"false",report.device_selected?"true":"false",report.software_rejected?"true":"false");quoted(output,report.device_name);
    fprintf(output,",\"vendorId\":%u,\"deviceId\":%u,\"apiVersion\":%u,\"zinkExtensionMask\":%u,\"drawSubmitted\":%s,\"drawCompleted\":%s,\"readbackVerified\":%s,\"cleanupComplete\":%s,\"sampledRgba\":[%u,%u,%u,%u],\"videoOutPresented\":false,\"openGL32Verified\":false,\"nativePlay\":false}\n",
        report.vendor_id,report.device_id,report.api_version,report.zink_extension_mask,report.draw_submitted?"true":"false",report.draw_completed?"true":"false",
        report.readback_verified?"true":"false",report.cleanup_complete?"true":"false",report.sampled_rgba[0],report.sampled_rgba[1],report.sampled_rgba[2],report.sampled_rgba[3]);
    fclose(output);return finish(code?1:0);
}
