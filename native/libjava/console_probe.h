#ifndef PS4JVM_LIBJAVA_CONSOLE_PROBE_H
#define PS4JVM_LIBJAVA_CONSOLE_PROBE_H
#include <stdint.h>
struct Ps4jvmIoReport {
    unsigned completed_cases, bytes_match;
    int pending_code, pending_bytes, cleanup_code;
    int64_t length_bytes, available_bytes;
};
extern "C" int ps4jvm_io_probe(Ps4jvmIoReport*);
#endif
