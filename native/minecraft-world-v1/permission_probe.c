#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#if defined(__ORBIS__)
#include <pthread.h>
#include <orbis/libkernel.h>
#endif
extern void* mmap(void*,size_t,int,int,int,int64_t);
extern int mprotect(void*,size_t,int);
extern int munmap(void*,size_t);
extern int ps4java_permission_query(void*,void**,void**,int32_t*) __asm__("sceKernelQueryMemoryProtection");
static struct {int mmap_code,rx_code,query_code,restore_code,unmap_code,canaries,contains,protection,cpu_mode;uint64_t affinity;int affinity_canaries;} result={.mmap_code=-1,.rx_code=-1,.query_code=-1,.restore_code=-1,.unmap_code=-1,.cpu_mode=-1};
void ps4java_permission_probe(void){
 const uint64_t guard=UINT64_C(0xa531be247be8155c);const size_t bytes=16384;int saved=errno;
 #if defined(__ORBIS__)
 result.cpu_mode=sceKernelGetCpumode();
 struct {uint64_t before,mask,after;} affinity={guard,0,guard};scePthreadGetaffinity(pthread_self(),&affinity.mask);result.affinity_canaries=affinity.before==guard&&affinity.after==guard;
 if(result.affinity_canaries&&affinity.mask&&!(affinity.mask&~UINT64_C(255)))result.affinity=affinity.mask;
 #endif
 errno=0;void* p=mmap(0,bytes,3,0x1002,-1,0);result.mmap_code=p==(void*)(uintptr_t)UINTPTR_MAX||!p?(errno?errno:ENOMEM):0;
 if(!result.mmap_code){
  const unsigned char code[]={0xb8,42,0,0,0,0xc3};memcpy(p,code,sizeof(code));
  errno=0;result.rx_code=mprotect(p,bytes,5);if(result.rx_code)result.rx_code=errno?errno:EIO;
  if(!result.rx_code){struct{uint64_t before;void* start;void* end;int32_t protection;uint32_t padding;uint64_t after;} q={guard,0,0,0,0x12345678,guard};result.query_code=ps4java_permission_query(p,&q.start,&q.end,&q.protection);result.canaries=q.before==guard&&q.after==guard&&q.padding==0x12345678;
   result.contains=result.canaries&&!result.query_code&&(uintptr_t)q.start<=(uintptr_t)p&&(uintptr_t)p+sizeof(code)<=(uintptr_t)q.end;result.protection=result.contains?q.protection:0;
  }
  errno=0;result.restore_code=mprotect(p,bytes,3);if(result.restore_code)result.restore_code=errno?errno:EIO;
  errno=0;result.unmap_code=munmap(p,bytes);if(result.unmap_code)result.unmap_code=errno?errno:EIO;
 }
 errno=saved;
}
void ps4java_permission_json(FILE* f){fprintf(f,",\"executionPermissionProbe\":{\"mappedRwCode\":%d,\"transitionRxCode\":%d,\"queryCode\":%d,\"queryCanaries\":%s,\"queryContainsCode\":%s,\"observedProtection\":%d,\"restoreRwCode\":%d,\"unmapCode\":%d,\"generatedCodeExecuted\":false,\"jitAvailable\":false,\"cpuModeRaw\":%d,\"threadAffinityMaskObserved\":%llu,\"affinityCanaries\":%s,\"cpuAffinityChanged\":false}",result.mmap_code,result.rx_code,result.query_code,result.canaries?"true":"false",result.contains?"true":"false",result.protection,result.restore_code,result.unmap_code,result.cpu_mode,(unsigned long long)result.affinity,result.affinity_canaries?"true":"false");}
