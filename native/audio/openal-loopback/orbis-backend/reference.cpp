// Real source-built OpenAL backend with supplied typed AudioOut responses.
// No firmware is executed and no PC audio device is opened.
#include <AL/al.h>
#include <AL/alc.h>
#include <AL/alext.h>
#include <orbis/AudioOut.h>
#include <orbis/Sysmodule.h>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <thread>
static std::atomic<unsigned> Checks{};
static void check(bool ok,const char *label) { ++Checks; if(!ok) { std::fprintf(stderr,"AUDIOOUT_REFERENCE_FAIL %s\n",label); std::exit(1); } }
struct Driver {
    std::mutex mutex;
    int openCode{31}, failWriteAt{}, failDrainAt{}, closeFailures{};
    unsigned opens{}, closes{}, writes{}, drains{}, peak{};
    uint64_t energy{};
    bool active{};
    std::thread::id owner;
    const int16_t *pending{};
    uint32_t checksum{};
};
static Driver driver;
static uint32_t checksum(const int16_t *pcm) { uint32_t v{2166136261U};for(unsigned i{0};i<512;++i)v=(v^static_cast<uint16_t>(pcm[i]))*16777619U;return v; }
extern "C" uint32_t sceSysmoduleLoadModuleInternal(enum OrbisSysModuleInternal id)
{ check(id==ORBIS_SYSMODULE_INTERNAL_AUDIOOUT,"actual public AudioOut module");return 0; }
extern "C" int32_t sceAudioOutInit(void) { return 0; }
extern "C" int32_t sceAudioOutOpen(OrbisUserServiceUserId user,enum OrbisAudioOutPort port,int32_t index,uint32_t frames,uint32_t rate,uint32_t format)
{
    std::lock_guard lock{driver.mutex}; ++driver.opens;
    check(user==255 && port==ORBIS_AUDIO_OUT_PORT_TYPE_MAIN && index==0,"verified SYSTEM MAIN route");
    check(frames==256 && rate==48000 && format==ORBIS_AUDIO_OUT_PARAM_FORMAT_S16_STEREO,"fixed format and period");
    check(!driver.active,"one MAIN owner");
    if(driver.openCode>0) { driver.active=true; driver.owner=std::this_thread::get_id(); }
    return driver.openCode;
}
extern "C" int32_t sceAudioOutOutput(int32_t handle,const void *ptr)
{
    if(ptr) std::this_thread::sleep_for(std::chrono::milliseconds{5});
    std::lock_guard lock{driver.mutex};
    check(driver.active && handle==31 && driver.owner==std::this_thread::get_id(),"same real worker owns native output");
    if(!ptr) {
        ++driver.drains;
        if(driver.pending)check(checksum(driver.pending)==driver.checksum,"submitted PCM lifetime until wait");
        if(driver.failDrainAt==static_cast<int>(driver.drains))return -43;
        driver.pending=nullptr;return 256;
    }
    ++driver.writes;
    check(!driver.pending && (reinterpret_cast<uintptr_t>(ptr)&15)==0,"single pending aligned native PCM allocation");
    driver.pending=static_cast<const int16_t*>(ptr);driver.checksum=checksum(driver.pending);
    for(unsigned i{0};i<512;++i) {
        const int v=driver.pending[i];const unsigned magnitude=static_cast<unsigned>(v<0?-v:v);
        driver.peak=std::max(driver.peak,magnitude);driver.energy+=static_cast<uint64_t>(int64_t(v)*v);
    }
    return driver.failWriteAt==static_cast<int>(driver.writes) ? -42 : 256;
}
extern "C" int32_t sceAudioOutClose(int32_t handle)
{
    std::lock_guard lock{driver.mutex};++driver.closes;
    check(driver.active && handle==31 && driver.owner==std::this_thread::get_id(),"native Close on owning mixer worker");
    if(driver.pending)check(checksum(driver.pending)==driver.checksum,"close never observes freed or modified native buffer");
    if(driver.closeFailures) { --driver.closeFailures;return -44; }
    driver.pending=nullptr;driver.active=false;return 0;
}
static bool waitWrites(unsigned wanted) {
    for(unsigned i{0};i<200;++i) {
        { std::lock_guard lock{driver.mutex};if(driver.writes>=wanted)return true; }
        std::this_thread::sleep_for(std::chrono::milliseconds{10});
    }
    return false;
}
static void sleepBriefly() { std::this_thread::sleep_for(std::chrono::milliseconds{100}); }
int main(int argc,char **argv)
{
    check(argc==2,"explicit isolated reference case");const char *mode=argv[1];
    _putenv("ALSOFT_DRIVERS=orbis");_putenv("ALSOFT_LOGLEVEL=0");
    if(!std::strcmp(mode,"open-failure"))driver.openCode=-2137325567;
    else if(!std::strcmp(mode,"write-failure"))driver.failWriteAt=3;
    else if(!std::strcmp(mode,"drain-failure"))driver.failDrainAt=3;
    else if(!std::strcmp(mode,"close-retry"))driver.closeFailures=1;
    else if(!std::strcmp(mode,"close-quarantine"))driver.closeFailures=2;
    else check(!std::strcmp(mode,"normal"),"known reference case");
    check(alcOpenDevice("Unknown PS4 output")==nullptr,"unknown device rejected");
    check(alcCaptureOpenDevice(nullptr,48000,AL_FORMAT_STEREO16,256)==nullptr,"capture unsupported");
    ALCdevice *device=alcOpenDevice(nullptr);check(device!=nullptr,"default device resolves real Orbis backend");
    check(std::strstr(alcGetString(device,ALC_ALL_DEVICES_SPECIFIER),"PS4 AudioOut (SYSTEM MAIN)")!=nullptr,"registered backend identity with upstream device prefix");
    check(alcOpenDevice(nullptr)==nullptr,"second MAIN device rejected");
    ALCcontext *context=alcCreateContext(device,nullptr);
    if(!std::strcmp(mode,"open-failure")) {
        check(context==nullptr,"actual backend open failure stops OpenAL context startup");
        check(alcCloseDevice(device)==ALC_TRUE,"failed-open device destruction succeeds");
        std::lock_guard lock{driver.mutex};check(driver.opens==1 && !driver.writes && !driver.closes && !driver.active,"failed open no output or bogus Close");
    } else {
        check(context!=nullptr,"actual OpenAL context starts native owner worker");check(alcMakeContextCurrent(context)==ALC_TRUE,"context made current");
        ALuint buffer{},source{};alGenBuffers(1,&buffer);alGenSources(1,&source);
        std::array<int16_t,1536> samples{};
        for(size_t i{0};i<samples.size();++i)samples[i]=static_cast<int16_t>(std::sin(6.283185307179586*220*i/48000)*2048);
        alBufferData(buffer,AL_FORMAT_MONO16,samples.data(),sizeof(samples),48000);
        alSourcei(source,AL_BUFFER,buffer);alSourcei(source,AL_LOOPING,AL_TRUE);alSourcePlay(source);
        check(alGetError()==AL_NO_ERROR,"real OpenAL source/buffer/tone configuration");
        if(!std::strcmp(mode,"write-failure") || !std::strcmp(mode,"drain-failure")) {
            check(waitWrites(3),"native injected failure reached");sleepBriefly();
            ALCint connected{1};alcGetIntegerv(device,ALC_CONNECTED,1,&connected);check(connected==ALC_FALSE,"native output failure disconnects actual OpenAL device");
        } else {
            check(waitWrites(16),"real mixer rendered bounded PCM to native adapter");
            auto pause=reinterpret_cast<LPALCDEVICEPAUSESOFT>(alcGetProcAddress(device,"alcDevicePauseSOFT"));
            auto resume=reinterpret_cast<LPALCDEVICERESUMESOFT>(alcGetProcAddress(device,"alcDeviceResumeSOFT"));
            check(pause && resume,"real pause/resume entry points");pause(device);
            unsigned stopped{};{std::lock_guard lock{driver.mutex};stopped=driver.writes;}
            sleepBriefly();{std::lock_guard lock{driver.mutex};check(driver.writes==stopped,"stopped worker submits no further audio");}
            if(std::strcmp(mode,"close-quarantine")) {
                {std::lock_guard lock{driver.mutex};check(!driver.active && !driver.pending,"pause drains and releases real adapter ownership");}
                resume(device);check(waitWrites(stopped+8),"resume reopens fresh port and renders tone");
            }
        }
        alSourceStop(source);alSourcei(source,AL_BUFFER,0);alDeleteSources(1,&source);alDeleteBuffers(1,&buffer);
        check(alGetError()==AL_NO_ERROR,"source/buffer cleanup");alcMakeContextCurrent(nullptr);alcDestroyContext(context);
        check(alcCloseDevice(device)==ALC_TRUE,"context/device destroyed after worker joined");
        std::lock_guard lock{driver.mutex};
        if(!std::strcmp(mode,"close-quarantine")) {
            check(driver.active && driver.closes==2,"failed Close retains native port after one bounded retry");
            check(alcOpenDevice(nullptr)==nullptr,"quarantine forbids future MAIN acquisition");
        } else check(!driver.active && !driver.pending,"zero retained ports after success/recoverable failure");
        if(!std::strcmp(mode,"normal") || !std::strcmp(mode,"close-retry"))check(driver.energy>0 && driver.peak>0 && driver.peak<=32768,"actual OpenAL mixer generated bounded nonzero PCM");
    }
    std::printf("{\"status\":\"passed_source_built_orbis_backend_reference\",\"case\":\"%s\",\"checks\":%u,\"opens\":%u,\"writes\":%u,\"drains\":%u,\"closes\":%u,\"peak\":%u,\"portRetained\":%s,\"typedFirmwareResponsesSupplied\":true,\"consoleTested\":false,\"audioOutSubmitted\":false,\"audibleToneConfirmed\":false,\"javaOpenALVerified\":false}\n",mode,Checks.load(),driver.opens,driver.writes,driver.drains,driver.closes,driver.peak,driver.active?"true":"false");
}
