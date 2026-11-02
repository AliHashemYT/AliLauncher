#include "fault.h"
#include "fault_reference_platform.h"
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <errno.h>
#include <stdlib.h>
struct Mask { uint32_t bits[4]; };
struct Action { void (*handler)(int,void*,void*);int32_t flags;struct Mask mask; };
static struct Action actions[32];
static int fail_install,owned_handler,kill_calls,written;
static char output[1024];
static void owner(int a,void*b,void*c){(void)a;(void)b;(void)c;}
int test_action(int signal,const struct Action* next,struct Action* previous) __asm__("sigaction");
int test_action(int signal,const struct Action* next,struct Action* previous){
    if(next && next->handler && signal==fail_install)return EIO;
    if(previous)*previous=actions[signal];if(next)actions[signal]=*next;return 0;
}
int64_t sceKernelWrite(int descriptor,const void* bytes,size_t count){
    if(descriptor!=7||count>=sizeof(output)||written)return -1;
    memcpy(output,bytes,count);output[count]=0;++written;return count;
}
int fault_reference_fsync(int descriptor){return descriptor==7?0:-1;}
int fault_reference_kill(int pid,int signal){if(pid==1234&&signal==11)++kill_calls;return 0;}
int fault_reference_getpid(void){return 1234;}
int main(int argc,char**argv){
    int mode=argc>1?atoi(argv[1]):0;
    if(mode==1)fail_install=10;
    if(mode==2){actions[8].handler=owner;owned_handler=1;}
    int result=ps4java_gpu_fault_install(7,0x10000,"00000000-0000-0000-0000-000000000000",5);
    if(mode==1 || mode==2){
        if(result!=(mode==1?EIO:EBUSY))return 2;
        for(int i=0;i<32;++i)if(actions[i].handler!=((owned_handler&&i==8)?owner:NULL))return 3;
        puts("FAULT_REFERENCE_RESTORE_PASS console=0 gpu=0");return 0;
    }
    if(result || actions[11].flags!=0x44 || !actions[11].handler)return 4;
    if(mode>=3){
        if(mode==4){
            void (*ours)(int,void*,void*)=actions[11].handler;actions[11].handler=owner;
            if(ps4java_gpu_fault_restore()!=EBUSY || actions[11].handler!=owner)return 10;
            actions[11].handler=ours;
        }
        if(ps4java_gpu_fault_restore()!=0)return 11;
        for(int i=0;i<32;++i)if(actions[i].handler || actions[i].flags || actions[i].mask.bits[0])return 12;
        if(ps4java_gpu_fault_restore()!=EINVAL)return 13;
        puts("POST_NATIVE_SIGNAL_RESTORE_PASS console=0");return 0;
    }
    uint64_t context[34]={0};context[17]=0x40100;context[28]=0x10234;context[29]=0x43;
    context[30]=0x202;context[31]=0x40000;context[32]=0x3b;context[33]=1152;
    unsigned char info[128]={0};uintptr_t address=0xdead0000;memcpy(info+24,&address,sizeof(address));
    actions[11].handler(11,info,context);
    if(kill_calls!=1||written!=1)return 5;
    fputs(output,stdout);return 0;
}
