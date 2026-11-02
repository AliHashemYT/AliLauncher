#include "metadata_probe.h"
#include "orbis_io.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>
extern "C" int ps4jvm_metadata_probe(Ps4jvmMetadataReport* report) {
    if (!report) return EINVAL;
    *report = {};
    for (int& code : report->case_codes) code = ENOSYS;
    timespec now = {};
    if (clock_gettime(CLOCK_MONOTONIC, &now)) return errno ? errno : EIO;
    char first[192], second[192], missing[192];
    int count = snprintf(first, sizeof(first), "/data/ps4java/metadata-%d-%lld-%ld-a.tmp",
        getpid(), (long long)now.tv_sec, now.tv_nsec);
    if (count < 0 || (size_t)count >= sizeof(first)) return EINVAL;
    memcpy(second, first, count + 1); second[count - 5] = 'b';
    memcpy(missing, first, count + 1); missing[count - 5] = 'z';
    // Exclusive creation and cleanup only of files successfully created here.
    const int fd = open(first, O_CREAT | O_EXCL | O_RDWR, 0600);
    if (fd < 0) return errno ? errno : EIO;
    bool second_owned = false;
    int code = 0;
    const char payload[] = "Orbis Java file metadata probe";
    if (write(fd, payload, sizeof(payload)) != sizeof(payload)) code = errno ? errno : EIO;
    Ps4jvmIoStat path = {}, descriptor = {};
    if (!code && (ps4jvm_io_stat(first, &path) || ps4jvm_io_fstat(fd, &descriptor))) code = errno ? errno : EIO;
    if (!code && (path.st_size != sizeof(payload) || path.st_size != descriptor.st_size ||
        path.st_mode != descriptor.st_mode || (path.st_mode & 0170000) != 0100000)) code = EPROTO;
    report->case_codes[0] = code;
    if (!code) { ++report->completed_cases; report->file_mode = path.st_mode; report->length_bytes = path.st_size; }
    if (close(fd) && !code) code = errno ? errno : EIO;
    timeval stamps[2] = {{1699999990, 765432}, {1700000000, 123456}};
    if (!code && (ps4jvm_io_set_times(first, stamps[0].tv_sec, stamps[0].tv_usec,
        stamps[1].tv_sec, stamps[1].tv_usec) || ps4jvm_io_stat(first, &path))) code = errno ? errno : EIO;
    if (!code && (path.st_atim.tv_sec != 1699999990 || path.st_atim.tv_nsec != 765432000 ||
        path.st_mtim.tv_sec != 1700000000 || path.st_mtim.tv_nsec != 123456000)) code = EPROTO;
    if (!code) {
        ++report->completed_cases; report->case_codes[1] = 0;
        report->access_seconds = path.st_atim.tv_sec; report->access_nanos = path.st_atim.tv_nsec;
        report->modified_seconds = path.st_mtim.tv_sec; report->modified_nanos = path.st_mtim.tv_nsec;
    } else if (report->completed_cases == 1) report->case_codes[1] = code;
    if (!code) {
        const int other = open(second, O_CREAT | O_EXCL | O_RDWR, 0600);
        if (other < 0) code = errno ? errno : EIO;
        else { second_owned = true; if (close(other)) code = errno ? errno : EIO; }
        stamps[1].tv_sec++;
        if (!code && ps4jvm_io_set_times(second, stamps[0].tv_sec, stamps[0].tv_usec,
            stamps[1].tv_sec, stamps[1].tv_usec)) code = errno ? errno : EIO;
        if (!code) {
            report->forward = ps4jvm_io_compare_modified(first, second);
            report->reverse = ps4jvm_io_compare_modified(second, first);
            if (report->forward != -1 || report->reverse != 1) code = EPROTO;
        }
        report->case_codes[2] = code;
        if (!code) ++report->completed_cases;
    }
    if (!code) {
        if (ps4jvm_io_stat("/data/ps4java", &path)) code = errno ? errno : EIO;
        else if ((path.st_mode & 0170000) != 0040000) code = EPROTO;
        report->case_codes[3] = code;
        if (!code) { ++report->completed_cases; report->directory_mode = path.st_mode; }
    }
    if (!code) {
        memset(&path, 0xa5, sizeof(path)); errno = 0;
        const int result = ps4jvm_io_stat(missing, &path);
        report->missing_errno = errno;
        Ps4jvmIoStat empty = {};
        if (result != -1 || errno != ENOENT || memcmp(&path, &empty, sizeof(path))) code = EPROTO;
        report->case_codes[4] = code;
        if (!code) ++report->completed_cases;
    }
    if (!code) {
        if (ps4jvm_io_compare_modified(first, first) != 0 || ps4jvm_io_compare_modified(missing, second) != 0) code = EPROTO;
        report->case_codes[5] = code;
        if (!code) ++report->completed_cases;
    }
    if (unlink(first)) report->cleanup_code = errno ? errno : EIO;
    if (second_owned && unlink(second) && !report->cleanup_code) report->cleanup_code = errno ? errno : EIO;
    return code ? code : report->cleanup_code;
}
