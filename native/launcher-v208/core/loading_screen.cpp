#include "loading_screen.h"
#include "font.h"
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <pthread.h>
#ifdef ORBIS_LOADING_REFERENCE
#include "loading_test_api.h"
#else
#include <orbis/VideoOut.h>
#include <orbis/libkernel.h>
#include <sys/types.h>
#endif
// Loading owns a temporary scanout, never an EGL surface. Raw real calls avoid
// the game's tracing/wrapper layer and its ownership-handoff callback.
extern "C" int32_t __real_sceVideoOutOpen(int32_t,int32_t,int32_t,const void*);
extern "C" int32_t __real_sceVideoOutClose(int32_t);
extern "C" int32_t __real_sceVideoOutRegisterBuffers(int32_t,int32_t,void*const*,int32_t,const OrbisVideoOutBufferAttribute*);
extern "C" int32_t __real_sceVideoOutSubmitFlip(int32_t,int32_t,uint32_t,int64_t);
extern "C" int32_t __real_sceVideoOutGetFlipStatus(int32_t,OrbisVideoOutFlipStatus*);
void lc_draw_loading(uint32_t*,const unsigned char*,int,int,uint64_t,uint64_t);
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
static int handle=-1,current=0,fabricMode=0,phase=0;static int64_t flip=0;
static void*memory=nullptr;static off_t offset=0;static bool allocated=false,running=false;
static unsigned char*font=nullptr;static uint64_t started=0,changed=0,nextFrame=0;
static constexpr size_t bytes=(2*1280*720*4+0x1fffff)&~size_t(0x1fffff);
static int closeLocked(){
 if(handle>=0){int c=__real_sceVideoOutClose(handle);if(c)return c;handle=-1;}
 // Do not free a buffer if VideoOutClose failed: hardware may still own it.
 if(memory){int c=sceKernelMunmap(memory,bytes);if(c)return c;memory=nullptr;}
 if(allocated){int c=sceKernelReleaseDirectMemory(offset,bytes);if(c)return c;allocated=false;}
 free(font);font=nullptr;running=false;return 0;
}
extern "C" int orbiscraft_loading_start(int fabric){
 pthread_mutex_lock(&lock);if(running){pthread_mutex_unlock(&lock);return EBUSY;}
 fabricMode=fabric;phase=0;current=0;flip=0;started=changed=sceKernelGetProcessTime();nextFrame=0;
 int c=0;font=(unsigned char*)malloc(LC_FONT_BYTES);if(!font)c=ENOMEM;
 if(!c){FILE*f=fopen("/app0/launcher/font.bin","rb");if(!f)c=errno?errno:EIO;else{if(fread(font,1,LC_FONT_BYTES,f)!=LC_FONT_BYTES)c=EIO;fclose(f);}}
 if(!c){handle=__real_sceVideoOutOpen(ORBIS_VIDEO_USER_MAIN,ORBIS_VIDEO_OUT_BUS_MAIN,0,nullptr);if(handle<0)c=handle;}
 if(!c){c=sceKernelAllocateDirectMemory(0,sceKernelGetDirectMemorySize(),bytes,0x200000,3,&offset);allocated=!c;}
 if(!c)c=sceKernelMapDirectMemory(&memory,bytes,0x33,0,offset,0x200000);
 if(!c){void*frames[2]={memory,(uint32_t*)memory+1280*720};OrbisVideoOutBufferAttribute a={};sceVideoOutSetBufferAttribute(&a,0x80000000,1,0,1280,720,1280);c=__real_sceVideoOutRegisterBuffers(handle,0,frames,2,&a);}
 if(!c)c=sceVideoOutSetFlipRate(handle,0);
 if(c){int cleanup=closeLocked();if(cleanup)c=cleanup;}else running=true;
 pthread_mutex_unlock(&lock);return c;
}
extern "C" void orbiscraft_loading_stage(const char*s){
 if(!s)return;int next=-1;
 if(strstr(s,"External source module"))next=1;
 else if(strstr(s,"JNI_CreateJavaVM begin"))next=2;
 else if(strstr(s,"JNI_CreateJavaVM returned"))next=3;
 else if(strstr(s,"Minecraft complete input preflight"))next=4;
 else if(strstr(s,"Minecraft isolated Java bridge invoke"))next=5;
 if(next<0)return;pthread_mutex_lock(&lock);if(running&&phase!=next){phase=next;changed=sceKernelGetProcessTime();}pthread_mutex_unlock(&lock);
}
extern "C" void orbiscraft_loading_tick(){
 pthread_mutex_lock(&lock);uint64_t now=sceKernelGetProcessTime();
 if(!running||now<nextFrame){pthread_mutex_unlock(&lock);return;}nextFrame=now+250000;
 uint32_t*p=(uint32_t*)memory+current*1280*720;lc_draw_loading(p,font,fabricMode,phase,now-started,now-changed);
 int c=__real_sceVideoOutSubmitFlip(handle,current,ORBIS_VIDEO_OUT_FLIP_VSYNC,++flip);
 if(!c){for(int n=0;n<2000;n++){OrbisVideoOutFlipStatus s={};c=__real_sceVideoOutGetFlipStatus(handle,&s);if(c||s.flipArg==flip)break;sceKernelUsleep(1000);if(n==1999)c=ETIMEDOUT;}}
 if(!c)current=1-current;else (void)closeLocked();pthread_mutex_unlock(&lock);
}
extern "C" int orbiscraft_loading_active(){pthread_mutex_lock(&lock);int active=running;pthread_mutex_unlock(&lock);return active;}
extern "C" int orbiscraft_loading_end(){pthread_mutex_lock(&lock);int c=closeLocked();pthread_mutex_unlock(&lock);return c;}
extern "C" int orbiscraft_loading_before_game_video(){return orbiscraft_loading_end();}
