#include "fault_stack.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
static void check(int value){if(!value)exit(31);}
int main(int argc,char** argv){
    check(argc==2);uintptr_t memory[64]={0},out[16]={0};
    uintptr_t begin=(uintptr_t)memory;Ps4jvmSignalContext c={0};c.sp=begin;c.fp=begin+16;
    memory[2]=begin+48;memory[3]=0x401111;memory[6]=begin+80;memory[7]=0x402222;memory[10]=0;memory[11]=0x403333;
    uintptr_t snapshot[64];memcpy(snapshot,memory,sizeof(memory));
    check(ali_sdl_collect_frames(&c,begin,sizeof(memory),out,16)==3&&out[0]==0x401111&&out[2]==0x403333);
    check(ali_sdl_collect_frames(&c,begin,sizeof(memory),out,1)==1);
    c.fp=begin-8;check(!ali_sdl_collect_frames(&c,begin,sizeof(memory),out,16));
    c.fp=begin+sizeof(memory)-8;check(!ali_sdl_collect_frames(&c,begin,sizeof(memory),out,16));
    c.fp=begin+17;check(!ali_sdl_collect_frames(&c,begin,sizeof(memory),out,16));
    c.fp=begin+16;c.sp=begin+32;check(!ali_sdl_collect_frames(&c,begin,sizeof(memory),out,16));
    c.sp=begin;c.fp=begin+16;memory[2]=c.fp;check(ali_sdl_collect_frames(&c,begin,sizeof(memory),out,16)==1);
    memory[2]=UINTPTR_MAX;check(ali_sdl_collect_frames(&c,begin,sizeof(memory),out,16)==1);
    memcpy(memory,snapshot,sizeof(memory));c.sp=UINTPTR_MAX;check(!ali_sdl_collect_frames(&c,begin,sizeof(memory),out,16));
    c.sp=begin;check(!ali_sdl_collect_frames(&c,UINTPTR_MAX-8,64,out,16));
    check(!ali_sdl_collect_frames(NULL,begin,sizeof(memory),out,16));
    check(!ali_sdl_collect_frames(&c,begin,sizeof(memory),out,17));
    int fd=open(argv[1],O_CREAT|O_WRONLY|O_TRUNC|O_BINARY,0600);check(fd>2);
    ali_sdl_fault_stack_configure(fd,begin,sizeof(memory));errno=EAGAIN;ali_sdl_fault_stack(&c);check(errno==EAGAIN);close(fd);
    check(!memcmp(memory,snapshot,sizeof(memory)));puts("BOUNDED_STACK_REFERENCE_OK valid=3 errors_rejected=10 original_stack_unchanged=1 errno_preserved=1");
}
