#include "audio_observer.h"
#include "../../audio/v141/orbis_pcm.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
static const char* scenario;
static unsigned forwards_open,forwards_write,forwards_close;
static int16_t pcm[512];
extern int __wrap_ps4java_pcm_open(Ps4JavaPcmDevice*,int);
extern int __wrap_ps4java_pcm_write(Ps4JavaPcmDevice*,const int16_t*,size_t);
extern int __wrap_ps4java_pcm_close(Ps4JavaPcmDevice*);
void ps4java_gpu_trace(const char* name,int stage,int code){(void)name;(void)stage;(void)code;}
int __real_ps4java_pcm_open(Ps4JavaPcmDevice* d,int user){
    ++forwards_open;memset(d,0,sizeof(*d));d->handle=-1;d->stats.requested_user_id=user;d->stats.selected_user_id=255;
    if(!strcmp(scenario,"open-failure"))return EIO;
    d->handle=7;d->owner=pthread_self();return 0;
}
int __real_ps4java_pcm_write(Ps4JavaPcmDevice* d,const int16_t* samples,size_t frames){
    ++forwards_write;if(!strcmp(scenario,"write-failure"))return EIO;
    if(d->pending){d->pending=0;++d->stats.drain_calls;}
    memcpy(d->pcm,samples,frames*2*sizeof(*samples));
    if(!strcmp(scenario,"changed-copy"))d->pcm[0]^=1;
    d->pending=1;++d->stats.submitted_blocks;d->stats.submitted_frames+=256;return 0;
}
int __real_ps4java_pcm_close(Ps4JavaPcmDevice* d){
    ++forwards_close;if(!strcmp(scenario,"close-failure"))return EIO;
    if(d->pending&&strcmp(scenario,"missing-drain"))++d->stats.drain_calls;
    d->pending=0;d->handle=-1;return 0;
}
static void* foreign_write(void* p){__wrap_ps4java_pcm_write(p,pcm,256);return NULL;}
int main(int argc,char** argv){
    if(argc!=2)return 2;scenario=argv[1];Ps4JavaPcmDevice d={0};
    int open=__wrap_ps4java_pcm_open(&d,255);
    if(open==0){for(int i=0;i<512;i++)pcm[i]=!strcmp(scenario,"silent")?0:(int16_t)(i%2?-32768:32767);
        if(!strcmp(scenario,"wrong-owner")){pthread_t t;if(pthread_create(&t,NULL,foreign_write,&d))return 3;pthread_join(t,NULL);}
        else __wrap_ps4java_pcm_write(&d,pcm,256);
        __wrap_ps4java_pcm_close(&d);
    }
    int expected=!strcmp(scenario,"success");Ps4JavaAudioStats s;ps4java_gpu_audio_stats(&s);
    if(ps4java_gpu_audio_verified()!=expected||forwards_open!=1||forwards_write!=(open==0)||forwards_close!=(open==0))return 4;
    if(expected&&(s.opens!=1||s.closed!=1||s.nonzero_blocks!=1||s.energy!=16776960||s.peak!=32768||s.pending||s.handle!=-1))return 5;
    printf("{\"case\":\"%s\",\"status\":\"passed_actual_audio_observer_reference\",\"forwardedOpen\":%u,\"forwardedWrites\":%u,\"forwardedClose\":%u,\"hardwarePositiveAccepted\":false}\n",scenario,forwards_open,forwards_write,forwards_close);return 0;
}
