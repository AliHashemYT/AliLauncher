/* Observe the real immutable PCM sink; never replace its calls or results. */
#include "audio_observer.h"
#include "../../audio/v141/orbis_pcm.h"
#include <errno.h>
#include <string.h>
extern void ps4java_gpu_trace(const char*,int,int);
extern int __real_ps4java_pcm_open(Ps4JavaPcmDevice*,int);
extern int __real_ps4java_pcm_write(Ps4JavaPcmDevice*,const int16_t*,size_t);
extern int __real_ps4java_pcm_close(Ps4JavaPcmDevice*);
static pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
static Ps4JavaAudioStats stats={.open_code=ECANCELED,.close_code=ECANCELED,.handle=-1};
static pthread_t owner;
static Ps4JavaPcmDevice* device;
int __wrap_ps4java_pcm_open(Ps4JavaPcmDevice* d,int user){
    ps4java_gpu_trace("java-audio-before-pcm-open",0,0);
    int code=__real_ps4java_pcm_open(d,user);
    pthread_mutex_lock(&mutex);++stats.opens;stats.open_code=code;
    if(!code&&d){owner=pthread_self();device=d;stats.handle=d->handle;stats.pending=d->pending;
        stats.module_code=d->stats.module_code;stats.init_code=d->stats.init_code;stats.selected_user_id=d->stats.selected_user_id;}
    pthread_mutex_unlock(&mutex);ps4java_gpu_trace("java-audio-pcm-open",0,code);return code;
}
int __wrap_ps4java_pcm_write(Ps4JavaPcmDevice* d,const int16_t* data,size_t frames){
    uint64_t energy=0;unsigned peak=0;int valid=data&&frames>0&&frames<=PS4JAVA_PCM_FRAMES;
    if(valid)for(size_t i=0;i<frames*2;i++){int sample=data[i];unsigned magnitude=(unsigned)(sample<0?-sample:sample);energy+=magnitude;if(magnitude>peak)peak=magnitude;}
    int code=__real_ps4java_pcm_write(d,data,frames);
    pthread_mutex_lock(&mutex);
    if(d!=device||!device||!pthread_equal(owner,pthread_self()))++stats.ownership_errors;
    if(code)++stats.write_errors;
    else if(valid&&d){++stats.writes;stats.energy+=energy;if(energy)++stats.nonzero_blocks;if(peak>stats.peak)stats.peak=peak;
        if(memcmp(d->pcm,data,frames*2*sizeof(*data)))++stats.ownership_errors;
        stats.handle=d->handle;stats.pending=d->pending;}
    else ++stats.ownership_errors;
    pthread_mutex_unlock(&mutex);ps4java_gpu_trace("java-audio-pcm-write",0,code);return code;
}
int __wrap_ps4java_pcm_close(Ps4JavaPcmDevice* d){
    pthread_mutex_lock(&mutex);if(d!=device||!device||!pthread_equal(owner,pthread_self()))++stats.ownership_errors;pthread_mutex_unlock(&mutex);
    int code=__real_ps4java_pcm_close(d);
    pthread_mutex_lock(&mutex);stats.close_code=code;
    if(d){stats.handle=d->handle;stats.pending=d->pending;stats.submitted_blocks=d->stats.submitted_blocks;stats.submitted_frames=d->stats.submitted_frames;stats.drain_calls=d->stats.drain_calls;stats.output_errors=(int)d->stats.output_errors;}
    if(!code&&d&&d->handle==-1&&!d->pending){++stats.closed;device=NULL;}
    pthread_mutex_unlock(&mutex);ps4java_gpu_trace("java-audio-pcm-close",0,code);return code;
}
void ps4java_gpu_audio_stats(Ps4JavaAudioStats* out){pthread_mutex_lock(&mutex);*out=stats;pthread_mutex_unlock(&mutex);}
int ps4java_gpu_audio_verified(void){Ps4JavaAudioStats s;ps4java_gpu_audio_stats(&s);
    return s.opens==1&&s.closed==1&&!s.open_code&&!s.close_code&&!s.write_errors&&!s.ownership_errors&&s.handle==-1&&!s.pending&&!s.module_code&&
        (s.init_code==0||(uint32_t)s.init_code==UINT32_C(0x8026000e))&&s.selected_user_id==255&&!s.output_errors&&s.writes>0&&s.nonzero_blocks>0&&s.energy>0&&s.peak>0&&s.peak<=32768&&
        s.submitted_blocks>=s.writes&&s.submitted_frames==(uint64_t)s.submitted_blocks*256&&s.drain_calls>=s.submitted_blocks;
}
void ps4java_gpu_audio_json(FILE* out){Ps4JavaAudioStats s;ps4java_gpu_audio_stats(&s);
    fprintf(out,",\"audioPcm\":{\"opens\":%d,\"closed\":%d,\"openCode\":%d,\"closeCode\":%d,\"writeErrors\":%d,\"ownershipErrors\":%d,\"handle\":%d,\"pending\":%d,\"writes\":%u,\"nonzeroBlocks\":%u,\"energy\":%llu,\"peak\":%u,\"submittedBlocks\":%u,\"submittedFrames\":%u,\"drainCalls\":%u,\"moduleCode\":%d,\"initCode\":%d,\"selectedUserId\":%d,\"outputErrors\":%d}",
        s.opens,s.closed,s.open_code,s.close_code,s.write_errors,s.ownership_errors,s.handle,s.pending,s.writes,s.nonzero_blocks,(unsigned long long)s.energy,s.peak,s.submitted_blocks,s.submitted_frames,s.drain_calls,s.module_code,s.init_code,s.selected_user_id,s.output_errors);
}
