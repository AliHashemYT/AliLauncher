#include "console_probe.h"
#include "orbis_io.h"
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
extern "C" {
int handleOpen(const char*, int, int);
ssize_t handleRead(int, void*, int);
ssize_t handleWrite(int, const void*, int);
int handleAvailable(int, int64_t*);
int handleSetLength(int, int64_t);
int64_t handleGetLength(int);
}
extern "C" int ps4jvm_io_probe(Ps4jvmIoReport* report) {
    if (!report) return EINVAL;
    *report = {}; report->pending_code = ENOSYS;
    timespec stamp={};
    if (clock_gettime(CLOCK_MONOTONIC, &stamp)) return errno ? errno : EIO;
    char path[192];
    int count=snprintf(path, sizeof(path), "/data/ps4java/libjava-io-%d-%lld-%ld.tmp",
        getpid(), static_cast<long long>(stamp.tv_sec), stamp.tv_nsec);
    if (count < 0 || static_cast<size_t>(count) >= sizeof(path)) return EINVAL;
    // Create only a uniquely named, exclusively owned probe file.
    int fd=handleOpen(path, O_CREAT|O_EXCL|O_RDWR, 0600);
    if (fd < 0) return errno ? errno : EIO;
    report->completed_cases=1;
    unsigned char payload[32768], readback[4096];
    for (unsigned i=0; i<sizeof(payload); ++i) payload[i]=static_cast<unsigned char>((i*31+(i>>8)) & 255);
    int code=0; size_t done=0;
    while (done < sizeof(payload)) {
        ssize_t bytes=handleWrite(fd, payload+done, static_cast<int>(sizeof(payload)-done));
        if (bytes <= 0 || static_cast<size_t>(bytes) > sizeof(payload)-done) { code=errno ? errno : EIO; break; }
        done+=bytes;
    }
    if (!code) ++report->completed_cases;
    if (!code) {
        report->length_bytes=handleGetLength(fd);
        if (report->length_bytes != sizeof(payload) || lseek(fd, 4096, SEEK_SET) != 4096) code=errno ? errno : EPROTO;
        else ++report->completed_cases;
    }
    if (!code) {
        if (!handleAvailable(fd, &report->available_bytes) || report->available_bytes != 28672) code=errno ? errno : EPROTO;
        else ++report->completed_cases;
        int pending=-1; errno=0;
        int result=ps4jvm_io_pending(fd, &pending);
        report->pending_bytes=pending;
        report->pending_code=result ? (errno ? errno : EIO) : pending == 28672 ? 0 : EPROTO;
    }
    done=0;
    while (!code && done < sizeof(readback)) {
        ssize_t bytes=handleRead(fd, readback+done, static_cast<int>(sizeof(readback)-done));
        if (bytes <= 0 || static_cast<size_t>(bytes) > sizeof(readback)-done) { code=errno ? errno : EIO; break; }
        done+=bytes;
    }
    if (!code) {
        report->bytes_match=!memcmp(readback, payload+4096, sizeof(readback));
        if (!report->bytes_match) code=EPROTO;
        else ++report->completed_cases;
    }
    if (!code) {
        if (handleSetLength(fd, 4096) || handleGetLength(fd) != 4096) code=errno ? errno : EPROTO;
        else ++report->completed_cases;
    }
    const int closed=close(fd);
    if (!code && closed) code=errno ? errno : EIO;
    if (!code) {
        errno=0;
        if (handleGetLength(fd) != -1 || errno != EBADF) code=EPROTO;
        else ++report->completed_cases;
    }
    if (unlink(path)) report->cleanup_code=errno ? errno : EIO;
    return code ? code : report->cleanup_code;
}
