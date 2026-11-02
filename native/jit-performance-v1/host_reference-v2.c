#include "proof.h"
#include <windows.h>
#include <excpt.h>
#include <errno.h>
#include <assert.h>
#include <stdlib.h>
static int mode,protect_calls,unmap_calls,guarded,executions;
static void* allocation;static size_t allocation_bytes;
static void* map_rw(size_t bytes,int* code){if(mode==1){*code=ENOMEM;return 0;}allocation=VirtualAlloc(0,bytes,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);allocation_bytes=bytes;*code=allocation?0:ENOMEM;return allocation;}
static int protect(void*p,size_t bytes,int flags){assert(p==allocation&&bytes==allocation_bytes);++protect_calls;if(mode==2&&flags==5)return EACCES;DWORD old;return VirtualProtect(p,bytes,flags==5?PAGE_EXECUTE_READ:PAGE_READWRITE,&old)?0:EIO;}
static int query(void*p,void**begin,void**end,int32_t* flags){assert(p==allocation);MEMORY_BASIC_INFORMATION info;assert(VirtualQuery(p,&info,sizeof(info))==sizeof(info));*begin=info.BaseAddress;*end=(char*)info.BaseAddress+info.RegionSize;*flags=info.Protect==PAGE_EXECUTE_READ?5:3;if(mode==3)begin[3]=(void*)(uintptr_t)1;return 0;}
static int unmap(void*p,size_t bytes){assert(p==allocation&&bytes==allocation_bytes);++unmap_calls;int ok=VirtualFree(p,0,MEM_RELEASE);allocation=0;return ok?0:EIO;}
static uint64_t clock_us(void){LARGE_INTEGER f,v;QueryPerformanceFrequency(&f);QueryPerformanceCounter(&v);return (uint64_t)(v.QuadPart*1000000/f.QuadPart);}
static int begin_guard(void*p,size_t bytes){assert(!guarded&&p>allocation&&bytes<allocation_bytes);if(mode==4)return EBUSY;guarded=1;return 0;}
static int end_guard(void){assert(guarded);guarded=0;return mode==6?EIO:0;}
typedef uint64_t(__attribute__((sysv_abi))*Kernel)(uint64_t,uint64_t,const uint64_t*);
static int execute(void*p,uint64_t seed,uint64_t count,const uint64_t* data,uint64_t* value,int* fault){
 assert(guarded);++executions;if(mode==5){*fault=4;return EFAULT;}
 void* illegal=0;if(mode==7){illegal=VirtualAlloc(0,4096,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);assert(illegal);((unsigned char*)illegal)[0]=0x0f;((unsigned char*)illegal)[1]=0x0b;DWORD old;assert(VirtualProtect(illegal,4096,PAGE_EXECUTE_READ,&old));p=illegal;}
 int code=0;__try {*value=((Kernel)p)(seed,count,data);*fault=0;}
 __except(EXCEPTION_EXECUTE_HANDLER){*fault=(int)GetExceptionCode();code=EFAULT;}
 if(illegal)assert(VirtualFree(illegal,0,MEM_RELEASE));return code;
}
int main(int argc,char**argv){assert(argc==2);mode=atoi(argv[1]);Ps4JavaJitProofReport report;Ps4JavaJitProofOps ops={map_rw,protect,query,unmap,clock_us,begin_guard,execute,end_guard};errno=75;int code=ps4java_jit_proof_run(&report,&ops,0);assert(errno==75);assert(!guarded&&!allocation);assert(unmap_calls==(mode==1?0:1));assert(protect_calls==(mode==1?0:2));if(!mode){assert(!code&&report.checks==100&&report.executions==121&&report.generated_code_executed&&report.code_unchanged&&report.data_canaries);}else assert(code);fputs("{\"hostOnly\":true",stdout);ps4java_jit_proof_json(stdout,&report);puts("}");return 0;}
