// Resolver tests inject addresses; they do not execute Java or native bindings.
#include "orbis_builtin_java.h"
#include "jni_util.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <vector>
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv*, const char*) { return nullptr; }
extern "C" const char* GetStringPlatformChars(JNIEnv*, jstring, jboolean*) { return nullptr; }
static void fixture_function() {}
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "registry assertion %d\n", __LINE__); return 1; } ++checks; } while (0)
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    size_t count = (size_t)strtoul(argv[1], nullptr, 10);
    if (count < 3 || count > 8192) return 2;
    int checks = 0;
    std::vector<std::string> names(count);
    std::vector<Ps4jvmBuiltinSymbol> table(count), replacement(count);
    names[0] = "JNI_OnLoad_java";
    names[1] = "JNI_OnLoad_jimage";
    names[2] = "JNI_OnLoad_lwjgl_stb";
    for (size_t i = 3; i < count; ++i) {
        char name[64]; snprintf(name, sizeof(name), "Java_registry_reference_%05zu", i);
        names[i] = name;
    }
    for (size_t i = 0; i < count; ++i) table[i] = {names[i].c_str(), &fixture_function};
    void* address = (void*)1;
    CHECK(ps4jvm_builtin_java_handle() == nullptr);
    CHECK(ps4jvm_builtin_java_lookup(nullptr, "JNI_OnLoad_lwjgl_stb", &address) == EINVAL && !address);
    CHECK(ps4jvm_register_builtin_java(nullptr, count) == EINVAL);
    CHECK(ps4jvm_register_builtin_java(table.data(), 0) == EINVAL);
    // The size rejection must precede all table reads: only one entry is supplied.
    Ps4jvmBuiltinSymbol single = {"JNI_OnLoad_java", &fixture_function};
    CHECK(ps4jvm_register_builtin_java(&single, 8193) == EINVAL);
    auto saved = table[2];
    table[2].name = "JNI_OnLoad_fake";
    CHECK(ps4jvm_register_builtin_java(table.data(), count) == EINVAL);
    table[2] = saved; table[2].name = nullptr;
    CHECK(ps4jvm_register_builtin_java(table.data(), count) == EINVAL);
    table[2] = saved; table[2].function = nullptr;
    CHECK(ps4jvm_register_builtin_java(table.data(), count) == EINVAL);
    table[2] = saved; table[2].name = table[1].name;
    CHECK(ps4jvm_register_builtin_java(table.data(), count) == EINVAL);
    table[2] = saved;
    std::string too_long = "Java_" + std::string(507, 'a');
    table[2].name = too_long.c_str();
    CHECK(ps4jvm_register_builtin_java(table.data(), count) == EINVAL);
    table[2] = saved;
    auto first = table[0]; table[0].name = "JNI_OnLoad_jimage";
    // Sorted, unique valid prefixes without mandatory java OnLoad.
    table[1].name = "JNI_OnLoad_lwjgl";
    CHECK(ps4jvm_register_builtin_java(table.data(), count) == ENOENT);
    table[0] = first; table[1].name = names[1].c_str();
    CHECK(ps4jvm_register_builtin_java(table.data(), count) == 0);
    void* handle = ps4jvm_builtin_java_handle();
    CHECK(handle != nullptr);
    for (const auto& entry : table) {
        CHECK(ps4jvm_builtin_java_lookup(handle, entry.name, &address) == 0 && address == (void*)&fixture_function);
    }
    CHECK(ps4jvm_register_builtin_java(table.data(), count) == 0);
    replacement = table;
    CHECK(ps4jvm_register_builtin_java(replacement.data(), count) == EBUSY);
    if (count > 3) CHECK(ps4jvm_register_builtin_java(table.data(), count - 1) == EBUSY);
    CHECK(ps4jvm_builtin_java_lookup((void*)1, "JNI_OnLoad_lwjgl_stb", &address) == EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_fake", &address) == ENOENT && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, nullptr, &address) == EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, "", &address) == EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, too_long.c_str(), &address) == EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_java", nullptr) == EINVAL);
    CHECK(ps4jvm_builtin_java_lookup(handle, "JNU_NewStringPlatform", &address) == 0 && address == (void*)&JNU_NewStringPlatform);
    CHECK(ps4jvm_builtin_java_lookup(handle, "GetStringPlatformChars", &address) == 0 && address == (void*)&GetStringPlatformChars);
    printf("STB_REGISTRY_PASS %zu %d\n", count, checks);
    return 0;
}
