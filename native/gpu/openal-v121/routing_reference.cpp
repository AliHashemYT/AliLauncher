/* PC reference: explicit supplied native responses exercise real scoped wrappers
 * and the unchanged production adapter. This does not execute PS4 firmware. */
#include "openal_sem.h"
#include <orbis/libkernel.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>

struct Trace { const char* operation; int after, code, observed_errno; };
static std::vector<Trace> traces;
static int native_calls;
static int32_t supplied_response;
static int32_t count;
static OrbisKernelSema handle = reinterpret_cast<OrbisKernelSema>(uintptr_t(0x7531));
extern "C" void ps4java_gpu_trace(const char* operation, int after, int code)
{
    traces.push_back({operation,after,code,errno});
    errno=EDOM; // Deliberate logger side effect: wrappers must restore errno.
}
static int32_t supplied()
{
    ++native_calls;
    assert(errno==123); // Before logging must not change the real call's errno.
    return supplied_response;
}
extern "C" int32_t sceKernelCreateSema(OrbisKernelSema* out, const char* name,
    uint32_t attributes, int32_t initial, int32_t maximum, const OrbisKernelSemaOptParam* options)
{
    const int32_t code=supplied();
    assert(name && !strncmp(name,"ps4jvm-",7) && attributes==1 && maximum==INT32_MAX && !options);
    if(!code){*out=handle;count=initial;}
    return code;
}
extern "C" int32_t sceKernelDeleteSema(OrbisKernelSema sem)
{ assert(sem==handle);return supplied(); }
extern "C" int32_t sceKernelSignalSema(OrbisKernelSema sem, int amount)
{ assert(sem==handle && amount==1);const int32_t code=supplied();if(!code)++count;return code; }
extern "C" int32_t sceKernelPollSema(OrbisKernelSema sem, int amount)
{
    assert(sem==handle && amount==1);const int32_t code=supplied();
    if(code)return code;
    if(!count)return ORBIS_KERNEL_ERROR_EBUSY;
    --count;return 0;
}
extern "C" int32_t sceKernelWaitSema(OrbisKernelSema sem, int32_t amount, OrbisKernelUseconds* timeout)
{
    assert(sem==handle && amount==1 && timeout==nullptr);const int32_t code=supplied();
    if(code)return code;
    assert(count>0);--count;return 0;
}
extern "C" int32_t sceKernelGettimeofday(OrbisKernelTimeval*)
{ assert(false && "No timed wrapper requested");return ORBIS_KERNEL_ERROR_EIO; }

template<typename Callable>
static void check(const char* operation, const char* error_operation,
    int32_t response, int expected_result, int expected_errno, Callable call)
{
    supplied_response=response;traces.clear();errno=123;const int before=native_calls;
    const int result=call();
    assert(result==expected_result && errno==expected_errno && native_calls==before+1);
    assert(traces.size()==3);
    assert(!strcmp(traces[0].operation,operation) && traces[0].after==0 && traces[0].code==0 && traces[0].observed_errno==123);
    assert(!strcmp(traces[1].operation,operation) && traces[1].after==1 && traces[1].code==result && traces[1].observed_errno==expected_errno);
    assert(!strcmp(traces[2].operation,error_operation) && traces[2].after==1 && traces[2].code==expected_errno && traces[2].observed_errno==expected_errno);
}
int main()
{
    sem_t sem{};
    check("openal-sem-init","openal-sem-init-errno",ORBIS_KERNEL_ERROR_ENOSPC,-1,ENOSPC,[&]{return ps4java_openal_sem_init(&sem,0,1);});
    check("openal-sem-init","openal-sem-init-errno",0,0,123,[&]{return ps4java_openal_sem_init(&sem,0,1);});
    check("openal-sem-post","openal-sem-post-errno",ORBIS_KERNEL_ERROR_EINVAL,-1,EOVERFLOW,[&]{return ps4java_openal_sem_post(&sem);});
    check("openal-sem-post","openal-sem-post-errno",0,0,123,[&]{return ps4java_openal_sem_post(&sem);});
    check("openal-sem-wait","openal-sem-wait-errno",ORBIS_KERNEL_ERROR_EINTR,-1,EINTR,[&]{return ps4java_openal_sem_wait(&sem);});
    check("openal-sem-wait","openal-sem-wait-errno",0,0,123,[&]{return ps4java_openal_sem_wait(&sem);});
    check("openal-sem-trywait","openal-sem-trywait-errno",ORBIS_KERNEL_ERROR_EBUSY,-1,EAGAIN,[&]{return ps4java_openal_sem_trywait(&sem);});
    check("openal-sem-trywait","openal-sem-trywait-errno",0,0,123,[&]{return ps4java_openal_sem_trywait(&sem);});
    check("openal-sem-destroy","openal-sem-destroy-errno",ORBIS_KERNEL_ERROR_EIO,-1,EIO,[&]{return ps4java_openal_sem_destroy(&sem);});
    check("openal-sem-destroy","openal-sem-destroy-errno",0,0,123,[&]{return ps4java_openal_sem_destroy(&sem);});
    puts("PASS: 10 real-wrapper and production-adapter response cases; 30 callbacks; errno preserved");
}
