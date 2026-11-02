/* Typed OpenOrbis ABI reference: supplies firmware responses, never hardware. */
#include "audio_probe.h"
#include <orbis/AudioOut.h>
#include <orbis/Sysmodule.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks;
static void check(bool ok,const char* label){++checks;if(!ok){fprintf(stderr,"AUDIO_REFERENCE_FAIL %s\n",label);exit(1);}}
struct Driver {
    int module,init,open,close_failures,fail_write_at,fail_drain_at,corrupt;
    unsigned module_calls,init_calls,open_calls,write_calls,drain_calls,close_calls;
    bool active;const int16_t* pending;unsigned checksum;
};
static Driver driver;
static Ps4JavaPcmDevice* active_device;
static unsigned checksum(const int16_t* p){unsigned value=2166136261U;for(unsigned i=0;i<512;++i)value=(value^(unsigned short)p[i])*16777619U;return value;}
static void reset(){check(!driver.active,"reset never abandons open port");driver={};driver.open=31;active_device=nullptr;}
extern "C" uint32_t sceSysmoduleLoadModuleInternal(enum OrbisSysModuleInternal id){
    ++driver.module_calls;check(id==ORBIS_SYSMODULE_INTERNAL_AUDIOOUT,"typed AudioOut module");return (uint32_t)driver.module;
}
extern "C" int32_t sceAudioOutInit(void){++driver.init_calls;return driver.init;}
extern "C" int32_t sceAudioOutOpen(OrbisUserServiceUserId user,enum OrbisAudioOutPort port,int32_t index,uint32_t frames,uint32_t rate,uint32_t format){
    ++driver.open_calls;check(user==255 || user==12,"existing/system user only");check(port==ORBIS_AUDIO_OUT_PORT_TYPE_MAIN && index==0,"main port/index");
    check(frames==256 && rate==48000 && format==ORBIS_AUDIO_OUT_PARAM_FORMAT_S16_STEREO,"bounded stereo S16 ABI");
    if(driver.open>0)driver.active=true;return driver.open;
}
extern "C" int32_t sceAudioOutOutput(int32_t handle,const void* value){
    check(driver.active && handle==driver.open,"output owns exact live handle");
    if(!value){
        ++driver.drain_calls;
        if(driver.fail_drain_at==(int)driver.drain_calls)return -43;
        if(driver.pending)check(checksum(driver.pending)==driver.checksum,"queued PCM unchanged until drain");
        driver.pending=nullptr;return 0;
    }
    ++driver.write_calls;check(!driver.pending,"one outstanding PCM buffer");check(((uintptr_t)value&15)==0,"16-byte PCM alignment");
    driver.pending=(const int16_t*)value;driver.checksum=checksum(driver.pending);
    if(driver.corrupt && active_device)active_device->after=0;
    if(driver.fail_write_at==(int)driver.write_calls)return -42;
    return 0;
}
extern "C" int32_t sceAudioOutClose(int32_t handle){
    ++driver.close_calls;check(driver.active && handle==driver.open,"close owns exact handle");
    if(driver.close_failures){--driver.close_failures;return -44;}
    driver.pending=nullptr;driver.active=false;return 0;
}
struct WrongThread {Ps4JavaPcmDevice* device;int write,drain,mute,close;};
static void* other(void* ptr){WrongThread* x=(WrongThread*)ptr;int16_t pcm[512]={0};
    x->write=ps4java_pcm_write(x->device,pcm,256);x->drain=ps4java_pcm_drain(x->device);
    x->mute=ps4java_pcm_set_muted(x->device,1);x->close=ps4java_pcm_close(x->device);return nullptr;}
static unsigned markers;
static void stage(const char* value){static const char* sequence[]={"Audio PCM native open","Audio PCM tone begin","Audio PCM tone returned","Audio PCM native close","Audio PCM native close returned"};
    check(markers<5 && !strcmp(sequence[markers],value),"ordered native audio markers");++markers;}
