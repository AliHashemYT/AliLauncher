/* Actual observer with supplied typed responses: no hardware presentation. */
#include <orbis/VideoOut.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <pthread.h>
#include <errno.h>
#include "../window-v116/video_trace.h"
static int checks,phase,real_calls,handle=7,pending,open_sequence,raw_return,observed_return;
static int64_t arg;
static uint64_t now;
static int delayed,delay_started,delay_code,status_calls,status_before_submission,stale_status;
static void* delayed_submission(void* ignored);
uint64_t sceKernelGetProcessTime(void){return now;}
int32_t sceKernelUsleep(uint32_t micros){now+=micros;
    if(delayed&&!delay_started&&now>=3000){pthread_t thread;delay_started=1;
        if(pthread_create(&thread,NULL,delayed_submission,NULL)||pthread_join(thread,NULL))exit(21);}
    return 0;}
void ps4java_gpu_trace(const char* op,int stage,int code){(void)stage;
    if(!strcmp(op,"window-video-before-open")){if(open_sequence!=0&&open_sequence!=4)exit(11);open_sequence=1;}
    if(!strcmp(op,"window-video-open-returned")){if(open_sequence!=2)exit(12);open_sequence=3;raw_return=code;}
    if(!strcmp(op,"window-video-open")){if(open_sequence!=3||raw_return!=code)exit(13);open_sequence=4;observed_return=code;}}
int32_t __real_sceVideoOutOpen(OrbisUserServiceUserId user,int32_t bus,int32_t index,const void* param){
    if(user!=255||bus!=0||index!=0||param||open_sequence!=1)exit(14);open_sequence=2;++real_calls;return phase==1?-101:handle;}
