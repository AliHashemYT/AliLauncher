#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include "runtime_host.h"
extern "C" int32_t sceKernelQueryMemoryProtection(void*,void**,void**,int32_t*);
extern "C" unsigned long long ps4java_gpu_nio_run_id(void);
#include "identity.h"
extern "C" int ps4java_c1_codecache_preflight(void){
  const size_t bytes=16*1024*1024;const uint64_t guard=UINT64_C(0x6f1834a5b7c290ed);
  void* memory=ps4j_reserve(bytes);int code=memory?0:(errno?errno:ENOMEM),protect=-1,restore=-1,release=-1,query[2]={-1,-1},observed[2]={-1,-1};bool canary=true,contains=true;
  if(!code){protect=ps4j_protect(memory,bytes,1,1,1);if(protect)code=protect;}
  if(!code)for(unsigned i=0;i<2;++i){
    struct {uint64_t before;void* start;void* end;int32_t mode;uint32_t padding;uint64_t after;} box={guard,0,0,-1,0xa5a5a5a5,guard};
    void* address=(char*)memory+(i?bytes-ps4j_page_size():0);query[i]=sceKernelQueryMemoryProtection(address,&box.start,&box.end,&box.mode);observed[i]=box.mode;
    canary=canary&&box.before==guard&&box.after==guard&&box.padding==0xa5a5a5a5;
    contains=contains&&(uintptr_t)box.start<=(uintptr_t)address&&(uintptr_t)box.end>(uintptr_t)address;
    if(query[i]||!canary||!contains||box.mode!=7)code=query[i]?query[i]:EPROTO;
  }
  if(memory){restore=ps4j_protect(memory,bytes,1,1,0);release=ps4j_release(memory,bytes);if(!code&&(restore||release))code=restore?restore:release;}
  char path[288];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v165-%llu-codecache.json",ps4java_gpu_nio_run_id());FILE* f=fopen(path,"wb");
  if(!f)return code?code:EIO;
  fprintf(f,"{\"appVersion\":\"1.65\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"probe\":\"isolated_C1_codecache_policy\",\"bytes\":%llu,\"code\":%d,\"protectCode\":%d,\"queryCodes\":[%d,%d],\"observedModes\":[%d,%d],\"canaries\":%s,\"containsQueriedPages\":%s,\"restoreCode\":%d,\"releaseCode\":%d,\"javaHeapExecutable\":false,\"generatedCodeExecutedByThisTest\":false}\n",PS4JAVA_GPU_BUILD_ID,ps4java_gpu_nio_run_id(),(unsigned long long)bytes,code,protect,query[0],query[1],observed[0],observed[1],canary?"true":"false",contains?"true":"false",restore,release);
  if(fflush(f)&&!code)code=EIO;if(fclose(f)&&!code)code=EIO;return code;
}