int main(){
    reset();check(ps4java_pcm_hardware_source()==0,"reference never identifies hardware");
    check(ps4java_pcm_open(nullptr,255)==EINVAL,"null device");
    Ps4JavaPcmDevice d={};active_device=&d;int16_t samples[512];for(int i=0;i<512;++i)samples[i]=(int16_t)(i-256);
    check(ps4java_pcm_write(&d,samples,256)==EBADF,"write before open");
    check(ps4java_pcm_open(&d,12)==0,"open valid");check(ps4java_pcm_open(&d,12)==EBUSY,"double open rejected");
    check(ps4java_pcm_write(&d,nullptr,256)==EINVAL,"null input");check(ps4java_pcm_write(&d,samples,0)==EINVAL,"empty input");
    check(ps4java_pcm_write(&d,samples,257)==EINVAL,"oversized frames");check(ps4java_pcm_write(&d,samples,(size_t)-1)==EINVAL,"overflow length");
    check(ps4java_pcm_write(&d,d.pcm,256)==EINVAL,"internal buffer alias rejected");
    check(ps4java_pcm_set_muted(&d,2)==EINVAL,"invalid mute");
    check(ps4java_pcm_write(&d,samples,128)==0,"short write padded");
    check(!memcmp(samples,d.pcm,128*4),"copied complete stereo frames");
    for(int i=256;i<512;++i)check(d.pcm[i]==0,"short tail silence");
    check(ps4java_pcm_set_muted(&d,1)==0 && !driver.pending,"mute waits queued PCM");
    check(ps4java_pcm_write(&d,samples,256)==0,"muted write");for(int i=0;i<512;++i)check(d.pcm[i]==0,"muted stereo silence");
    WrongThread x={&d};pthread_t thread;check(pthread_create(&thread,nullptr,other,&x)==0,"real other thread started");
    check(pthread_join(thread,nullptr)==0,"real other thread joined");check(x.write==EPERM && x.drain==EPERM && x.mute==EPERM && x.close==EPERM,"single owner enforced");
    check(ps4java_pcm_close(&d)==0 && d.handle==-1 && !driver.pending,"close releases and drains");
    unsigned closes=driver.close_calls;check(ps4java_pcm_close(&d)==0 && driver.close_calls==closes,"idempotent close no duplicate native call");
    check(ps4java_pcm_write(&d,samples,256)==EBADF,"closed port rejects write");
    reset();driver.module=-7;d={};check(ps4java_pcm_open(&d,255)==-7 && driver.init_calls==0 && driver.open_calls==0,"module failure stops initialization");
    reset();driver.init=-8;d={};check(ps4java_pcm_open(&d,255)==-8 && driver.open_calls==0,"init failure stops open");
    reset();driver.init=(int32_t)ORBIS_AUDIO_OUT_ERROR_ALREADY_INIT;d={};check(ps4java_pcm_open(&d,255)==0,"already initialized accepted precisely");check(ps4java_pcm_close(&d)==0,"close already-init port");
    reset();driver.open=0;d={};check(ps4java_pcm_open(&d,255)==EIO && driver.close_calls==0,"zero handle rejected");
    reset();driver.open=-9;d={};check(ps4java_pcm_open(&d,255)==-9 && driver.close_calls==0,"negative handle preserved");
    reset();d={};check(ps4java_pcm_open(&d,255)==0,"open submit failure fixture");driver.fail_write_at=1;
    check(ps4java_pcm_write(&d,samples,256)==-42 && d.pending==1,"failed submit retains ownership");
    check(ps4java_pcm_write(&d,samples,256)==EIO,"faulted port stops writes");
    check(ps4java_pcm_close(&d)==0 && !driver.active && !driver.pending,"failed submit closes after drain");
    reset();d={};check(ps4java_pcm_open(&d,255)==0 && ps4java_pcm_write(&d,samples,256)==0,"open drain failure fixture");driver.fail_drain_at=1;
    unsigned saved=checksum(d.pcm);check(ps4java_pcm_write(&d,samples,128)==-43 && checksum(d.pcm)==saved && d.pending==1,"failed wait never overwrites submitted memory");
    check(ps4java_pcm_close(&d)==0 && !driver.active,"recovering drain releases handle");
    reset();d={};check(ps4java_pcm_open(&d,255)==0,"open close failure fixture");driver.close_failures=1;
    check(ps4java_pcm_close(&d)==-44 && d.handle==31 && driver.active,"failed close retains ownership");
    check(ps4java_pcm_open(&d,255)==EBUSY,"cannot replace retained failed-close handle");
    check(ps4java_pcm_close(&d)==0 && !driver.active,"bounded caller close retry succeeds");
    reset();d={};active_device=&d;check(ps4java_pcm_open(&d,255)==0,"open corruption fixture");driver.corrupt=1;
    check(ps4java_pcm_write(&d,samples,256)==EOVERFLOW && d.faulted,"native canary corruption detected");
    check(ps4java_pcm_close(&d)==EOVERFLOW && !driver.active,"corruption failure still releases port");
    for(int i=0;i<12;++i){reset();d={};check(ps4java_pcm_open(&d,255)==0 && ps4java_pcm_write(&d,samples,256)==0 && ps4java_pcm_close(&d)==0,"repeated owned lifecycle");}
    reset();Ps4JavaAudioProbeReport report;markers=0;
    check(ps4java_audio_probe(255,&report,stage)==0 && markers==5,"automatic tone completion/markers");
    check(report.completed && report.handle_released && report.canaries_valid && report.hardware_source==0,"native API completion stays reference");
    check(report.tone_blocks==96 && report.tone_frames==24576 && report.peak_sample>0 && report.peak_sample<=2048,"bounded low-amplitude tone");
    check(report.sink.submitted_blocks==98 && report.sink.submitted_frames==25088 && report.sink.silence_blocks==2 && report.sink.drain_calls==98 && report.sink.output_errors==0,"exact PCM accounting");
    struct {uint64_t before;char json[1800];uint64_t after;} guarded={UINT64_C(0x55aa55aa),{},UINT64_C(0xaa55aa55)};
    check(ps4java_audio_probe_format(&report,guarded.json,sizeof(guarded.json))==0,"audio JSON formatter");
    check(strstr(guarded.json,"\"audioOutPcmSubmitted\":false") && strstr(guarded.json,"\"audibleToneConfirmed\":false") && strstr(guarded.json,"\"javaOpenALVerified\":false"),"PC JSON never proves audible/hardware/OpenAL");
    check(guarded.before==UINT64_C(0x55aa55aa) && guarded.after==UINT64_C(0xaa55aa55),"formatter output canaries");
    char short_out[4]={'x','x','x','x'};check(ps4java_audio_probe_format(&report,short_out,sizeof(short_out))==ERANGE && short_out[0]==0,"short JSON cleared");
    Ps4JavaAudioProbeReport malformed=report;malformed.hardware_source=2;check(ps4java_audio_probe_format(&malformed,guarded.json,sizeof(guarded.json))==EINVAL && guarded.json[0]==0,"invalid hardware flag rejected");
    malformed=report;malformed.peak_sample=2049;check(ps4java_audio_probe_format(&malformed,guarded.json,sizeof(guarded.json))==EINVAL,"unbounded peak rejected");
    check(ps4java_audio_probe_format(nullptr,guarded.json,sizeof(guarded.json))==EINVAL,"null JSON report rejected");
    check(ps4java_audio_probe_format(&report,nullptr,100)==EINVAL,"null JSON output rejected");
    reset();driver.fail_write_at=4;check(ps4java_audio_probe(255,&report,nullptr)==-42 && report.tone_blocks==2 && report.handle_released && !report.completed,"tone error stops and cleans port");
    check(ps4java_audio_probe_format(&report,guarded.json,sizeof(guarded.json))==0 && strstr(guarded.json,"\"audioOutPcmSubmitted\":false"),"partial tone cannot prove audio");
    reset();check(ps4java_audio_probe(255,&report,nullptr)==0,"repeat automatic tone");
    check(ps4java_audio_probe_format(&report,guarded.json,sizeof(guarded.json))==0,"final reference JSON");
    printf("AUDIO_PCM_REFERENCE_PASS checks=%u hardware=0\n",checks);puts(guarded.json);return 0;
}
