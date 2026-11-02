// PS4 Java project. GNU Library General Public License v2 or later.
// Integrates OpenAL Soft's real mixer with the public OpenOrbis AudioOut ABI.
#include "config.h"
#include "orbis_audioout.h"
#include "orbis_pcm.h"
#include <array>
#include <atomic>
#include <condition_variable>
#include <cstdint>
#include <cstring>
#include <exception>
#include <memory>
#include <mutex>
#include <thread>

namespace {
constexpr std::string_view DeviceName{"PS4 AudioOut (SYSTEM MAIN)"};
constexpr uint64_t Canary{UINT64_C(0x51414c50434d414c)};
// MAIN has a single owner. A failed Close quarantines its still-owned allocation
// for process lifetime and prevents any further port acquisition.
std::atomic<bool> PortReserved{false};
std::atomic<Ps4JavaPcmDevice*> QuarantinedPort{nullptr};

struct OrbisAudioOutBackend final : BackendBase {
    explicit OrbisAudioOutBackend(DeviceBase *device) : BackendBase{device} { }
    ~OrbisAudioOutBackend() override { stop(); if(mReserved && !QuarantinedPort.load()) PortReserved.store(false); }
    void open(std::string_view name) override;
    bool reset() override;
    void start() override;
    void stop() override;
    void mixerProc() noexcept;
    bool mReserved{};
    std::unique_ptr<Ps4JavaPcmDevice> mPort;
    std::atomic<bool> mKill{true};
    std::thread mThread;
    std::mutex mStartupMutex;
    std::condition_variable mStartupCondition;
    bool mStartupDone{};
    int mStartupCode{};
};

void OrbisAudioOutBackend::open(std::string_view name)
{
    if(!name.empty() && name!=DeviceName)
        throw al::backend_exception{al::backend_error::NoDevice, "Unknown PS4 AudioOut device: {}",name};
    mDeviceName=DeviceName;
    if(mReserved) return;
    if(QuarantinedPort.load() || PortReserved.exchange(true))
        throw al::backend_exception{al::backend_error::DeviceError,"PS4 MAIN port is already owned or quarantined"};
    mReserved=true;
}

bool OrbisAudioOutBackend::reset()
{
    if(mThread.joinable() || !mReserved || QuarantinedPort.load()) return false;
    mDevice->FmtChans=DevFmtStereo;
    mDevice->FmtType=DevFmtShort;
    mDevice->mSampleRate=PS4JAVA_PCM_RATE;
    mDevice->mUpdateSize=PS4JAVA_PCM_FRAMES;
    mDevice->mBufferSize=PS4JAVA_PCM_FRAMES*2;
    setDefaultChannelOrder();
    return true;
}

void OrbisAudioOutBackend::start()
{
    if(mThread.joinable() || !mReserved || QuarantinedPort.load())
        throw al::backend_exception{al::backend_error::DeviceError,"PS4 AudioOut backend cannot start"};
    mPort=std::make_unique<Ps4JavaPcmDevice>();
    mStartupDone=false; mStartupCode=0; mKill.store(false);
    try { mThread=std::thread{&OrbisAudioOutBackend::mixerProc,this}; }
    catch(const std::exception &e) {
        mKill.store(true); mPort.reset();
        throw al::backend_exception{al::backend_error::DeviceError,"PS4 mixer worker creation failed: {}",e.what()};
    }
    std::unique_lock lock{mStartupMutex};
    mStartupCondition.wait(lock,[this]{return mStartupDone;});
    const int code=mStartupCode; lock.unlock();
    if(code) {
        stop();
        throw al::backend_exception{al::backend_error::DeviceError,"PS4 AudioOut open failed with code {}",code};
    }
}

void OrbisAudioOutBackend::stop()
{
    mKill.store(true,std::memory_order_release);
    if(mThread.joinable()) mThread.join();
    // mixerProc releases the native port before this pointer can be destroyed.
    mPort.reset();
}

void OrbisAudioOutBackend::mixerProc() noexcept
{
    const int code=ps4java_pcm_open(mPort.get(),255);
    { std::lock_guard lock{mStartupMutex}; mStartupCode=code; mStartupDone=true; }
    mStartupCondition.notify_one();
    if(code) return;
    struct alignas(16) Block { uint64_t before{Canary}; alignas(16) std::array<int16_t,512> pcm{}; uint64_t after{Canary}; } block;
    try {
        while(!mKill.load(std::memory_order_acquire) && mDevice->Connected.load(std::memory_order_acquire)) {
            mDevice->renderSamples(block.pcm.data(),PS4JAVA_PCM_FRAMES,PS4JAVA_PCM_CHANNELS);
            if(block.before!=Canary || block.after!=Canary) {
                mDevice->handleDisconnect("PS4 mixer output guard failed"); break;
            }
            const int result=ps4java_pcm_write(mPort.get(),block.pcm.data(),PS4JAVA_PCM_FRAMES);
            if(result) { mDevice->handleDisconnect("PS4 AudioOut submit/wait failed: {}",result); break; }
        }
    } catch(...) { mDevice->handleDisconnect("PS4 audio mixer worker failed"); }
    // The immutable adapter waits for submitted memory before copying the next
    // block and drains/silences on close. Retry Close once, on this same owner.
    int closeCode=ps4java_pcm_close(mPort.get());
    if(mPort->handle>0) closeCode=ps4java_pcm_close(mPort.get());
    if(mPort->handle>0) {
        QuarantinedPort.store(mPort.release(),std::memory_order_release);
        mDevice->handleDisconnect("PS4 AudioOut Close failed; port retained for process lifetime: {}",closeCode);
    }
}
}

bool OrbisAudioOutBackendFactory::init() { return !QuarantinedPort.load(); }
bool OrbisAudioOutBackendFactory::querySupport(BackendType type) { return type==BackendType::Playback; }
std::vector<std::string> OrbisAudioOutBackendFactory::enumerate(BackendType type)
{ return type==BackendType::Playback ? std::vector<std::string>{std::string{DeviceName}} : std::vector<std::string>{}; }
BackendPtr OrbisAudioOutBackendFactory::createBackend(DeviceBase *device,BackendType type)
{ return type==BackendType::Playback ? std::make_unique<OrbisAudioOutBackend>(device) : nullptr; }
BackendFactory &OrbisAudioOutBackendFactory::getFactory()
{ static OrbisAudioOutBackendFactory factory; return factory; }
