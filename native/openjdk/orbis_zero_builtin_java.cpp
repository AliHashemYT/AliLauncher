/* Separate Zero bootstrap registry: actual libjava, jimage and zip JNI exports.
 * The original 216-entry Java-only registry and its receipts stay intact. */
#include "orbis_builtin_java.h"
#include "jni_util.h"
#include <atomic>
#include <errno.h>
#include <string.h>

namespace {
struct Registry { const Ps4jvmBuiltinSymbol* table; size_t count; };
Registry registry = {};
std::atomic<bool> published{false};
std::atomic_flag registering = ATOMIC_FLAG_INIT;
const unsigned char token = 0;
// These two libjava helpers are requested by pinned HotSpot javaClasses.cpp.
// Keep their real declarations and actual linked implementations; they are
// auxiliary exports, not additional Java_ entries in the immutable JNI table.
using NewPlatformString = jstring (JNICALL *)(JNIEnv*, const char*);
using GetPlatformChars = const char* (*)(JNIEnv*, jstring, jboolean*);
static_assert(__is_same(decltype(&JNU_NewStringPlatform), NewPlatformString),
              "Pinned JNU_NewStringPlatform declaration differs");
static_assert(__is_same(decltype(&GetStringPlatformChars), GetPlatformChars),
              "Pinned GetStringPlatformChars declaration differs");
const NewPlatformString new_platform_string = &JNU_NewStringPlatform;
const GetPlatformChars get_platform_chars = &GetStringPlatformChars;
}

extern "C" int ps4jvm_register_builtin_java(const Ps4jvmBuiltinSymbol* table, size_t count) {
    if (!table || !count || count > 4096) return EINVAL;
    bool java_onload = false, jimage_onload = false;
    for (size_t i = 0; i < count; ++i) {
        const char* name = table[i].name;
        if (!name || !table[i].function || strnlen(name, 512) == 512) return EINVAL;
        if (strncmp(name, "Java_", 5) && strcmp(name, "JNI_OnLoad_java") && strcmp(name, "JNI_OnLoad_jimage") && strcmp(name, "JNI_OnLoad_zip")) return EINVAL;
        if (i && strcmp(table[i - 1].name, name) >= 0) return EINVAL;
        java_onload = java_onload || !strcmp(name, "JNI_OnLoad_java");
        jimage_onload = jimage_onload || !strcmp(name, "JNI_OnLoad_jimage");
    }
    if (!java_onload || !jimage_onload) return ENOENT;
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
    if (!strcmp(name, "JNU_NewStringPlatform")) {
        *address = reinterpret_cast<void*>(new_platform_string);
        return 0;
    }
    if (!strcmp(name, "GetStringPlatformChars")) {
        *address = reinterpret_cast<void*>(get_platform_chars);
        return 0;
    }
    size_t first = 0, last = registry.count;
    while (first < last) {
        const size_t middle = first + (last - first) / 2;
        const int order = strcmp(name, registry.table[middle].name);
        if (order < 0) last = middle;
        else if (order > 0) first = middle + 1;
        else {
            *address = reinterpret_cast<void*>(registry.table[middle].function);
            return 0;
        }
    }
    return ENOENT;
}