int32_t __real_sceVideoOutClose(int32_t h){(void)h;++real_calls;return phase==5?-105:0;}
int32_t __real_sceVideoOutRegisterBuffers(int32_t h,int32_t start,void* const* data,int32_t count,const OrbisVideoOutBufferAttribute* attrs){(void)h;(void)start;(void)data;(void)count;(void)attrs;++real_calls;return phase==2?-102:0;}
int32_t __real_sceVideoOutSubmitFlip(int32_t h,int32_t index,uint32_t mode,int64_t id){(void)h;(void)index;(void)mode;++real_calls;if(phase==3)return -103;arg=id;return 0;}
int32_t __real_sceVideoOutGetFlipStatus(int32_t h,OrbisVideoOutFlipStatus* out){(void)h;++real_calls;++status_calls;if(delayed&&!delay_started)++status_before_submission;if(phase==4)return -104;memset(out,0,sizeof(*out));out->flipArg=stale_status?0:arg;out->numFlipPending=pending;return 0;}
extern int32_t __wrap_sceVideoOutOpen(OrbisUserServiceUserId,int32_t,int32_t,const void*);
extern int32_t __wrap_sceVideoOutClose(int32_t);
extern int32_t __wrap_sceVideoOutRegisterBuffers(int32_t,int32_t,void* const*,int32_t,const OrbisVideoOutBufferAttribute*);
extern int32_t __wrap_sceVideoOutSubmitFlip(int32_t,int32_t,uint32_t,int64_t);
static void* delayed_submission(void* ignored){(void)ignored;delay_code=__wrap_sceVideoOutSubmitFlip(7,0,1,1);return NULL;}
static void check(int value,const char* reason){++checks;if(!value){fprintf(stderr,"%s\n",reason);exit(1);}}
static void reset(void){phase=real_calls=pending=open_sequence=raw_return=observed_return=0;delayed=delay_started=delay_code=status_calls=status_before_submission=stale_status=0;arg=0;now=0;ps4java_gpu_video_reset();}
static OrbisVideoOutBufferAttribute attrs={.format=(int32_t)0x80002200,.tmode=1,.aspect=0,.width=1280,.height=720,.pixelPitch=1280};
static void open_registered(void){check(__wrap_sceVideoOutOpen(255,0,0,NULL)==7,"real open result");check(open_sequence==4&&raw_return==7&&observed_return==7,"ordered raw return and observer markers");check(__wrap_sceVideoOutRegisterBuffers(7,0,NULL,3,&attrs)==0,"real registration result");}
int main(void){Ps4JavaGpuVideoStats stats;
    reset();check(ps4java_gpu_video_wait(1)!=0,"missing submission rejected");check(real_calls==0,"no invented firmware call");
    reset();open_registered();for(int i=1;i<=4;++i){check(__wrap_sceVideoOutSubmitFlip(7,(i-1)%3,1,i)==0,"unchanged successful forwarding");check(ps4java_gpu_video_wait(i)==0,"actual supplied acknowledgment checked");
        ps4java_gpu_video_stats(&stats);check(stats.submitted==i&&stats.acknowledged==i&&stats.last_submitted==i&&stats.last_acknowledged==i,"monotonic submission and acknowledgment identity");}
    check(__wrap_sceVideoOutClose(7)==0,"actual close forwarded");ps4java_gpu_video_stats(&stats);check(stats.handle==-1&&stats.opened==stats.closed&&stats.registered==1&&!stats.errors,"complete supplied ownership");
    reset();phase=1;check(__wrap_sceVideoOutOpen(255,0,0,NULL)==-101,"open error preserved");check(open_sequence==4&&raw_return==-101&&observed_return==-101,"failed raw return preserved in both markers");ps4java_gpu_video_stats(&stats);check(stats.errors==1&&!stats.opened&&stats.handle==-1,"failed open not claimed");
    reset();check(__wrap_sceVideoOutOpen(255,0,0,NULL)==7,"fallback first handle open");phase=2;check(__wrap_sceVideoOutRegisterBuffers(7,0,NULL,3,&attrs)==-102,"registration error preserved");
    ps4java_gpu_video_stats(&stats);check(stats.registration_failures==1&&!stats.registered,"registration failure separately recorded");
    phase=0;check(__wrap_sceVideoOutClose(7)==0,"failed registration handle released");open_registered();check(__wrap_sceVideoOutSubmitFlip(7,0,1,1)==0&&ps4java_gpu_video_wait(1)==0,"pinned WSI registered-copy fallback remains observable");
    check(__wrap_sceVideoOutClose(7)==0,"fallback close");ps4java_gpu_video_stats(&stats);check(stats.opened==2&&stats.closed==2&&stats.registered==1&&stats.registration_failures==1&&!stats.errors,"fallback does not erase failed registration");
    reset();open_registered();phase=3;check(__wrap_sceVideoOutSubmitFlip(7,0,1,1)==-103,"submit error preserved");ps4java_gpu_video_stats(&stats);check(stats.errors==1&&!stats.submitted&&ps4java_gpu_video_wait(1)!=0,"failed submit not acknowledged");
    reset();open_registered();check(__wrap_sceVideoOutSubmitFlip(7,0,1,1)==0,"status failure setup");phase=4;check(ps4java_gpu_video_wait(1)==-104,"status error preserved");ps4java_gpu_video_stats(&stats);check(stats.errors==1&&!stats.acknowledged,"status error not treated as display completion");
    reset();open_registered();check(__wrap_sceVideoOutSubmitFlip(7,0,1,1)==0,"pending setup");pending=1;check(ps4java_gpu_video_wait(1)!=0&&now>=1900000&&now<=2000000,"pending flip has bounded timeout");
    pending=0;check(ps4java_gpu_video_wait(1)==0,"same pending flip may complete later");
    reset();open_registered();check(__wrap_sceVideoOutSubmitFlip(8,0,1,1)==0,"wrong-handle result forwarded");ps4java_gpu_video_stats(&stats);check(stats.errors==1&&!stats.submitted,"wrong handle cannot prove presentation");
    reset();open_registered();check(__wrap_sceVideoOutSubmitFlip(7,0,1,1)==0,"duplicate setup");check(__wrap_sceVideoOutSubmitFlip(7,0,1,1)==0,"duplicate real call still forwarded");ps4java_gpu_video_stats(&stats);check(stats.errors==1&&stats.submitted==1,"duplicate flip cannot increase proof count");
    reset();open_registered();phase=5;check(__wrap_sceVideoOutClose(7)==-105,"close error preserved");ps4java_gpu_video_stats(&stats);check(stats.errors==1&&!stats.closed&&stats.handle==7,"failed close retains observed ownership");
    reset();open_registered();delayed=1;check(ps4java_gpu_video_wait(1)==0,"submission arriving from another thread after wait entry is accepted");
    ps4java_gpu_video_stats(&stats);check(delay_started&&delay_code==0&&now>=3000,"real delayed worker performed the submission");
    check(status_calls>0&&!status_before_submission,"status queried only after observed real submission");
    check(stats.submitted==1&&stats.acknowledged==1&&stats.last_submitted==1&&stats.last_acknowledged==1&&!stats.errors,"delayed submission and exact acknowledgment retained");
    reset();open_registered();check(ps4java_gpu_video_wait(1)==ETIMEDOUT,"absent asynchronous submission times out");
    ps4java_gpu_video_stats(&stats);check(!status_calls&&!stats.submitted&&!stats.acknowledged&&now>=1900000&&now<=2000000,"no status or completion invented while waiting for submission");
    reset();open_registered();delayed=1;phase=3;check(ps4java_gpu_video_wait(1)==EPROTO&&delay_started&&delay_code==-103,"late failed submission cannot pass");
    ps4java_gpu_video_stats(&stats);check(stats.errors==1&&!stats.submitted&&!stats.acknowledged&&!status_calls,"late submission failure retains error without querying status");
    reset();open_registered();delayed=1;pending=1;check(ps4java_gpu_video_wait(1)==ETIMEDOUT,"late submission and pending flip share one bounded deadline");
    check(now>=1900000&&now<=2000000,"submission plus acknowledgment budget remains bounded");
    reset();open_registered();delayed=1;stale_status=1;check(ps4java_gpu_video_wait(1)==ETIMEDOUT,"stale flip ID never proves delayed frame");
    ps4java_gpu_video_stats(&stats);check(stats.submitted==1&&!stats.acknowledged,"stale acknowledgment does not increase count");
    check(ps4java_gpu_video_wait(0)==EINVAL,"invalid expected frame rejected");
    printf("{\"status\":\"passed_typed_video_forwarding_reference\",\"checks\":%d,\"consoleTested\":false,\"hardwarePresentationVerified\":false}\n",checks);return 0;
}
