#include "orbis_builtin_java.h"
#include <atomic>
#include <errno.h>
#include <string.h>

namespace {
struct Registry { const Ps4jvmBuiltinSymbol* table; size_t count; };
Registry registry = {};
std::atomic<bool> published{false};
std::atomic_flag registering = ATOMIC_FLAG_INIT;
const unsigned char token = 0;
}

extern "C" int ps4jvm_register_builtin_java(const Ps4jvmBuiltinSymbol* table, size_t count) {
    if (!table || !count || count > 4096) return EINVAL;
    bool onload = false;
    for (size_t i=0; i<count; ++i) {
        const char* name = table[i].name;
        if (!name || !table[i].function || strnlen(name, 512) == 512) return EINVAL;
        if (strncmp(name, "Java_", 5) && strcmp(name, "JNI_OnLoad_java")) return EINVAL;
        if (i && strcmp(table[i-1].name, name) >= 0) return EINVAL;
        onload = onload || !strcmp(name, "JNI_OnLoad_java");
    }
    if (!onload) return ENOENT;
    // Registration is an embedding operation, never a signal-handler operation.
    if (registering.test_and_set(std::memory_order_acquire)) return EBUSY;
    int code = 0;
    if (published.load(std::memory_order_acquire)) {
        if (registry.table != table || registry.count != count) code = EBUSY;
    } else {
        registry = {table, count};
        published.store(true, std::memory_order_release);
    }
    registering.clear(std::memory_order_release);
    return code;
}

extern "C" void* ps4jvm_builtin_java_handle() {
    return published.load(std::memory_order_acquire) ? const_cast<unsigned char*>(&token) : nullptr;
}

extern "C" int ps4jvm_builtin_java_lookup(void* handle, const char* name, void** address) {
    if (!address) return EINVAL;
    *address = nullptr;
    if (!name || !name[0] || strnlen(name, 512) == 512) return EINVAL;
    if (!published.load(std::memory_order_acquire) || handle != &token) return EINVAL;
    size_t first=0, last=registry.count;
    while (first < last) {
        const size_t middle=first+(last-first)/2;
        const int order=strcmp(name, registry.table[middle].name);
        if (order < 0) last=middle;
        else if (order > 0) first=middle+1;
        else {
            *address = reinterpret_cast<void*>(registry.table[middle].function);
            return 0;
        }
    }
    return ENOENT;
}
