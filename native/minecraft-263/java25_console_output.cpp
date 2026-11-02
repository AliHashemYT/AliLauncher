// AliLauncher by AliHashemYT. Bounded Java PrintStream capture for this probe.
// Interpose the genuine libjava IO helper, preserving its operation/result.
#include <sys/types.h>
#include "jni.h"
extern "C" {
// The upstream C header uses "this" as a parameter name.
#define this ali25_stream_object
#include "io_util_md.h"
#undef this
}
#include <pthread.h>
#include <errno.h>
#include <unistd.h>
#include <stdint.h>
namespace {
int destination=-1;size_t bytes=0;pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
constexpr size_t limit=1024*1024;
void capture(int source,const void* data,jint count){
    const int saved=errno;
    if((source==1||source==2)&&data&&count>0){
        pthread_mutex_lock(&lock);
        size_t remaining=bytes<limit?limit-bytes:0,n=static_cast<size_t>(count);
        if(n>remaining)n=remaining;
        if(destination>2&&n){
            size_t done=0;
            while(done<n){ssize_t written=write(destination,static_cast<const char*>(data)+done,n-done);
                if(written<=0)break;done+=static_cast<size_t>(written);}
            bytes+=done;
        }
        pthread_mutex_unlock(&lock);
    }
    errno=saved;
}
}
extern "C" void ali25_console_configure(int fd){destination=fd;}
extern "C" ssize_t __real_handleWrite(jint,const void*,jint);
static_assert(__is_same(decltype(&handleWrite),decltype(&__real_handleWrite)),"Actual Java25 IO helper signature");
extern "C" ssize_t __wrap_handleWrite(jint fd,const void* data,jint count){
    capture(fd,data,count);
    return __real_handleWrite(fd,data,count);
}
