/* Actual create/release/destroy bodies are included below; only firmware endpoints are supplied. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sys/types.h>
#include <orbis/VideoOut.h>
#include "scanout_owner.h"
#define WSI_ORBIS_MAX_BUFFERS 8
#define WSI_ORBIS_DIRECT_ALIGN 2097152
#define WSI_ORBIS_PROT 0x33
#define WSI_ORBIS_THROTTLE_NS UINT64_C(2000000000)
#define mesa_loge(...) ((void)0)
#define mesa_logi(...) ((void)0)
#define mesa_logw(...) ((void)0)
static int opened,opens,closes,fail_close,fail_register,releases,checks;
static uint64_t clock_ns;
static uint64_t os_time_get_nano(void){return clock_ns+=1000000;}
static int32_t sceKernelUsleep(uint32_t us){clock_ns+=(uint64_t)us*1000;return 0;}
int32_t sceVideoOutOpen(OrbisUserServiceUserId u,int32_t b,int32_t i,const void* p){if(opened)return -77;opened=1;return ++opens;}
int32_t sceVideoOutClose(int32_t h){if(fail_close)return -66;if(!opened)abort();opened=0;++closes;return 0;}
int32_t sceVideoOutGetFlipStatus(int32_t h,OrbisVideoOutFlipStatus* s){memset(s,0,sizeof(*s));return 0;}
void sceVideoOutSetBufferAttribute(void* output,uint32_t f,uint32_t t,uint32_t r,uint32_t w,uint32_t h,uint32_t p){OrbisVideoOutBufferAttribute* a=output;memset(a,0,sizeof(*a));a->width=w;a->height=h;a->pixelPitch=p;}
int32_t sceVideoOutRegisterBuffers(int32_t h,int32_t s,void*const* p,int32_t n,const OrbisVideoOutBufferAttribute* a){return fail_register?-55:0;}
int32_t sceVideoOutSetFlipRate(int32_t h,int32_t r){return 0;}
static void* physical[32];static int physical_id;
static size_t sceKernelGetDirectMemorySize(void){return (size_t)1<<32;}
static int32_t sceKernelAllocateDirectMemory(off_t a,off_t b,size_t n,size_t align,int32_t type,off_t* result){*result=++physical_id;physical[*result]=calloc(1,n);return physical[*result]?0:-12;}
static int32_t sceKernelMapDirectMemory(void** p,size_t n,int prot,int flags,off_t addr,size_t align){*p=physical[addr];return 0;}
static int32_t sceKernelReleaseDirectMemory(off_t a,size_t n){if(opened)abort();free(physical[a]);physical[a]=NULL;++releases;return 0;}
static uint32_t wsi_orbis_flips_pending(void* so){return 0;}
#include "actual_scanout.inc"
static void check(bool v,const char* name){++checks;if(!v){fprintf(stderr,"FAIL %s\n",name);exit(1);}}
int main(void){
 void* images[4]={(void*)4096,(void*)8192,(void*)12288,(void*)16384};
 struct wsi_orbis_scanout* a=wsi_orbis_scanout_create(1280,720,4,images,1280);check(a&&opened,"720p opens");
 struct wsi_orbis_scanout* b=wsi_orbis_scanout_create(1920,1080,4,images,1920);check(b&&opened,"replacement opens despite retained old swapchain");check(a->video<0&&closes==1,"old lease retired without freeing its images");
 wsi_orbis_scanout_destroy(a);check(opened&&closes==1,"late old destruction does not close current owner");
 fail_close=1;struct wsi_orbis_scanout* c=wsi_orbis_scanout_create(1600,900,4,images,1600);check(!c&&opened,"failed close retains old lease and refuses duplicate open");fail_close=0;
 c=wsi_orbis_scanout_create(1600,900,4,images,1600);check(c&&b->video<0,"retry after close failure succeeds");wsi_orbis_scanout_destroy(b);check(opened,"retired image lifetime independent");
 wsi_orbis_scanout_destroy(c);check(!opened,"current destruction closes output");
 struct wsi_orbis_scanout* d=wsi_orbis_scanout_create(1280,720,2,NULL,0);check(d&&d->owns_buffers,"copy fallback owns buffers");wsi_orbis_scanout_destroy(d);check(releases==2&&!opened,"owned buffers released only after close");
 fail_register=1;check(!wsi_orbis_scanout_create(1920,1080,2,NULL,0),"registration failure unwinds");check(!opened&&releases==4,"failed create retains no registered storage");fail_register=0;
 printf("SCANOUT_REFERENCE_PASS checks=%d opens=%d closes=%d\n",checks,opens,closes);return 0;
}
