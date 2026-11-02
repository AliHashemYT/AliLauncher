#include <orbis/VideoOut.h>
#include "../gpu/window-v117/video_trace.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
extern int32_t __wrap_sceVideoOutOpen(OrbisUserServiceUserId,int32_t,int32_t,const void*);
extern int32_t __wrap_sceVideoOutClose(int32_t);
extern int32_t __wrap_sceVideoOutRegisterBuffers(int32_t,int32_t,void* const*,int32_t,const OrbisVideoOutBufferAttribute*);
extern int32_t __wrap_sceVideoOutSubmitFlip(int32_t,int32_t,uint32_t,int64_t);
extern int32_t __wrap_sceVideoOutGetFlipStatus(int32_t,OrbisVideoOutFlipStatus*);
static int checks,open_result=7,flip_error,close_error;static int64_t actual_arg;
static void check(int b,const char* s){++checks;if(!b){fprintf(stderr,"FAIL %s\n",s);exit(1);}}
void ps4java_gpu_trace(const char* s,int stage,int code){(void)s;(void)stage;(void)code;}
uint64_t sceKernelGetProcessTime(void){static uint64_t t;return t+=1000;}
int32_t sceKernelUsleep(uint32_t us){(void)us;return 0;}
int32_t __real_sceVideoOutOpen(OrbisUserServiceUserId u,int32_t b,int32_t i,const void* p){(void)u;(void)b;(void)i;(void)p;actual_arg=0;return open_result;}
int32_t __real_sceVideoOutClose(int32_t h){check(h==open_result,"real close correct handle");return close_error;}
int32_t __real_sceVideoOutRegisterBuffers(int32_t h,int32_t start,void* const* addresses,int32_t count,const OrbisVideoOutBufferAttribute* attr){check(h==open_result&&start==0&&addresses&&count==3&&attr,"real buffer registration");return 0;}
int32_t __real_sceVideoOutSubmitFlip(int32_t h,int32_t i,uint32_t mode,int64_t arg){(void)i;(void)mode;check(h==open_result,"real flip uses current handle");if(!flip_error)actual_arg=arg;return flip_error;}
int32_t __real_sceVideoOutGetFlipStatus(int32_t h,OrbisVideoOutFlipStatus* p){check(h==open_result&&p,"real status handle/buffer");memset(p,0,sizeof(*p));p->flipArg=actual_arg;return 0;}
int main(void){
 ps4java_gpu_video_reset();int cumulative=0;
 for(int generation=0;generation<4;generation++){
  /* Includes actual integer handle reuse: generations0/1 both handle7. */
  open_result=generation<2?7:7+generation;int h=__wrap_sceVideoOutOpen(255,0,0,NULL);check(h==open_result,"open forwards exact result");
  Ps4JavaGpuVideoStats s;ps4java_gpu_video_stats(&s);check(s.last_submitted==0&&s.last_acknowledged==0&&s.last_pending==0&&s.width==0,"new scanout generation clears handle-local state");
  OrbisVideoOutBufferAttribute a={0};a.width=generation%2?1920:1280;a.height=generation%2?1080:720;a.pixelPitch=a.width;void* buffers[3]={(void*)1,(void*)2,(void*)3};
  check(!__wrap_sceVideoOutRegisterBuffers(h,0,buffers,3,&a),"register dimensions");
  for(int64_t arg=1;arg<=3;arg++){check(!__wrap_sceVideoOutSubmitFlip(h,0,1,arg),"flip result");OrbisVideoOutFlipStatus f;check(!__wrap_sceVideoOutGetFlipStatus(h,&f)&&f.flipArg==arg,"actual acknowledgement");++cumulative;}
  ps4java_gpu_video_stats(&s);check(!s.errors&&s.submitted==cumulative&&s.acknowledged==cumulative&&s.last_submitted==3&&s.last_acknowledged==3,"cumulative totals plus generation-local sequence");
  check(s.width==(int)a.width&&s.height==(int)a.height,"registered extent matches generation");check(!__wrap_sceVideoOutClose(h),"close result");ps4java_gpu_video_stats(&s);check(s.handle==-1,"closed handle is not queried as active");
 }
 open_result=-99;check(__wrap_sceVideoOutOpen(255,0,0,NULL)==-99,"failed open forwarded");Ps4JavaGpuVideoStats s;ps4java_gpu_video_stats(&s);check(s.handle==-1&&s.last_code==-99&&s.errors==1,"failed open remains failed");
 printf("VIDEO_GENERATION_REFERENCE_PASS checks=%d generations=4 reused_handle=1\n",checks);return 0;
}
