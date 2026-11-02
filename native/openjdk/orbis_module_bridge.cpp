#ifndef _GNU_SOURCE
#define _GNU_SOURCE 1
#endif
#include "orbis_module_bridge.h"
#include "../ps4/runtime_host.h"
#include <orbis/libkernel.h>
#include <pthread.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>

namespace {
static_assert(sizeof(OrbisKernelModuleInfo) == 0x160, "Pinned native module-info declaration changed");
static_assert(offsetof(OrbisKernelModuleInfo, segmentInfo) == 264 &&
              offsetof(OrbisKernelModuleInfo, segmentCount) == 328,
              "Pinned native module-info offsets changed");
constexpr uint64_t guard = UINT64_C(0x9512ca37bd4608ef);
// The SDK declaration is incomplete. These four outputs were independently
// observed with intact canaries in console Diagnostics 1.15.
extern "C" int query_protection(void*, void**, void**, int32_t*)
    __asm__("sceKernelQueryMemoryProtection");
struct ModuleToken {
  int32_t id;
  bool borrowed;
  bool closing;
  ModuleToken* next;
};
pthread_mutex_t registry_lock = PTHREAD_MUTEX_INITIALIZER;
ModuleToken* registry = nullptr;
ModuleToken* bootstrap = nullptr;

ModuleToken* find_token(void* pointer) {
  for (ModuleToken* token = registry; token; token = token->next)
    if (token == pointer) return token;
  return nullptr;
}
int module_info(OrbisKernelModule id, OrbisKernelModuleInfo* output) {
  struct { uint64_t before; OrbisKernelModuleInfo value; uint64_t after; }
    raw = {guard, {}, guard};
  raw.value.size = sizeof(raw.value);
  const int code = sceKernelGetModuleInfo(id, &raw.value);
  if (raw.before != guard || raw.after != guard) return EFAULT;
  if (code) return code;
  const auto& info = raw.value;
  // size is supplied by the caller. Hardware returns zero; emulator returns
  // 352. Neither value establishes identity without the mapping check below.
  if ((info.size != 0 && info.size != sizeof(info)) ||
      !info.segmentCount || info.segmentCount > 4 ||
      strnlen(info.name, sizeof(info.name)) == sizeof(info.name)) return EPROTO;
  for (uint32_t i = 0; i < info.segmentCount; ++i) {
    const auto& segment = info.segmentInfo[i];
    const uintptr_t start = reinterpret_cast<uintptr_t>(segment.address);
    if (start < 16384 || !segment.size || start > UINTPTR_MAX - segment.size ||
        (static_cast<uint32_t>(segment.prot) & ~7U)) return EPROTO;
    for (uint32_t j = 0; j < i; ++j) {
      const auto& previous = info.segmentInfo[j];
      const uintptr_t prior = reinterpret_cast<uintptr_t>(previous.address);
      if (start < prior + previous.size && prior < start + segment.size) return EPROTO;
    }
  }
  *output = info;
  return 0;
}

int contains(const OrbisKernelModuleInfo& info, uintptr_t address, uintptr_t* base) {
  uintptr_t lowest = UINTPTR_MAX;
  const OrbisKernelModuleSegmentInfo* match = nullptr;
  for (uint32_t i = 0; i < info.segmentCount; ++i) {
    const uintptr_t start = reinterpret_cast<uintptr_t>(info.segmentInfo[i].address);
    const size_t bytes = info.segmentInfo[i].size;
    if (start < lowest) lowest = start;
    if (address >= start && address < start + bytes) match = &info.segmentInfo[i];
  }
  if (!match) return ENOENT;
  struct { uint64_t before; void* start; void* end; int32_t protection;
           uint32_t padding; uint64_t after; }
    raw = {guard, nullptr, nullptr, 0, 0x496fa231U, guard};
  const int code = query_protection(reinterpret_cast<void*>(address),
                                   &raw.start, &raw.end, &raw.protection);
  if (raw.before != guard || raw.after != guard || raw.padding != 0x496fa231U) return EFAULT;
  if (code) return code;
  const uintptr_t start = reinterpret_cast<uintptr_t>(raw.start);
  const uintptr_t end = reinterpret_cast<uintptr_t>(raw.end);
  const uintptr_t segment = reinterpret_cast<uintptr_t>(match->address);
  if (start < segment || end > segment + match->size ||
      start > address || address >= end || !(raw.protection & 1) ||
      raw.protection != match->prot) return EPROTO;
  if (base) *base = lowest;
  return 0;
}
}

void* ps4jvm_module_open(const char* path) {
  if (!path || path[0] != '/') { errno = EINVAL; return nullptr; }
  const int32_t id = ps4j_load_module(path);
  if (id < 0) { errno = EIO; return nullptr; }
  ModuleToken* token = static_cast<ModuleToken*>(malloc(sizeof(ModuleToken)));
  if (!token) { ps4j_unload_module(id); errno = ENOMEM; return nullptr; }
  *token = {id, false, false, nullptr};
  pthread_mutex_lock(&registry_lock);
  token->next = registry;
  registry = token;
  pthread_mutex_unlock(&registry_lock);
  return token;
}

