/* Isolated, unattended target probe; this file is not a console launcher. */
#include "core_probe.h"
#include <orbis/libkernel.h>
#include <orbis/Sysmodule.h>
#include <orbis/SystemService.h>
#include <sys/stat.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
static void record(const char *stage, void *) {
    int fd = open("/data/ps4java-lwjgl/core.log", O_WRONLY | O_CREAT | O_APPEND, 0666);
    if (fd >= 0) { write(fd, stage, strlen(stage)); write(fd, "\n", 1); close(fd); }
}
int main() {
    mkdir("/data/ps4java-lwjgl", 0777);
    record("emulator-only lwjgl 3.3.1 core probe", nullptr);
    const int module = (int)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE);
    Ps4jLwjglReport result{};
    int code = ps4j_lwjgl_core_probe(&result, record, nullptr);
    char text[512];
    snprintf(text, sizeof(text), "{\"schema\":1,\"evidence\":\"emulator-only\",\"sourceVersion\":\"3.3.1\","
        "\"code\":%d,\"completedCases\":%d,\"pointerBytes\":%d,\"jniVmTested\":false,"
        "\"callbacksTested\":false,\"consoleTested\":false,\"nativePlay\":false,\"detail\":\"%s\"}\n",
        code, result.completed_cases, result.pointer_bytes, result.detail ? result.detail : "no-detail");
    const int fd = open("/data/ps4java-lwjgl/core-result.json", O_CREAT | O_TRUNC | O_WRONLY, 0666);
    if (fd >= 0) { write(fd, text, strlen(text)); fsync(fd); close(fd); }
    record("shell-exit-request", nullptr);
    if (module == 0) sceSystemServiceLoadExec("exit", nullptr);
    record("shell-exit-returned", nullptr);
    for (;;) sceKernelUsleep(100000);
}
