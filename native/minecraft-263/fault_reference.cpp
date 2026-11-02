// Supplied firmware-context bytes only; no native PS4 fault is generated.
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <io.h>
#include <sys/stat.h>
extern "C" void ali25_fault_configure(int,uintptr_t);
extern "C" void ali25_fault_stage(unsigned);
extern "C" void ali25_observe_fault(unsigned,int,void*,void*,uintptr_t,int);
int main(int argc,char** argv){
    if(argc!=2)return 2;int fd=_open(argv[1],_O_CREAT|_O_TRUNC|_O_WRONLY|_O_BINARY,_S_IREAD|_S_IWRITE);if(fd<0)return 3;
    uint64_t context[40]={},original[40]={},info[8]={};
    context[17]=0x70001000;context[28]=0x123456;context[29]=0x43;context[30]=0x202;context[31]=0x70000000;context[32]=0x3b;context[33]=1152;
    memcpy(original,context,sizeof(context));info[1]=2;info[3]=0xdeadbeef;
    ali25_fault_configure(fd,0x100000);ali25_fault_stage(45);
    errno=EACCES;ali25_observe_fault(1,11,info,context,0,1);if(errno!=EACCES||memcmp(original,context,sizeof(context)))return 4;
    ali25_observe_fault(2,11,info,context,0,1);
    for(int i=0;i<50;i++)ali25_observe_fault(1,11,info,context,0,1);
    // Expected signal traffic cannot exhaust the independent fatal budget.
    ali25_observe_fault(2,11,info,context,0,1);
    ali25_observe_fault(3,0,nullptr,nullptr,0x123450,17);
    _close(fd);puts("FAULT_REFERENCE_OK context-unchanged errno-preserved bounded-entry fatal-budget-reserved");return 0;
}
