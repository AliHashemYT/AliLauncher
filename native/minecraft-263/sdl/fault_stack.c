/* AliLauncher: bounded observation of validated worker-stack frames. No recovery. */
#include "fault_stack.h"
#include <string.h>
#include <errno.h>
#include <unistd.h>
#ifndef ALI_SDL_STACK_REFERENCE
#include <orbis/libkernel.h>
#endif
static int descriptor=-1;
static uintptr_t stack_begin;
static size_t stack_bytes;
size_t ali_sdl_collect_frames(const Ps4jvmSignalContext* c,uintptr_t begin,size_t bytes,uintptr_t* out,size_t capacity){
    if(!c||!out||!capacity||capacity>16||!begin||bytes<16||begin>UINTPTR_MAX-bytes)return 0;
    const uintptr_t end=begin+bytes;
    if(c->sp<begin||c->sp>=end)return 0;
    uintptr_t frame=c->fp;size_t count=0;
    while(count<capacity&&frame>=c->sp&&frame>=begin&&frame<=end-16&&!(frame&7)){
        uintptr_t next,pc;memcpy(&next,(const void*)frame,8);memcpy(&pc,(const void*)(frame+8),8);
        if(pc<16384)break;out[count++]=pc;
        // Require an increasing, aligned chain inside the same mapped worker
        // stack; never chase a pointer to another mapping or a guard page.
        if(next<=frame||next-frame>1024*1024)break;frame=next;
    }
    return count;
}
void ali_sdl_fault_stack_configure(int fd,uintptr_t begin,size_t bytes){descriptor=fd;stack_begin=begin;stack_bytes=bytes;}
void ali_sdl_fault_stack(const Ps4jvmSignalContext* c){
    int saved=errno;uintptr_t frames[16];size_t count=ali_sdl_collect_frames(c,stack_begin,stack_bytes,frames,16);
    if(descriptor>=0){
        char text[512];size_t used=0;const char* start="{\"returnAddresses\":[";
        while(*start)text[used++]=*start++;
        for(size_t i=0;i<count;++i){if(i)text[used++]=',';text[used++]='"';text[used++]='0';text[used++]='x';
            for(int n=15;n>=0;--n)text[used++]="0123456789abcdef"[(frames[i]>>(n*4))&15];text[used++]='"';}
        const char* end="],\"recoveryAttempted\":false}\n";while(*end)text[used++]=*end++;
#ifdef ALI_SDL_STACK_REFERENCE
        (void)write(descriptor,text,used);
#else
        (void)sceKernelWrite(descriptor,text,used);
#endif
        (void)fsync(descriptor);
    }
    errno=saved;
}
