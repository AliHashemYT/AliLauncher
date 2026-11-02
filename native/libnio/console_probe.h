#ifndef PS4JAVA_NIO_METADATA_CONSOLE_PROBE_H
#define PS4JAVA_NIO_METADATA_CONSOLE_PROBE_H
#include "orbis_metadata.h"
struct Ps4NioMetadataReport {
    int case_codes[4];
    unsigned completed_cases;
    Ps4jvmNioMetadata first, repeated, second;
};
extern "C" int ps4jvm_nio_metadata_probe(const char*, int64_t, const char*, int64_t, Ps4NioMetadataReport*);
extern "C" int ps4jvm_nio_metadata_format(const Ps4NioMetadataReport*, int, char*, size_t);
#endif
