#ifndef PS4JVM_JIMAGE_CONSOLE_PROBE_H
#define PS4JVM_JIMAGE_CONSOLE_PROBE_H
#include <stdint.h>
struct Ps4jvmImageReport {
    int stat_code, image_code, missing_code;
    unsigned completed_cases;
    int64_t image_bytes, resource_bytes, read_bytes;
    unsigned bytes_match;
};
extern "C" int ps4jvm_image_probe(Ps4jvmImageReport*);
#endif
