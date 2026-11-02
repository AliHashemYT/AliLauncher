#include "orbis_modules.h"
#include <orbis/libkernel.h>
#include <stdatomic.h>
#include <stdint.h>
#include <string.h>

/* No SDK pthread_mutexattr_t is used: OpenOrbis 0.5.4 defines it as four bytes,
 * while native Orbis stores an eight-byte handle. Operations are short and
 * module initialization can invoke other code, so reserve slots under this
 * spin lock and release it before the native load/start and stop/unload calls. */
#define SLOT_COUNT 32
#define PATH_CAPACITY 1024
enum { EMPTY, RESERVED, READY, CLOSING };
typedef struct { int state; int32_t module; unsigned readers; char path[PATH_CAPACITY]; } Slot;
static Slot slots[SLOT_COUNT];
static atomic_flag registry_lock = ATOMIC_FLAG_INIT;
static void lock(void) {
    while (atomic_flag_test_and_set_explicit(&registry_lock, memory_order_acquire)) {
        __asm__ volatile("pause");
    }
}
static void unlock(void) { atomic_flag_clear_explicit(&registry_lock, memory_order_release); }
static int path_valid(const char *path) {
    size_t n;
    if (!path || path[0] != '/') return 0;
    n = strnlen(path, PATH_CAPACITY);
    if (n >= PATH_CAPACITY || n < 5 || strstr(path, "//") || strchr(path, '\\')) return 0;
    if (strcmp(path + n - 4, ".prx") && (n < 6 || strcmp(path + n - 5, ".sprx"))) return 0;
    return !strstr(path, "/../") && !strstr(path, "/./");
}
int32_t ps4j_lwjgl_module_open(const char *path, int32_t *module_result) {
    int index = -1, start_result = 0;
    int32_t module;
    if (module_result) *module_result = 0;
    if (!path_valid(path)) return PS4J_LWJGL_INVALID_PATH;
    lock();
    for (int i = 0; i < SLOT_COUNT; ++i) if (slots[i].state == EMPTY) {
        index = i; slots[i].state = RESERVED; strcpy(slots[i].path, path); break;
    }
    unlock();
    if (index < 0) return PS4J_LWJGL_REGISTRY_FULL;
    module = (int32_t)sceKernelLoadStartModule(path, 0, NULL, 0, NULL, &start_result);
    if (module_result) *module_result = start_result;
    lock();
    if (module < 0) memset(&slots[index], 0, sizeof(Slot));
    else { slots[index].module = module; slots[index].state = READY; }
    unlock();
    return module;
}
int ps4j_lwjgl_module_symbol(int32_t module, const char *symbol, void **address) {
    int index = -1, result;
    if (!address) return PS4J_LWJGL_INVALID_SYMBOL;
    *address = NULL;
    if (!symbol || !symbol[0] || strnlen(symbol, 256) >= 256) return PS4J_LWJGL_INVALID_SYMBOL;
    lock();
    for (int i = 0; i < SLOT_COUNT; ++i) if (slots[i].state == READY && slots[i].module == module) {
        index = i; ++slots[i].readers; break;
    }
    unlock();
    if (index < 0) return PS4J_LWJGL_INVALID_HANDLE;
    result = sceKernelDlsym(module, symbol, address);
    lock(); --slots[index].readers; unlock();
    return result;
}
int ps4j_lwjgl_module_close(int32_t module) {
    int index = -1, result, stop_result = 0;
    lock();
    for (int i = 0; i < SLOT_COUNT; ++i) if (slots[i].state == READY && slots[i].module == module) {
        if (slots[i].readers) { unlock(); return PS4J_LWJGL_INVALID_HANDLE; }
        index = i; slots[i].state = CLOSING; break;
    }
    unlock();
    if (index < 0) return PS4J_LWJGL_INVALID_HANDLE;
    result = sceKernelStopUnloadModule((OrbisKernelModule)module, 0, NULL, 0, NULL, &stop_result);
    lock();
    if (result == 0) memset(&slots[index], 0, sizeof(Slot));
    else slots[index].state = READY;
    unlock();
    return result;
}
size_t ps4j_lwjgl_module_path(int32_t module, char *buffer, size_t capacity) {
    size_t required = 0;
    lock();
    for (int i = 0; i < SLOT_COUNT; ++i) if (slots[i].state == READY && slots[i].module == module) {
        required = strlen(slots[i].path) + 1;
        if (buffer && capacity >= required) memcpy(buffer, slots[i].path, required);
        break;
    }
    unlock();
    return required;
}
