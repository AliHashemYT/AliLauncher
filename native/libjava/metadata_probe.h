#ifndef PS4JVM_METADATA_PROBE_H
#define PS4JVM_METADATA_PROBE_H
#include <stdint.h>
struct Ps4jvmMetadataReport {
    unsigned completed_cases;
    int case_codes[6], cleanup_code, missing_errno, forward, reverse;
    uint32_t file_mode, directory_mode;
    int64_t length_bytes, access_seconds, access_nanos, modified_seconds, modified_nanos;
};
extern "C" int ps4jvm_metadata_probe(Ps4jvmMetadataReport*);
#endif
