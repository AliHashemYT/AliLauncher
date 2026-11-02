#ifndef PS4JAVA_RANDOM_DEVICE_PROBE_HPP
#define PS4JAVA_RANDOM_DEVICE_PROBE_HPP
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>

struct Ps4RandomDeviceResult {
    int code,bytes,reads,close_code,opened,closed,guards,changed;
};
inline Ps4RandomDeviceResult ps4java_random_device_probe() {
    Ps4RandomDeviceResult result={};
    struct {unsigned char before[16],data[64],after[16];} guarded;
    memset(&guarded,0xd3,sizeof(guarded));memset(guarded.data,0xa5,sizeof(guarded.data));
    errno=0;int fd=open("/dev/urandom",O_RDONLY|O_NONBLOCK);
    if(fd<0)result.code=errno>0?errno:EIO;
    else {
        result.opened=1;
        while(!result.code && result.bytes<64 && result.reads<8) {
            ++result.reads;errno=0;
            ssize_t n=read(fd,guarded.data+result.bytes,64-result.bytes);
            if(n<0 && errno==EINTR)continue;
            if(n<0){result.code=errno>0?errno:EIO;break;}
            if(n==0 || n>64-result.bytes){result.code=EIO;break;}
            result.bytes+=static_cast<int>(n);
        }
        if(!result.code && result.bytes!=64)result.code=EIO;
        errno=0;result.close_code=close(fd);result.closed=result.close_code==0;
        if(result.close_code && !result.code)result.code=errno>0?errno:EIO;
    }
    result.guards=1;
    for(unsigned i=0;i<16;++i)
        if(guarded.before[i]!=0xd3 || guarded.after[i]!=0xd3)result.guards=0;
    for(unsigned i=0;i<64;++i)if(guarded.data[i]!=0xa5)result.changed=1;
    if(!result.code && (!result.guards || !result.changed))result.code=EIO;
    // Only status/counts leave this function. Never log random bytes.
    volatile unsigned char* wipe=reinterpret_cast<volatile unsigned char*>(&guarded);
    for(unsigned i=0;i<sizeof(guarded);++i)wipe[i]=0;
    return result;
}
#endif
