#ifndef _GNU_SOURCE
#define _GNU_SOURCE 1
#endif
#include "orbis_os_bridge.h"
#include "../ps4/runtime_host.h"
#include <errno.h>
#include <pthread.h>
#include <string.h>

int ps4jvm_current_stack_bounds(Ps4jvmStackBounds *result) {
    if (!result) return EINVAL;
    memset(result, 0, sizeof(*result));
    pthread_attr_t attributes = {};
    result->attr_init_code = pthread_attr_init(&attributes);
    if (result->attr_init_code) return result->attr_init_code;
    result->attr_snapshot_code = pthread_attr_get_np(pthread_self(), &attributes);
    int code = result->attr_snapshot_code;
    if (!code) {
        result->attr_stack_code = pthread_attr_getstack(&attributes, &result->bottom, &result->bytes);
        code = result->attr_stack_code;
    }
    result->attr_destroy_code = pthread_attr_destroy(&attributes);
    if (code) return code;
    if (result->attr_destroy_code) return result->attr_destroy_code;
    result->current_address = reinterpret_cast<uintptr_t>(&attributes);
    const uintptr_t bottom = reinterpret_cast<uintptr_t>(result->bottom);
    if (!result->bytes || bottom > UINTPTR_MAX - result->bytes) return ERANGE;
    if (result->current_address < bottom || result->current_address >= bottom + result->bytes) return EFAULT;
    return 0;
}

int ps4jvm_heap_mapping_probe(size_t pages) {
    const size_t page = ps4j_page_size();
    if (!page || !pages || pages > 64 || pages > SIZE_MAX / page) return EINVAL;
    const size_t bytes = page * pages;
    unsigned char *memory = static_cast<unsigned char *>(ps4j_reserve(bytes));
    if (!memory) return errno ? errno : ENOMEM;
    int code = ps4j_protect(memory, bytes, 1, 1, 0);
    if (!code) {
        for (size_t i = 0; i < bytes; ++i) memory[i] = static_cast<unsigned char>((i * 17 + 3) & 255);
        code = ps4j_protect(memory, bytes, 0, 0, 0);
        if (!code) code = ps4j_protect(memory, bytes, 1, 1, 0);
        if (!code) {
            for (size_t i = 0; i < bytes; ++i) {
                if (memory[i] != static_cast<unsigned char>((i * 17 + 3) & 255)) { code = EIO; break; }
            }
        }
    }
    const int released = ps4j_release(memory, bytes);
    return code ? code : released;
}
