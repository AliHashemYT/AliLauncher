// Executes the production resolver with injected addresses, never target JNI.
#include "orbis_builtin_java.h"
#include "jni_util.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <algorithm>
#include <fstream>
#include <string>
#include <vector>
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv*, const char*) { return nullptr; }
extern "C" const char* GetStringPlatformChars(JNIEnv*, jstring, jboolean*) { return nullptr; }
static void fixture_function() {}
#define CHECK(value) do { if (!(value)) { fprintf(stderr, "registry assertion %d\n", __LINE__); return 1; } ++checks; } while (0)
int main(int argc, char** argv) {
    if (argc != 3) return 2;
    std::vector<std::string> names;
    if (!strcmp(argv[1], "actual")) {
        std::ifstream input(argv[2]); std::string line;
        while (std::getline(input, line)) names.push_back(line);
    } else if (!strcmp(argv[1], "capacity")) {
        size_t count = (size_t)strtoul(argv[2], nullptr, 10);
        if (count < 5 || count > 8192) return 2;
        names = {"JNI_OnLoad_java", "JNI_OnLoad_jimage", "JNI_OnLoad_lwjgl_glfw", "JNI_OnLoad_lwjgl_openal", "JNI_OnLoad_lwjgl_stb"};
        for (size_t i = 5; i < count; ++i) {
            char name[64]; snprintf(name, sizeof(name), "Java_gpu_stb_reference_%05zu", i); names.push_back(name);
        }
    } else return 2;
    if (names.size() < 5 || names.size() > 8192) return 2;
    int checks = 0;
    CHECK(std::is_sorted(names.begin(), names.end()));
    CHECK(std::adjacent_find(names.begin(), names.end()) == names.end());
    std::vector<Ps4jvmBuiltinSymbol> table(names.size());
    for (size_t i = 0; i < names.size(); ++i) table[i] = {names[i].c_str(), &fixture_function};
    void* address = (void*)1;
    CHECK(ps4jvm_builtin_java_handle() == nullptr);
    CHECK(ps4jvm_builtin_java_lookup(nullptr, "JNI_OnLoad_lwjgl_stb", &address) == EINVAL && !address);
    CHECK(ps4jvm_register_builtin_java(nullptr, names.size()) == EINVAL);
    CHECK(ps4jvm_register_builtin_java(table.data(), 0) == EINVAL);
    Ps4jvmBuiltinSymbol single = {"JNI_OnLoad_java", &fixture_function};
    CHECK(ps4jvm_register_builtin_java(&single, 8193) == EINVAL);
    Ps4jvmBuiltinSymbol missing[] = {{"JNI_OnLoad_jimage", &fixture_function}, {"JNI_OnLoad_lwjgl_stb", &fixture_function}};
    CHECK(ps4jvm_register_builtin_java(missing, 2) == ENOENT);
    auto saved = table[1];
    table[1].name = "JNI_OnLoad_fake";
    CHECK(ps4jvm_register_builtin_java(table.data(), table.size()) == EINVAL);
    table[1] = saved; table[1].name = table[0].name;
    CHECK(ps4jvm_register_builtin_java(table.data(), table.size()) == EINVAL);
    table[1] = saved; table[1].function = nullptr;
    CHECK(ps4jvm_register_builtin_java(table.data(), table.size()) == EINVAL);
    table[1] = saved; table[1].name = nullptr;
    CHECK(ps4jvm_register_builtin_java(table.data(), table.size()) == EINVAL);
    std::string oversized = "Java_" + std::string(507, 'a');
    table[1] = saved; table[1].name = oversized.c_str();
    CHECK(ps4jvm_register_builtin_java(table.data(), table.size()) == EINVAL);
    table[1] = saved;
    CHECK(ps4jvm_register_builtin_java(table.data(), table.size()) == 0);
    void* handle = ps4jvm_builtin_java_handle();
    CHECK(handle != nullptr);
    for (const auto& entry : table)
        CHECK(ps4jvm_builtin_java_lookup(handle, entry.name, &address) == 0 && address == (void*)&fixture_function);
    for (const char* name : {"JNI_OnLoad_lwjgl_glfw", "JNI_OnLoad_lwjgl_openal", "JNI_OnLoad_lwjgl_stb"})
        CHECK(ps4jvm_builtin_java_lookup(handle, name, &address) == 0 && address == (void*)&fixture_function);
    CHECK(ps4jvm_register_builtin_java(table.data(), table.size()) == 0);
    auto replacement = table;
    CHECK(ps4jvm_register_builtin_java(replacement.data(), replacement.size()) == EBUSY);
    CHECK(ps4jvm_register_builtin_java(table.data(), table.size() - 1) == EBUSY);
    CHECK(ps4jvm_builtin_java_lookup((void*)1, "JNI_OnLoad_lwjgl_stb", &address) == EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_fake", &address) == ENOENT && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, nullptr, &address) == EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, "", &address) == EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, oversized.c_str(), &address) == EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_java", nullptr) == EINVAL);
    CHECK(ps4jvm_builtin_java_lookup(handle, "JNU_NewStringPlatform", &address) == 0 && address == (void*)&JNU_NewStringPlatform);
    CHECK(ps4jvm_builtin_java_lookup(handle, "GetStringPlatformChars", &address) == 0 && address == (void*)&GetStringPlatformChars);
    printf("GPU_STB_REGISTRY_PASS %zu %d\n", table.size(), checks);
    return 0;
}
