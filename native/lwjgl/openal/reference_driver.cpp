/* PC-only typed AudioOut responses. No firmware or audio device is executed. */
#include <jni.h>
#include <orbis/AudioOut.h>
#include <orbis/Sysmodule.h>
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <thread>
namespace {
struct Driver {
    std::mutex mutex;
    unsigned checks{},opens{},writes{},drains{},closes{},peak{};
    uint64_t energy{};
    bool active{};
    std::thread::id owner;
    const int16_t *pending{};
    uint32_t checksum{};
} driver;
void check(bool value,const char *stage) { ++driver.checks;if(!value){std::fprintf(stderr,"OPENAL_JAVA_REFERENCE_DRIVER_FAIL %s\n",stage);std::abort();} }
uint32_t checksum(const int16_t *p) {uint32_t v{2166136261U};for(unsigned i{0};i<512;++i)v=(v^static_cast<uint16_t>(p[i]))*16777619U;return v;}
}
extern "C" uint32_t sceSysmoduleLoadModuleInternal(enum OrbisSysModuleInternal module) { std::lock_guard lock{driver.mutex};check(module==ORBIS_SYSMODULE_INTERNAL_AUDIOOUT,"public AudioOut module");return 0; }
extern "C" int32_t sceAudioOutInit(void) { return 0; }
extern "C" int32_t sceAudioOutOpen(OrbisUserServiceUserId user,enum OrbisAudioOutPort port,int32_t index,uint32_t frames,uint32_t rate,uint32_t format)
{
    std::lock_guard lock{driver.mutex};++driver.opens;
    check(!driver.active && user==255 && port==ORBIS_AUDIO_OUT_PORT_TYPE_MAIN && index==0,"one SYSTEM MAIN owner");
    check(frames==256 && rate==48000 && format==ORBIS_AUDIO_OUT_PARAM_FORMAT_S16_STEREO,"256-frame stereo S16 at48k");
    if(std::getenv("PS4JAVA_OPENAL_REFERENCE_OPEN_FAILURE"))return -2137325567;
    driver.active=true;driver.owner=std::this_thread::get_id();return 31;
}
extern "C" int32_t sceAudioOutOutput(int32_t handle,const void *ptr)
{
    if(ptr)std::this_thread::sleep_for(std::chrono::milliseconds{5});
    std::lock_guard lock{driver.mutex};check(driver.active && handle==31 && driver.owner==std::this_thread::get_id(),"only mixer owner calls Output");
    if(!ptr) {++driver.drains;if(driver.pending)check(checksum(driver.pending)==driver.checksum,"stable queued PCM until wait");driver.pending=nullptr;return 256;}
    ++driver.writes;check(!driver.pending && (reinterpret_cast<uintptr_t>(ptr)&15)==0,"one aligned owned queued block");
    driver.pending=static_cast<const int16_t*>(ptr);driver.checksum=checksum(driver.pending);
    for(unsigned i{0};i<512;++i){const int value=driver.pending[i];driver.peak=std::max(driver.peak,static_cast<unsigned>(value<0?-value:value));driver.energy+=static_cast<uint64_t>(int64_t(value)*value);}
    return 256;
}
extern "C" int32_t sceAudioOutClose(int32_t handle)
{
    std::lock_guard lock{driver.mutex};++driver.closes;check(driver.active && handle==31 && driver.owner==std::this_thread::get_id(),"only mixer owner closes native port");
    if(driver.pending)check(checksum(driver.pending)==driver.checksum,"queued PCM not freed before Close");driver.active=false;driver.pending=nullptr;return 0;
}
extern "C" JNIEXPORT jstring JNICALL Java_OpenALReferenceDriver_snapshot(JNIEnv *env,jclass cls)
{
    (void)cls;std::lock_guard lock{driver.mutex};char text[768];std::snprintf(text,sizeof(text),"{\"checks\":%u,\"opens\":%u,\"writes\":%u,\"drains\":%u,\"closes\":%u,\"peak\":%u,\"energy\":%llu,\"portRetained\":%s,\"pendingBuffer\":%s,\"typedFirmwareResponsesSupplied\":true,\"consoleTested\":false,\"audioOutPcmSubmitted\":false,\"audibleToneConfirmed\":false}",driver.checks,driver.opens,driver.writes,driver.drains,driver.closes,driver.peak,static_cast<unsigned long long>(driver.energy),driver.active?"true":"false",driver.pending?"true":"false");return env->NewStringUTF(text);
}
