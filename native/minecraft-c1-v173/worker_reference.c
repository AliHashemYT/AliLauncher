/* Test the actual extracted worker body, with deterministic platform replies.
 * This tests mode dispatch and failure propagation, not firmware/JVM behavior. */
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include <stdatomic.h>
typedef int pthread_attr_t;
typedef uintptr_t pthread_t;
typedef struct { int native_build,device_selected,software_rejected,readback_verified,
    cleanup_complete; unsigned vendor_id,device_id; int stage; } Ps4JavaGpuReport;
typedef struct { int unused; } Ps4JavaEglReport, Ps4JavaGpuWindowReport;
enum { STACK_BYTES=8*1024*1024 };
static int developer, failure, checks, worker_code, stack_code;
static size_t stack_bytes;
static _Atomic int worker_done;
static Ps4JavaGpuReport native_result;
static Ps4JavaEglReport result;
static Ps4JavaGpuWindowReport window_result;
static char calls[128];static unsigned count;
static void call(char c){calls[count++]=c;calls[count]=0;}
static int pthread_attr_init(pthread_attr_t* p){*p=1;return failure==1?11:0;}
static pthread_t pthread_self(void){return 1;}
static int pthread_attr_get_np(pthread_t p,pthread_attr_t* a){return failure==2?12:0;}
static int pthread_attr_getstack(pthread_attr_t* a,void** base,size_t* bytes){*base=0;*bytes=failure==4?STACK_BYTES-1:STACK_BYTES;return 0;}
static int pthread_attr_destroy(pthread_attr_t* a){return failure==3?13:0;}
static int ps4java_developer_mode(void){return developer;}
static void ps4java_gpu_trace(const char* op,int stage,int code){}
static void ps4java_startup_marker(const char* label){}
static void ps4java_gpu_java_stage(const char* label){}
static int ps4java_gpu_probe(Ps4JavaGpuReport* p){call('R');*p=(Ps4JavaGpuReport){1,1,0,1,1,0x1002,0x9920,0};if(failure==6)p->vendor_id=0;return failure==5?15:0;}
static int ps4java_egl_probe(Ps4JavaEglReport* p){call('E');return failure==7?17:0;}
static int ps4java_gpu_window_probe(Ps4JavaGpuWindowReport* p){call('W');return failure==8?18:0;}
static void ps4java_permission_probe(void){call('P');}
static int ps4java_gpu_fault_restore(void){call('F');return failure==9?19:0;}
static int ps4java_jit_execution_run(void(*stage)(const char*)){call('J');return failure==10?20:0;}
static int ps4java_c1_codecache_preflight(void){call('C');return failure==11?21:0;}
static int ps4java_gpu_java_probe(void){call('M');return failure==12?22:0;}
#include "actual_worker.inc"
static void require(int ok,const char* what){checks++;if(!ok){fprintf(stderr,"FAIL %s dev=%d failure=%d code=%d calls=%s\n",what,developer,failure,worker_code,calls);exit(1);}}
static void test(int mode,int fault,int expected,const char* sequence){
    developer=mode;failure=fault;worker_code=ECANCELED;stack_code=ECANCELED;stack_bytes=0;
    atomic_store(&worker_done,0);count=0;calls[0]=0;worker(NULL);
    require(worker_code==expected,"status");require(!strcmp(calls,sequence),"ordered calls");
    require(atomic_load(&worker_done)==1,"completed");
}
int main(void){
    test(0,0,0,"FCM");test(1,0,0,"REWPFJCM");
    for(int mode=0;mode<2;mode++){
        test(mode,1,11,"");test(mode,2,12,"");test(mode,3,13,"");test(mode,4,EOVERFLOW,"");
        test(mode,9,19,mode?"REWPF":"F");
        test(mode,11,21,mode?"REWPFJC":"FC");
        test(mode,12,22,mode?"REWPFJCM":"FCM");
    }
    test(1,5,15,"R");test(1,6,ENODEV,"R");test(1,7,17,"RE");test(1,8,18,"REW");test(1,10,20,"REWPFJ");
    /* Disabled developer faults must not suppress a valid gameplay launch. */
    for(int fault=5;fault<=10;fault++)if(fault!=9)test(0,fault,0,"FCM");
    printf("ACTUAL_WORKER_HOST_PASS checks=%d cases=%d\n",checks,checks/3);return 0;
}
