#include "loading_test_api.h"
#include "loading_screen.h"
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include <atomic>
#include <thread>
static std::atomic<uint64_t> now(0);static int opened,closed,mapped,released,draws,submits,phaseSeen,openError,closeError,mapError;static int64_t lastFlip;
extern "C" uint64_t sceKernelGetProcessTime(){return now.load();}
extern "C" size_t sceKernelGetDirectMemorySize(){return size_t(4)*1024*1024*1024;}
extern "C" int32_t __real_sceVideoOutOpen(int32_t,int32_t,int32_t,const void*){if(openError)return openError;opened++;return 17;}
extern "C" int32_t __real_sceVideoOutClose(int32_t h){assert(h==17);if(closeError)return closeError;closed++;return 0;}
extern "C" int sceKernelAllocateDirectMemory(off_t,off_t,size_t n,size_t,int,off_t*p){assert(n==8388608);*p=123;return 0;}
extern "C" int sceKernelMapDirectMemory(void**p,size_t n,int,int,off_t,size_t){if(mapError)return mapError;*p=malloc(n);mapped++;return *p?0:12;}
extern "C" int sceKernelMunmap(void*p,size_t){assert(closed==opened);free(p);mapped--;return 0;}
extern "C" int sceKernelReleaseDirectMemory(off_t,size_t){released++;return 0;}
extern "C" int sceKernelUsleep(uint32_t u){now+=u;return 0;}
extern "C" void sceVideoOutSetBufferAttribute(OrbisVideoOutBufferAttribute*a,int,int,int,int w,int h,int p){a->width=w;a->height=h;a->pixelPitch=p;}
extern "C" int sceVideoOutSetFlipRate(int,int){return 0;}
extern "C" int32_t __real_sceVideoOutRegisterBuffers(int,int32_t,void*const*p,int32_t n,const OrbisVideoOutBufferAttribute*a){assert(n==2&&p[0]&&p[1]&&a->width==1280&&a->height==720&&a->pixelPitch==1280);return 0;}
extern "C" int32_t __real_sceVideoOutSubmitFlip(int h,int index,uint32_t,int64_t flip){assert(h==17&&(index==0||index==1)&&closed<opened);lastFlip=flip;submits++;return 0;}
extern "C" int32_t __real_sceVideoOutGetFlipStatus(int h,OrbisVideoOutFlipStatus*p){assert(h==17);p->flipArg=lastFlip;return 0;}
void lc_draw_loading(uint32_t*p,const unsigned char*f,int,int phase,uint64_t,uint64_t){assert(p&&f);draws++;phaseSeen=phase;}
int main(){
 assert(!orbiscraft_loading_start(1));assert(orbiscraft_loading_active());orbiscraft_loading_tick();assert(draws==1&&submits==1);
 orbiscraft_loading_tick();assert(draws==1); // rate-limited, no per-poll redraw
 orbiscraft_loading_stage("C1 JNI_CreateJavaVM begin");now+=300000;orbiscraft_loading_tick();assert(phaseSeen==2);
 orbiscraft_loading_stage("Minecraft isolated Java bridge invoke");now+=300000;orbiscraft_loading_tick();assert(phaseSeen==5);
 orbiscraft_loading_stage("untrusted arbitrary path or account text");now+=300000;orbiscraft_loading_tick();assert(phaseSeen==5);
 assert(!orbiscraft_loading_before_game_video()&&!orbiscraft_loading_active()&&!mapped&&closed==opened);int previous=draws;orbiscraft_loading_tick();assert(draws==previous);
 assert(!orbiscraft_loading_start(0));closeError=-77;assert(orbiscraft_loading_before_game_video()==-77&&orbiscraft_loading_active()&&mapped==1);closeError=0;assert(!orbiscraft_loading_end()&&!mapped);
 openError=-19;assert(orbiscraft_loading_start(1)==-19&&!orbiscraft_loading_active());openError=0;
 mapError=12;assert(orbiscraft_loading_start(1)==12&&!orbiscraft_loading_active());mapError=0;
 assert(!orbiscraft_loading_start(1));std::thread painter([]{for(int n=0;n<100;n++){now+=300000;orbiscraft_loading_tick();}});assert(!orbiscraft_loading_before_game_video());painter.join();assert(!mapped&&closed==opened);
 puts("LOADING_HANDOFF_PASS stageFilter=true rateLimited=true rawCalls=true closeBeforeFree=true closeFailureRetainsBuffers=true partialCleanup=true concurrentHandoff=true");
}
