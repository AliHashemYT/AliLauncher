/* 1.41 PCM sink using the public OpenOrbis typed AudioOut interfaces. */
#include "orbis_pcm.h"
#include <orbis/AudioOut.h>
#include <orbis/Sysmodule.h>
#include <errno.h>
#include <string.h>
#define CANARY UINT64_C(0x50c4a0d10a47b33f)
enum { NEW=0,OPENING=1,OPEN=2,CLOSED=3 };
static int owned(Ps4JavaPcmDevice* d) {
    if(!d)return EINVAL;
    if(d->state!=OPEN || d->handle<=0)return EBADF;
    return pthread_equal(d->owner,pthread_self())?0:EPERM;
}
static int guards(Ps4JavaPcmDevice* d){return d->before==CANARY && d->after==CANARY?0:EOVERFLOW;}
int ps4java_pcm_hardware_source(void) {
#ifdef PS4JAVA_AUDIO_REFERENCE
    return 0;
#else
    return 1;
#endif
}
int ps4java_pcm_open(Ps4JavaPcmDevice* d,int requested_user) {
    if(!d)return EINVAL;
    if(d->state!=NEW && d->state!=CLOSED)return EBUSY;
    memset(d,0,sizeof(*d));d->state=OPENING;d->handle=-1;d->owner=pthread_self();
    d->before=d->after=CANARY;d->stats.open_code=-1;d->stats.close_code=-1;
    d->stats.requested_user_id=requested_user;
    d->stats.selected_user_id=ORBIS_USER_SERVICE_USER_ID_SYSTEM;
    d->stats.module_code=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_AUDIOOUT);
    if(d->stats.module_code!=0){d->state=CLOSED;return d->stats.module_code;}
    d->stats.init_code=sceAudioOutInit();
    if(d->stats.init_code!=0 && (uint32_t)d->stats.init_code!=ORBIS_AUDIO_OUT_ERROR_ALREADY_INIT){
        d->state=CLOSED;return d->stats.init_code;
    }
    /* Match the public OpenOrbis v0.5.4 audio-wav and PS4CheatsManager route.
     * This is one justified selection, with no retry or parameter sweep. */
    d->stats.open_attempted=1;
    d->stats.open_code=sceAudioOutOpen(d->stats.selected_user_id,ORBIS_AUDIO_OUT_PORT_TYPE_MAIN,0,PS4JAVA_PCM_FRAMES,
        PS4JAVA_PCM_RATE,ORBIS_AUDIO_OUT_PARAM_FORMAT_S16_STEREO);
    if(d->stats.open_code<=0){d->state=CLOSED;return d->stats.open_code<0?d->stats.open_code:EIO;}
    d->handle=d->stats.open_code;d->stats.did_open=1;d->state=OPEN;return 0;
}
int ps4java_pcm_drain(Ps4JavaPcmDevice* d) {
    int code=owned(d);if(code)return code;
    if(!d->pending)return 0;
    ++d->stats.drain_calls;d->stats.drain_code=sceAudioOutOutput(d->handle,NULL);
    if(d->stats.drain_code<0){++d->stats.output_errors;d->faulted=1;return d->stats.drain_code;}
    d->pending=0;code=guards(d);
    if(code){++d->stats.output_errors;d->faulted=1;return code;}
    return 0;
}
int ps4java_pcm_write(Ps4JavaPcmDevice* d,const int16_t* input,size_t frames) {
    int code=owned(d);if(code)return code;
    if(!input || !frames || frames>PS4JAVA_PCM_FRAMES)return EINVAL;
    if(d->faulted)return EIO;
    uintptr_t begin=(uintptr_t)input,end=begin+frames*PS4JAVA_PCM_CHANNELS*sizeof(*input);
    uintptr_t pcm=(uintptr_t)d->pcm,pcm_end=pcm+sizeof(d->pcm);
    if(end<begin || (begin<pcm_end && end>pcm))return EINVAL;
    code=ps4java_pcm_drain(d);if(code)return code;
    code=guards(d);if(code){d->faulted=1;return code;}
    memset(d->pcm,0,sizeof(d->pcm));
    if(!d->muted)memcpy(d->pcm,input,frames*PS4JAVA_PCM_CHANNELS*sizeof(*input));
    int silent=1;for(size_t i=0;i<PS4JAVA_PCM_FRAMES*PS4JAVA_PCM_CHANNELS;++i)if(d->pcm[i]){silent=0;break;}
    /* Even a failed submit may leave ownership uncertain. Keep the buffer until
     * drain or successful Close releases the port; do not try another write. */
    d->pending=1;d->stats.write_code=sceAudioOutOutput(d->handle,d->pcm);
    if(d->stats.write_code<0){++d->stats.output_errors;d->faulted=1;return d->stats.write_code;}
    ++d->stats.submitted_blocks;d->stats.submitted_frames+=PS4JAVA_PCM_FRAMES;
    if(silent)++d->stats.silence_blocks;
    code=guards(d);if(code){++d->stats.output_errors;d->faulted=1;return code;}
    return 0;
}
int ps4java_pcm_set_muted(Ps4JavaPcmDevice* d,int muted) {
    int code=owned(d);if(code)return code;
    if(muted!=0 && muted!=1)return EINVAL;
    code=ps4java_pcm_drain(d);if(code)return code;
    d->muted=muted;return 0;
}
int ps4java_pcm_close(Ps4JavaPcmDevice* d) {
    if(!d)return EINVAL;
    if(d->state==CLOSED)return 0;
    int code=owned(d);if(code)return code;
    int first=ps4java_pcm_set_muted(d,1);
    if(!first && !d->faulted) {
        int16_t silence[PS4JAVA_PCM_FRAMES*PS4JAVA_PCM_CHANNELS]={0};
        first=ps4java_pcm_write(d,silence,PS4JAVA_PCM_FRAMES);
        int drain=ps4java_pcm_drain(d);if(!first)first=drain;
    }
    d->stats.close_code=sceAudioOutClose(d->handle);
    if(d->stats.close_code<0)return first?first:d->stats.close_code;
    d->handle=-1;d->pending=0;d->state=CLOSED;
    memset(d->pcm,0,sizeof(d->pcm));
    return first;
}
