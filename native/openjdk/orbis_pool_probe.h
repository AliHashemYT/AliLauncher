#ifndef PS4JVM_POOL_PROBE_H
#define PS4JVM_POOL_PROBE_H
#include <stdint.h>
struct Ps4jvmPoolReport {
    int direct_code, flexible_code;
    unsigned canaries_intact;
    uint64_t direct_capacity, direct_largest_bytes, direct_largest_address, flexible_available;
};
extern "C" int ps4jvm_pool_probe(Ps4jvmPoolReport*);
#endif
