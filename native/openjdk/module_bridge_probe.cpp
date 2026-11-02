#include "module_bridge_probe.h"
#include "orbis_module_bridge.h"
#include <errno.h>
extern "C" int ps4jvm_module_bridge_probe(const void* data, uint64_t saved_pc,
                                        Ps4jvmModuleBridgeReport* report) {
    if (!data || !report) return EINVAL;
    *report = {};
    const void* addresses[] = {reinterpret_cast<const void*>(&ps4jvm_module_bridge_probe),
                               data, reinterpret_cast<const void*>(static_cast<uintptr_t>(saved_pc))};
    int answer = 0;
    for (unsigned i = 0; i < 3; ++i) {
        auto& result = report->cases[i];
        result.module = -1; result.code = ENOSYS;
        if (!addresses[i]) continue; // No delivered signal means no saved PC.
        ++report->requested;
        char name[256] = {};
        uintptr_t base = 0;
        result.address = reinterpret_cast<uintptr_t>(addresses[i]);
        result.code = ps4jvm_address_module(addresses[i], name, sizeof(name), &result.module, &base);
        result.base = base;
        if (!result.code) ++report->completed;
        else if (!answer) answer = result.code;
    }
    return answer;
}
