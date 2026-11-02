#include "audio_probe.h"
#include <orbis/AudioOut.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
static Ps4JavaPcmDevice device;
static void mark(void(*trace)(const char*),const char* message){if(trace)trace(message);}
extern "C" int ps4java_audio_probe(int user,Ps4JavaAudioProbeReport* report,void(*trace)(const char*)) {
    if(!report)return EINVAL;
    memset(report,0,sizeof(*report));report->attempted=1;report->hardware_source=ps4java_pcm_hardware_source();
    mark(trace,"Audio PCM native open");report->open_code=ps4java_pcm_open(&device,user);
    if(report->open_code){report->sink=device.stats;report->code=report->open_code;return report->code;}
    int16_t block[PS4JAVA_PCM_FRAMES*2]={0};
    report->tone_code=ps4java_pcm_write(&device,block,PS4JAVA_PCM_FRAMES);
    mark(trace,"Audio PCM tone begin");
    const unsigned total=96*PS4JAVA_PCM_FRAMES;
    for(unsigned b=0;b<96 && !report->tone_code;++b) {
        for(unsigned i=0;i<PS4JAVA_PCM_FRAMES;++i) {
            unsigned n=b*PS4JAVA_PCM_FRAMES+i,phase=(n*440U)%PS4JAVA_PCM_RATE;
            int value=phase<24000?int(phase*4096U/24000)-2048:2048-int((phase-24000)*4096U/24000);
            unsigned fade=n<256?n:(total-1-n<256?total-1-n:256);
            value=value*int(fade)/256;block[i*2]=block[i*2+1]=(int16_t)value;
            unsigned peak=value<0?unsigned(-value):unsigned(value);if(peak>report->peak_sample)report->peak_sample=peak;
        }
        report->tone_code=ps4java_pcm_write(&device,block,PS4JAVA_PCM_FRAMES);
        if(!report->tone_code){++report->tone_blocks;report->tone_frames+=PS4JAVA_PCM_FRAMES;}
    }
    mark(trace,"Audio PCM tone returned");
    report->mute_code=ps4java_pcm_set_muted(&device,1);
    mark(trace,"Audio PCM native close");report->close_code=ps4java_pcm_close(&device);
    mark(trace,"Audio PCM native close returned");
    report->sink=device.stats;report->handle_released=device.handle<0;
    report->canaries_valid=device.before==UINT64_C(0x50c4a0d10a47b33f) && device.after==UINT64_C(0x50c4a0d10a47b33f);
    report->code=report->tone_code?report->tone_code:(report->mute_code?report->mute_code:report->close_code);
    report->completed=!report->code && report->tone_blocks==96 && report->tone_frames==total && report->handle_released && report->canaries_valid;
    return report->code;
}
extern "C" int ps4java_audio_probe_format(const Ps4JavaAudioProbeReport* r,char* out,size_t size) {
    if(!out || !size)return EINVAL;out[0]=0;
    if(!r || (r->hardware_source!=0 && r->hardware_source!=1) || (r->attempted!=0 && r->attempted!=1) ||
        (r->completed!=0 && r->completed!=1) || (r->handle_released!=0 && r->handle_released!=1) ||
        (r->canaries_valid!=0 && r->canaries_valid!=1) || r->tone_blocks>96 || r->tone_frames>96*256 || r->peak_sample>2048)return EINVAL;
    bool pass=r->hardware_source==1 && r->attempted==1 && r->completed==1 && r->code==0 && r->open_code==0 &&
        r->tone_code==0 && r->mute_code==0 && r->close_code==0 && r->handle_released==1 && r->canaries_valid==1 &&
        r->tone_blocks==96 && r->tone_frames==24576 && r->peak_sample>0 && r->sink.module_code==0 &&
        (r->sink.init_code==0 || (uint32_t)r->sink.init_code==ORBIS_AUDIO_OUT_ERROR_ALREADY_INIT) &&
        r->sink.open_code>0 && r->sink.write_code>=0 && r->sink.drain_code>=0 && r->sink.output_errors==0 &&
        r->sink.submitted_blocks==98 && r->sink.submitted_frames==25088 && r->sink.silence_blocks==2 && r->sink.close_code>=0;
    int n=snprintf(out,size,"{\"attempted\":%s,\"hardwareSource\":%s,\"code\":%d,\"openCode\":%d,\"toneCode\":%d,"
        "\"muteCode\":%d,\"closeCode\":%d,\"moduleCode\":%d,\"initCode\":%d,\"nativeHandleCode\":%d,"
        "\"writeCode\":%d,\"drainCode\":%d,\"nativeCloseCode\":%d,\"completed\":%s,\"handleReleased\":%s,\"canariesValid\":%s,"
        "\"sampleRate\":48000,\"channels\":2,\"bitsPerSample\":16,\"blockFrames\":256,\"toneFrequencyHz\":440,"
        "\"toneBlocks\":%u,\"toneFrames\":%u,\"peakSample\":%u,\"submittedBlocks\":%u,\"submittedFrames\":%u,"
        "\"silenceBlocks\":%u,\"drainCalls\":%u,\"outputErrors\":%u,\"audioOutPcmSubmitted\":%s,"
        "\"audibleToneConfirmed\":false,\"javaOpenALVerified\":false,\"completeLwjglRuntime\":false,\"nativePlay\":false}",
        r->attempted?"true":"false",r->hardware_source?"true":"false",r->code,r->open_code,r->tone_code,r->mute_code,r->close_code,
        r->sink.module_code,r->sink.init_code,r->sink.open_code,r->sink.write_code,r->sink.drain_code,r->sink.close_code,
        r->completed?"true":"false",r->handle_released?"true":"false",r->canaries_valid?"true":"false",
        r->tone_blocks,r->tone_frames,r->peak_sample,r->sink.submitted_blocks,r->sink.submitted_frames,
        r->sink.silence_blocks,r->sink.drain_calls,r->sink.output_errors,pass?"true":"false");
    if(n<0 || (size_t)n>=size){out[0]=0;return ERANGE;}return 0;
}
