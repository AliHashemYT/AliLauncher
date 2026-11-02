/* Unattended execution of target imports and the real Zero bootstrap boundary.
 * The production initialization gate remains closed; this is not Java success. */
#include "orbis_memory.h"
#include "orbis_vm_config.h"
#include "orbis_module_bridge.h"
#include "orbis_file_stat.h"
#include <jni.h>
#include <orbis/libkernel.h>
#include <orbis/Sysmodule.h>
#include <orbis/SystemService.h>
#include <sys/stat.h>
#include <stdio.h>
#include <unistd.h>
#include <fcntl.h>
#include <string.h>
#ifdef PS4JVM_BOOTSTRAP_PROBE
#include <jimage.hpp>
#endif

static int system_module = -1;
static void record(const char* text) {
    const int fd = open("/data/ps4java-jvm/bootstrap.log", O_CREAT|O_APPEND|O_WRONLY, 0666);
    if (fd >= 0) { write(fd, text, strlen(text)); write(fd, "\n", 1); fsync(fd); close(fd); }
}
static void close_application(jint code) {
    char text[128]; snprintf(text, sizeof(text), "vm-exit-hook code=%d", code); record(text);
    if (system_module == 0) sceSystemServiceLoadExec("exit", NULL);
    for (;;) sceKernelUsleep(100000);
}
int main() {
    mkdir("/data/ps4java-jvm", 0777);
    record("target-bootstrap-entered; emulator-only; Java execution unverified");
    system_module = static_cast<int>(sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE));
    Ps4jvmMemoryReport memory = {};
    record("memory-query-begin");
    const int memory_code = ps4jvm_query_memory(&memory);
    char text[1024];
    snprintf(text, sizeof(text), "{\"schema\":1,\"evidence\":\"emulator-only\",\"code\":%d,"
        "\"physicalCode\":%d,\"freeCode\":%d,\"cacheCode\":%d,\"inactiveCode\":%d,"
        "\"physicalBytes\":%llu,\"availableBytes\":%llu,\"pageBytes\":%llu,"
        "\"physicalWidth\":%u,\"canariesIntact\":%s,\"javaExecuted\":false}\n",
        memory_code, memory.physical_code, memory.free_code, memory.cache_code, memory.inactive_code,
        (unsigned long long)memory.physical_bytes, (unsigned long long)memory.available_bytes,
        (unsigned long long)memory.page_bytes, memory.physical_width, memory.canaries_intact ? "true" : "false");
    int fd = open("/data/ps4java-jvm/memory-result.json", O_CREAT|O_TRUNC|O_WRONLY, 0666);
    if (fd >= 0) { write(fd, text, strlen(text)); fsync(fd); close(fd); }
    record("memory-query-returned");
#ifdef PS4JVM_BOOTSTRAP_PROBE
    record("jimage-object-read-begin");
    int64_t image_bytes = -1;
    const int stat_code = ps4jvm_regular_file_size("/data/ps4java/runtime/lib/modules", &image_bytes);
    snprintf(text, sizeof(text), "jimage-native-stat code=%d bytes=%lld", stat_code, (long long)image_bytes);
    record(text);
    jint image_code = 0;
    JImageFile* image = JIMAGE_Open("/data/ps4java/runtime/lib/modules", &image_code);
    if (image) {
        jlong size = 0;
        const jlong location = JIMAGE_FindResource(image, "java.base", "9.0", "java/lang/Object.class", &size);
        char object[65536];
        const jlong read = location && size > 0 && size <= sizeof(object) ? JIMAGE_GetResource(image, location, object, size) : -1;
        if (read == size && size > 0) {
            fd = open("/data/ps4java-jvm/Object.class", O_CREAT|O_TRUNC|O_WRONLY, 0666);
            if (fd >= 0) { write(fd, object, size); fsync(fd); close(fd); }
        }
        snprintf(text, sizeof(text), "jimage-object-read location=%lld bytes=%lld read=%lld",
                 (long long)location, (long long)size, (long long)read); record(text);
        JIMAGE_Close(image);
    } else {
        snprintf(text, sizeof(text), "jimage-open-failed code=%d", image_code); record(text);
    }
    // Supply metadata for the native embedding executable; never treat a host
    // library or a module ID as a Unix dlopen handle.
    char module_name[256]; int32_t module = -1; uintptr_t base = 0;
    const int locate = ps4jvm_address_module(reinterpret_cast<void*>(&JNI_CreateJavaVM),
                                            module_name, sizeof(module_name), &module, &base);
    const int bootstrap = locate ? locate : ps4jvm_set_bootstrap_module(module);
    const int paths = ps4jvm_set_runtime_paths("/data/ps4java/runtime", "/app0/eboot.bin", "/data/ps4java-jvm");
    snprintf(text, sizeof(text), "module-metadata locate=%d bootstrap=%d paths=%d", locate, bootstrap, paths); record(text);
    if (!bootstrap && !paths) {
        JavaVMOption options[] = {
            {const_cast<char*>("-Xms8m"), NULL}, {const_cast<char*>("-Xmx32m"), NULL},
            {const_cast<char*>("-XX:MaxRAM=128m"), NULL}, {const_cast<char*>("-XX:+UseSerialGC"), NULL},
            {const_cast<char*>("-XX:ThreadPriorityPolicy=0"), NULL},
            {const_cast<char*>("-XX:ActiveProcessorCount=1"), NULL},
            {const_cast<char*>("-XX:-UsePerfData"), NULL}, {const_cast<char*>("-Xrs"), NULL},
            {const_cast<char*>("exit"), reinterpret_cast<void*>(&close_application)}
        };
        JavaVMInitArgs args = {}; args.version = JNI_VERSION_1_8;
        args.nOptions = sizeof(options)/sizeof(options[0]); args.options = options;
        JavaVM* vm = NULL; JNIEnv* env = NULL;
        record("JNI_CreateJavaVM-begin; production initialization gate retained");
        const jint code = JNI_CreateJavaVM(&vm, reinterpret_cast<void**>(&env), &args);
        snprintf(text, sizeof(text), "JNI_CreateJavaVM-returned code=%d vm=%s env=%s", code,
                 vm ? "nonnull" : "null", env ? "nonnull" : "null"); record(text);
    }
#endif
    record("shell-exit-request");
    if (system_module == 0) sceSystemServiceLoadExec("exit", NULL);
    record("shell-exit-returned");
    for (;;) sceKernelUsleep(100000);
}