int ps4jvm_module_lookup(void* pointer, const char* symbol, void** address) {
  if (!symbol || !address) return EINVAL;
  *address = nullptr;
  pthread_mutex_lock(&registry_lock);
  ModuleToken* token = find_token(pointer);
  const int code = token && !token->closing
    ? ps4j_module_symbol(token->id, symbol, address) : EINVAL;
  pthread_mutex_unlock(&registry_lock);
  return code;
}

int ps4jvm_module_close(void* pointer) {
  pthread_mutex_lock(&registry_lock);
  ModuleToken* token = find_token(pointer);
  if (!token || token->closing || token->borrowed) {
    const int code = token && token->borrowed ? EPERM : EINVAL;
    pthread_mutex_unlock(&registry_lock);
    return code;
  }
  token->closing = true;
  const int32_t id = token->id;
  pthread_mutex_unlock(&registry_lock);
  // Native stop callbacks may themselves request symbols. Do not hold our lock.
  const int code = ps4j_unload_module(id);
  pthread_mutex_lock(&registry_lock);
  if (!code) {
    ModuleToken** link = &registry;
    while (*link && *link != token) link = &(*link)->next;
    if (*link) *link = token->next;
  } else {
    token->closing = false;
  }
  pthread_mutex_unlock(&registry_lock);
  if (!code) free(token);
  return code;
}

int ps4jvm_set_bootstrap_module(int32_t id) {
  if (id < 0) return EINVAL;
  OrbisKernelModuleInfo info = {};
  int code = module_info(static_cast<OrbisKernelModule>(id), &info);
  if (code) return code;
  bool executable = false;
  for (uint32_t i = 0; i < info.segmentCount; ++i) {
    if ((info.segmentInfo[i].prot & 5) != 5) continue;
    code = contains(info, reinterpret_cast<uintptr_t>(info.segmentInfo[i].address), nullptr);
    if (code) return code;
    executable = true;
  }
  if (!executable) return ENOEXEC;
  ModuleToken* token = static_cast<ModuleToken*>(malloc(sizeof(ModuleToken)));
  if (!token) return ENOMEM;
  *token = {id, true, false, nullptr};
  pthread_mutex_lock(&registry_lock);
  if (bootstrap) {
    const int answer = bootstrap->id == id ? 0 : EBUSY;
    pthread_mutex_unlock(&registry_lock);
    free(token);
    return answer;
  }
  token->next = registry;
  registry = token;
  bootstrap = token;
  pthread_mutex_unlock(&registry_lock);
  return 0;
}

void* ps4jvm_bootstrap_module() {
  pthread_mutex_lock(&registry_lock);
  ModuleToken* token = bootstrap;
  pthread_mutex_unlock(&registry_lock);
  return token;
}

int ps4jvm_address_module(const void* address, char* name, size_t capacity,
                         int32_t* module, uintptr_t* base) {
  if (!address || !name || !capacity || !module || !base) return EINVAL;
  name[0] = '\0'; *module = -1; *base = 0;
  struct { uint64_t before; OrbisKernelModule value[256]; uint64_t after; }
    modules = {guard, {}, guard};
  struct { uint64_t before; size_t value; uint64_t after; }
    count = {guard, SIZE_MAX, guard};
  // Capacity is an element count, as in flatz/ps4_remote_pkg_installer/module.c.
  const int code = sceKernelGetModuleList(modules.value, 256, &count.value);
  if (modules.before != guard || modules.after != guard ||
      count.before != guard || count.after != guard) return EFAULT;
  if (code) return code;
  if (count.value > 256) return EOVERFLOW;
  for (size_t i = 0; i < count.value; ++i) {
    if (modules.value[i] > INT32_MAX) return EPROTO;
    for (size_t j = 0; j < i; ++j)
      if (modules.value[i] == modules.value[j]) return EPROTO;
  }
  for (size_t i = 0; i < count.value; ++i) {
    OrbisKernelModuleInfo info = {};
    int result = module_info(modules.value[i], &info);
    if (result) return result;
    uintptr_t candidate_base = 0;
    result = contains(info, reinterpret_cast<uintptr_t>(address), &candidate_base);
    if (result == ENOENT) continue;
    if (result) return result;
    const size_t length = strnlen(info.name, sizeof(info.name));
    if (length == sizeof(info.name)) return EIO;
    if (length >= capacity) return ENAMETOOLONG;
    memcpy(name, info.name, length + 1);
    *module = static_cast<int32_t>(modules.value[i]);
    *base = candidate_base;
    return 0;
  }
  return ENOENT;
}

int ps4jvm_address_is_bootstrap(const void* address) {
  if (!address) return 0;
  pthread_mutex_lock(&registry_lock);
  const int32_t id = bootstrap ? bootstrap->id : -1;
  pthread_mutex_unlock(&registry_lock);
  if (id < 0) return 0;
  OrbisKernelModuleInfo info = {};
  if (module_info(static_cast<OrbisKernelModule>(id), &info)) return 0;
  return contains(info, reinterpret_cast<uintptr_t>(address), nullptr) == 0 ? 1 : 0;
}
