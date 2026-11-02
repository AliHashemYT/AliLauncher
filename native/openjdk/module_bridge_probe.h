#ifndef PS4JAVA_MODULE_BRIDGE_PROBE_H
#define PS4JAVA_MODULE_BRIDGE_PROBE_H
#include <stdint.h>
struct Ps4jvmModuleBridgeCase {
    int code;
    int32_t module;
    uint64_t address, base;
};
struct Ps4jvmModuleBridgeReport {
    unsigned requested, completed;
    Ps4jvmModuleBridgeCase cases[3]; // application code, application data, saved PC
};
extern "C" int ps4jvm_module_bridge_probe(const void* data, uint64_t saved_pc,
                                        Ps4jvmModuleBridgeReport* report);
#endif
