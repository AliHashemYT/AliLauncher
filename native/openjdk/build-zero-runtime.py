#!/usr/bin/env python3
"""Build a separate, gated Zero integration without changing frozen inputs.

The output is a target-link candidate. A successful link never establishes
Java execution, native fault recovery, or console runtime compatibility.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
SOURCE = ROOT / '.deps/openjdk17-bsd'
DEFAULT_OUT = Path('D:/PS4-Java-Builds/zero-runtime')


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def verify(path, expected):
    if sha(path) != expected:
        raise ValueError('Evidence-bound input changed: ' + str(path))
    return {'path': str(path), 'sha256': expected}


def load_report(relative):
    path = ROOT / relative
    report = json.loads(path.read_text(encoding='utf-8'))
    if report.get('sourceCommit', PIN) != PIN:
        raise ValueError('Different pinned source: ' + relative)
    return report, {'path': str(path), 'sha256': sha(path)}


def archive_member_hashes(path):
    """Hash actual GNU/BSD ar members, including objects without old receipts."""
    result, names = {}, b''
    with Path(path).open('rb') as archive:
        if archive.read(8) != b'!<arch>\n':
            raise ValueError('Invalid baseline archive')
        while True:
            header = archive.read(60)
            if not header:
                break
            if len(header) != 60 or header[58:] != b'`\n':
                raise ValueError('Malformed ar member header')
            name = header[:16].decode('ascii').strip()
            size = int(header[48:58].decode('ascii').strip())
            data = archive.read(size)
            if len(data) != size:
                raise ValueError('Truncated ar member')
            if size & 1:
                archive.read(1)
            if name == '//':
                names = data
                continue
            if name in ('/', '/SYM64/'):
                continue
            if name.startswith('#1/'):
                count = int(name[3:])
                name = data[:count].rstrip(b'\0').decode('utf-8')
                data = data[count:]
            elif name.startswith('/') and name[1:].isdigit():
                offset = int(name[1:])
                name = names[offset:names.index(b'\n', offset)].rstrip(b'/').decode('utf-8')
            else:
                name = name.rstrip('/')
            if name in result:
                raise ValueError('Duplicate baseline archive member: ' + name)
            result[name] = hashlib.sha256(data).hexdigest()
    return result


HEADER = r'''#ifndef PS4JVM_ZERO_RUNTIME_CONFIG_H
#define PS4JVM_ZERO_RUNTIME_CONFIG_H
#include "orbis_properties.h"
#include "orbis_memory_audit.h"
#include "orbis_zero_signals.h"
#include "orbis_zero_sigjmp.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef struct Ps4jvmZeroRuntimeReport {
    unsigned schema, configured, stage;
    int configuration_code, priority_code, limits_code, properties_code;
    int mapping_code, image_code, module_code, signal_code, jump_code;
    int posix_signals_code, minimum_stack_code;
    uint64_t configured_image_bytes, observed_image_bytes;
    uint64_t max_ram_policy_bytes, max_heap_policy_bytes;
    unsigned max_ram_explicit, max_heap_explicit;
    Ps4jvmBoundedMappingAudit mapping;
    Ps4jvmZeroSignalReport signals;
    Ps4jvmZeroJumpReport jump;
    int image_map_code, image_unmap_code;
    uint64_t image_mapped_bytes;
    unsigned vm_phase;
    uint64_t vm_page_bytes, polling_allocation_bytes, polling_reserved_address;
    int polling_bad_protect_code, polling_good_protect_code;
    int canonicalizer_resolve_code, canonicalizer_native_errno, canonicalizer_module_id;
    int canonicalizer_adapter_code;
    unsigned canonicalizer_native_calls, canonicalizer_native_returned, canonicalizer_native_succeeded;
    uint64_t canonicalizer_backend_address;
} Ps4jvmZeroRuntimeReport;
/* Call before JNI_CreateJavaVM, after installing/hash-checking the pinned
 * modules image. The image byte count must match this build's pinned image.
 * The module path names the actual loaded embedding app/Orbis module.
 * Configuring a user.dir property does not perform a process-wide chdir. */
int ps4jvm_configure_zero_runtime(const Ps4jvmPropertiesConfig* properties,
                                const char* module_path, uint64_t image_bytes);
void ps4jvm_get_zero_runtime_report(Ps4jvmZeroRuntimeReport* report);
/* Optional embedding-app progress callback. Called after recording each
 * stage and before its work begins. It must not reenter the JVM. */
void ps4jvm_zero_runtime_trace(unsigned stage);
/* Actual post-gate HotSpot startup progress, separate from the gate stage. */
void ps4jvm_zero_record_vm_phase(unsigned phase);
void ps4jvm_zero_vm_trace(unsigned phase);
void ps4jvm_zero_record_polling_pages(uint64_t page_bytes, uint64_t allocation_bytes,
                                    uint64_t reserved_address, int bad_code, int good_code);
void ps4jvm_zero_record_canonicalizer(int resolve_code, int module_id, uint64_t backend_address,
                                    unsigned call_stage, int native_errno, int adapter_code);
#ifdef __cplusplus
}
/* Preserve pinned direct-return call expressions while recording completion
 * after the result is evaluated. This marker has no JVM work or allocation. */
class Ps4jvmZeroVmPhaseReturn {
  unsigned _phase;
public:
  explicit Ps4jvmZeroVmPhaseReturn(unsigned phase) : _phase(phase) {}
  ~Ps4jvmZeroVmPhaseReturn() { ps4jvm_zero_record_vm_phase(_phase); }
};
#endif
#endif
'''


GATE_HELPERS = r'''
#include "zero_runtime_config.h"
#include "signals_posix.hpp"
#include "runtime/globals_extension.hpp"
#include "runtime/flags/jvmFlag.hpp"
#include "runtime/flags/jvmFlagAccess.hpp"
// OpenOrbis's musl header uses a Linux anonymous bit. Native Orbis mmap
// forwards the flags without translation. Override only this generated unit.
#undef MAP_ANON
#define MAP_ANON 0x1000
extern "C" void ps4jvm_zero_runtime_trace(unsigned) __attribute__((weak));
extern "C" void ps4jvm_zero_vm_trace(unsigned) __attribute__((weak));
namespace {
Ps4jvmZeroRuntimeReport zero_state = {3};
const uint64_t pinned_image_bytes = @IMAGE_BYTES@ULL;
const uint64_t probe_heap_bytes = 32ULL * 1024ULL * 1024ULL;
const uint64_t max_ram_policy_bytes = 128ULL * 1024ULL * 1024ULL;
const uint64_t class_space_policy_bytes = 16ULL * 1024ULL * 1024ULL;
const uint64_t max_metaspace_policy_bytes = 64ULL * 1024ULL * 1024ULL;
int native_error(int result) { return result == 0 ? 0 : (errno > 0 ? errno : EIO); }
void enter_zero_stage(unsigned stage) {
  zero_state.stage = startup_state.phase = stage;
  if (ps4jvm_zero_runtime_trace) ps4jvm_zero_runtime_trace(stage);
}
int regular_file(const char* path, uint64_t* bytes) {
  Ps4jvmIoStat metadata = {};
  errno = 0;
  const int result = ps4jvm_io_stat(path, &metadata);
  if (result) return native_error(result);
  if ((metadata.st_mode & 0170000) != 0100000 || metadata.st_size < 0) return EINVAL;
  *bytes = static_cast<uint64_t>(metadata.st_size);
  return 0;
}
int validate_image(const char* home, uint64_t expected, uint64_t* observed) {
  zero_state.image_map_code = zero_state.image_unmap_code = 0;
  zero_state.image_mapped_bytes = 0;
  char path[4096];
  const int count = ::snprintf(path, sizeof(path), "%s/lib/modules", home);
  if (count <= 0 || static_cast<size_t>(count) >= sizeof(path)) return ENAMETOOLONG;
  int code = regular_file(path, observed);
  if (code) return code;
  if (expected != pinned_image_bytes || *observed != expected) return EPROTO;
  errno = 0;
  const int fd = ::open(path, O_RDONLY);
  if (fd < 0) return errno > 0 ? errno : EIO;
  // Validate through the production fd metadata adapter too. No SDK struct
  // stat ever crosses the native import from this bootstrap check.
  Ps4jvmIoStat opened = {};
  errno = 0;
  const int metadata_code = ps4jvm_io_fstat(fd, &opened);
  if (metadata_code) code = native_error(metadata_code);
  else if ((opened.st_mode & 0170000) != 0100000 || opened.st_size != static_cast<int64_t>(expected)) code = EPROTO;
  unsigned char header[8] = {};
  if (!code) {
    size_t read_bytes = 0;
    while (read_bytes != sizeof(header)) {
      errno = 0;
      const ssize_t count = ::read(fd, header + read_bytes, sizeof(header) - read_bytes);
      if (count < 0 && errno == EINTR) continue;
      if (count <= 0) { code = count < 0 && errno > 0 ? errno : EIO; break; }
      read_bytes += static_cast<size_t>(count);
    }
    const unsigned char expected_header[8] = {0xda, 0xda, 0xfe, 0xca, 0, 0, 1, 0};
    if (!code && ::memcmp(header, expected_header, sizeof(header))) code = EPROTO;
    if (!code) {
      if (expected > SIZE_MAX) code = EOVERFLOW;
      else {
        // Match the production jimage reader's complete read-only file map.
        // MAP_SHARED=1 is the native BSD flag, with no anonymous-map bits.
        errno = 0;
        void* mapped = ::mmap(NULL, static_cast<size_t>(expected), PROT_READ, 0x01, fd, 0);
        if (mapped == MAP_FAILED) {
          zero_state.image_map_code = errno > 0 ? errno : EIO;
          code = zero_state.image_map_code;
        } else {
          zero_state.image_mapped_bytes = expected;
          if (!mapped || ::memcmp(mapped, expected_header, sizeof(expected_header))) code = EPROTO;
          errno = 0;
          zero_state.image_unmap_code = native_error(::munmap(mapped, static_cast<size_t>(expected)));
          if (!code) code = zero_state.image_unmap_code;
        }
      }
    }
  }
  errno = 0;
  const int closed = ::close(fd);
  return code ? code : native_error(closed);
}
bool bounded_mapping_passed(const Ps4jvmBoundedMappingAudit& report) {
  const Ps4jvmMappingAuditCase& bsd = report.bsd_flags;
  return report.schema == 1 && report.requested_bytes == probe_heap_bytes &&
      bsd.anonymous_flag == 0x1000 && bsd.final_code == 0 &&
      bsd.reserve_code == 0 && bsd.commit_code == 0 && bsd.protect_none_code == 0 &&
      bsd.reset_code == 0 && bsd.recommit_code == 0 && bsd.release_code == 0 &&
      bsd.readback_passed && bsd.reset_zero_passed && bsd.released &&
      bsd.reserved_bytes == probe_heap_bytes && bsd.written_bytes == probe_heap_bytes &&
      bsd.verified_bytes == probe_heap_bytes && bsd.reset_verified_bytes == probe_heap_bytes;
}
}
extern "C" void ps4jvm_zero_record_vm_phase(unsigned phase) {
  zero_state.vm_phase = phase;
  if (ps4jvm_zero_vm_trace) ps4jvm_zero_vm_trace(phase);
}
extern "C" void ps4jvm_zero_record_polling_pages(uint64_t page, uint64_t allocation,
                                                 uint64_t reserved, int bad, int good) {
  zero_state.vm_page_bytes = page;
  zero_state.polling_allocation_bytes = allocation;
  zero_state.polling_reserved_address = reserved;
  zero_state.polling_bad_protect_code = bad;
  zero_state.polling_good_protect_code = good;
}
extern "C" void ps4jvm_zero_record_canonicalizer(int resolve_code, int module_id, uint64_t address,
                                                unsigned stage, int native_errno, int adapter_code) {
  zero_state.canonicalizer_resolve_code = resolve_code;
  zero_state.canonicalizer_module_id = module_id;
  zero_state.canonicalizer_backend_address = address;
  zero_state.canonicalizer_native_errno = native_errno;
  zero_state.canonicalizer_adapter_code = adapter_code;
  zero_state.canonicalizer_native_returned = stage >= 2;
  zero_state.canonicalizer_native_succeeded = stage == 3;
  if (stage == 1) ++zero_state.canonicalizer_native_calls;
}
extern "C" void ps4jvm_get_zero_runtime_report(Ps4jvmZeroRuntimeReport* report) {
  if (report) *report = zero_state;
}
extern "C" int ps4jvm_configure_zero_runtime(const Ps4jvmPropertiesConfig* properties,
                                             const char* module, uint64_t image_bytes) {
  if (initialization_started) return EBUSY;
  zero_state = {}; zero_state.schema = 4;
  zero_state.polling_bad_protect_code = zero_state.polling_good_protect_code = ENOSYS;
  zero_state.canonicalizer_resolve_code = zero_state.canonicalizer_native_errno = ENOSYS;
  zero_state.canonicalizer_adapter_code = ENOSYS;
  zero_state.canonicalizer_module_id = -1;
  zero_state.configured_image_bytes = image_bytes;
  int code = !properties || !absolute_path_fits(properties->home_directory) ||
      !absolute_path_fits(properties->temporary_directory) || !absolute_path_fits(module) ? EINVAL : 0;
  if (!code) {
    zero_state.image_code = validate_image(properties->home_directory, image_bytes, &zero_state.observed_image_bytes);
    code = zero_state.image_code;
  }
  if (!code) {
    uint64_t module_bytes = 0;
    zero_state.module_code = regular_file(module, &module_bytes);
    if (!zero_state.module_code && module_bytes == 0) zero_state.module_code = EPROTO;
    code = zero_state.module_code;
  }
  if (!code) {
    zero_state.properties_code = ps4jvm_configure_properties(properties);
    code = zero_state.properties_code;
  }
  if (!code) code = ps4jvm_set_runtime_paths(properties->home_directory, module, properties->temporary_directory);
  zero_state.configuration_code = code;
  zero_state.configured = code == 0;
  return code;
}
'''


INIT_2 = r'''
  enter_zero_stage(1);
  if (!zero_state.configured || zero_state.configuration_code) {
    warning("Orbis Zero runtime must be configured before JNI_CreateJavaVM");
    return JNI_ERR;
  }
  zero_state.priority_code = ThreadPriorityPolicy == 0 ? 0 : EINVAL;
  if (zero_state.priority_code) {
    warning("Orbis Zero probe requires ThreadPriorityPolicy=0");
    return JNI_ERR;
  }
  enter_zero_stage(2);
  zero_state.max_ram_policy_bytes = static_cast<uint64_t>(MaxRAM);
  zero_state.max_heap_policy_bytes = static_cast<uint64_t>(MaxHeapSize);
  zero_state.max_ram_explicit = JVMFlag::is_cmdline(FLAG_MEMBER_ENUM(MaxRAM));
  zero_state.max_heap_explicit = JVMFlag::is_cmdline(FLAG_MEMBER_ENUM(MaxHeapSize));
  // These are explicit bounded probe policies, never reported physical RAM.
  zero_state.limits_code = zero_state.max_ram_explicit && zero_state.max_heap_explicit &&
      JVMFlag::is_cmdline(FLAG_MEMBER_ENUM(CompressedClassSpaceSize)) &&
      JVMFlag::is_cmdline(FLAG_MEMBER_ENUM(MaxMetaspaceSize)) &&
      MaxRAM == max_ram_policy_bytes && MaxHeapSize == probe_heap_bytes &&
      CompressedClassSpaceSize == class_space_policy_bytes && MaxMetaspaceSize == max_metaspace_policy_bytes &&
      InitialHeapSize <= probe_heap_bytes && UseSerialGC && ReduceSignalUsage &&
      !UseNUMA && !UseNUMAInterleaving && !UseLargePages && !MaxFDLimit &&
      !PerfAllowAtExitRegistration && AllocateHeapAt == NULL ? 0 : EINVAL;
  if (zero_state.limits_code) {
    warning("Orbis Zero requires explicit MaxRAM=128m/Xmx32m/CompressedClassSpaceSize=16m/MaxMetaspaceSize=64m and the documented SerialGC probe options");
    return JNI_ERR;
  }
  Ps4jvmPropertiesReport properties = {};
  zero_state.properties_code = ps4jvm_get_properties_report(&properties);
  if (!zero_state.properties_code && (!properties.configured || properties.configuration_code || !properties.canaries_intact))
    zero_state.properties_code = properties.configuration_code ? properties.configuration_code : EPROTO;
  if (zero_state.properties_code) return JNI_ERR;
  enter_zero_stage(3);
  zero_state.mapping_code = ps4jvm_audit_bounded_mapping(probe_heap_bytes, &zero_state.mapping);
  if (!zero_state.mapping_code && !bounded_mapping_passed(zero_state.mapping)) zero_state.mapping_code = EPROTO;
  // memory_code now names the actual bounded contract in this generated build;
  // physical/available counters still return their native unsupported status.
  startup_state.memory_code = zero_state.mapping_code;
  if (zero_state.mapping_code) return JNI_ERR;
  enter_zero_stage(4);
  zero_state.image_code = validate_image(runtime_home, zero_state.configured_image_bytes, &zero_state.observed_image_bytes);
  startup_state.runtime_image_code = zero_state.image_code;
  if (zero_state.image_code) return JNI_ERR;
  uint64_t module_bytes = 0;
  zero_state.module_code = regular_file(runtime_module_path, &module_bytes);
  if (!zero_state.module_code && !module_bytes) zero_state.module_code = EPROTO;
  if (zero_state.module_code) return JNI_ERR;
  enter_zero_stage(5);
  zero_state.signal_code = ps4jvm_zero_signal_preflight(&zero_state.signals);
  if (!zero_state.signal_code && (zero_state.signals.queried_signals != PS4JVM_ZERO_SIGNAL_COUNT ||
      !zero_state.signals.canaries_intact || zero_state.signals.delivered != 1 ||
      zero_state.signals.handler_retained || !zero_state.signals.action_readback_matches ||
      !zero_state.signals.mask_readback_matches || zero_state.signals.restored_code ||
      zero_state.signals.restore_action_code || zero_state.signals.restore_mask_code)) zero_state.signal_code = EPROTO;
  if (zero_state.signal_code) return JNI_ERR;
  enter_zero_stage(6);
  zero_state.jump_code = ps4jvm_zero_jump_probe(&zero_state.jump);
  if (!zero_state.jump_code && (zero_state.jump.cases_completed != 2 || !zero_state.jump.canaries_intact ||
      !zero_state.jump.mask_restored || zero_state.jump.pair_mask_error || zero_state.jump.cleanup_code)) zero_state.jump_code = EPROTO;
  if (zero_state.jump_code) return JNI_ERR;
  // Actual pinned BSD startup ordering. No synthetic JNI_OK shortcut.
  DEBUG_ONLY(os::set_mutex_init_done();)
  enter_zero_stage(7);
  os::Posix::init_2();
  enter_zero_stage(8);
  zero_state.posix_signals_code = PosixSignals::init();
  if (zero_state.posix_signals_code != JNI_OK) return JNI_ERR;
  enter_zero_stage(9);
  zero_state.minimum_stack_code = Posix::set_minimum_stack_sizes();
  if (zero_state.minimum_stack_code != JNI_OK) return JNI_ERR;
  enter_zero_stage(10);
  return JNI_OK;
'''


STAT = r'''
  if (!path || !sbuf) { errno = EINVAL; return -1; }
  Ps4jvmIoStat native = {};
  const int code = ps4jvm_io_stat(path, &native);
  if (code) return -1;
  // The SDK struct is internal storage only. Its layout is never passed to
  // native stat. Only actual adapter fields required by bootstrap are copied.
  ::memset(sbuf, 0, sizeof(*sbuf));
  sbuf->st_mode = native.st_mode; sbuf->st_size = native.st_size;
  sbuf->st_atim.tv_sec = native.st_atim.tv_sec; sbuf->st_atim.tv_nsec = native.st_atim.tv_nsec;
  sbuf->st_mtim.tv_sec = native.st_mtim.tv_sec; sbuf->st_mtim.tv_nsec = native.st_mtim.tv_nsec;
  return 0;
'''


JNI_GET_PROCESS_HANDLE = r'''
    // Builtin JNI lookup must use the same immutable token as HotSpot.
    // The SDK dlopen(NULL) path cannot resolve this static registry.
    void* handle = ps4jvm_builtin_java_handle();
    if (!handle) errno = ENOENT;
    return handle;
'''


NATIVE_REALPATH = r'''#include "zero_runtime_config.h"
#include <orbis/libkernel.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
namespace {
constexpr uint64_t realpath_guard = UINT64_C(0x438afcd67259e10b);
constexpr size_t native_path_max = 4096;
using NativeRealpath = char* (*)(const char*, char*);
struct NativeBackend { int id; NativeRealpath path; };
extern "C" int realpath_query(void*, void**, void**, int32_t*) __asm__("sceKernelQueryMemoryProtection");
static_assert(sizeof(OrbisKernelModuleInfo) == 352 && offsetof(OrbisKernelModuleInfo, segmentInfo) == 264 &&
              offsetof(OrbisKernelModuleInfo, segmentCount) == 328, "Native module ABI");
int native_code(int code) {
    if (!code) return 0;
    const uint32_t value = static_cast<uint32_t>(code);
    if ((value & 0xffff0000U) == 0x80020000U && (value & 0xffffU)) return value & 0xffffU;
    return code > 0 && code < 256 ? code : EIO;
}
int checked_mapping(const void* pointer, size_t bytes, int required, int expected = -1) {
    const uintptr_t address = reinterpret_cast<uintptr_t>(pointer);
    if (address < 16384 || !bytes || address > UINTPTR_MAX - bytes) return EFAULT;
    struct { uint64_t before; void* start; void* end; int32_t protection; uint32_t padding; uint64_t after; }
        mapping = {realpath_guard, nullptr, nullptr, 0, 0xa495c381U, realpath_guard};
    const int code = realpath_query(const_cast<void*>(pointer), &mapping.start, &mapping.end, &mapping.protection);
    if (mapping.before != realpath_guard || mapping.after != realpath_guard || mapping.padding != 0xa495c381U) return EFAULT;
    if (code) return native_code(code);
    const uintptr_t start = reinterpret_cast<uintptr_t>(mapping.start), end = reinterpret_cast<uintptr_t>(mapping.end);
    if (start < 16384 || start > address || end <= start || address + bytes > end ||
        (mapping.protection & ~7) || (mapping.protection & required) != required ||
        (expected >= 0 && mapping.protection != expected)) return EPROTO;
    return 0;
}
int checked_export(const OrbisKernelModuleInfo& info, const void* pointer) {
    const uintptr_t address = reinterpret_cast<uintptr_t>(pointer);
    if (address < 16384) return ENOENT;
    for (uint32_t i = 0; i < info.segmentCount; ++i) {
        const auto& segment = info.segmentInfo[i];
        const uintptr_t start = reinterpret_cast<uintptr_t>(segment.address);
        if (address >= start && address < start + segment.size) {
            if ((segment.prot & 5) != 5) return EACCES;
            return checked_mapping(pointer, 1, 5, segment.prot);
        }
    }
    return EFAULT;
}
int resolve_backend(NativeBackend* backend) {
    *backend = {-1, nullptr};
    struct { uint64_t before; OrbisKernelModule value[256]; uint64_t after; }
        modules = {realpath_guard, {}, realpath_guard};
    struct { uint64_t before; size_t value; uint64_t after; }
        count = {realpath_guard, SIZE_MAX, realpath_guard};
    int code = sceKernelGetModuleList(modules.value, 256, &count.value);
    if (modules.before != realpath_guard || modules.after != realpath_guard ||
        count.before != realpath_guard || count.after != realpath_guard) return EFAULT;
    if (code) return native_code(code);
    if (count.value > 256) return EOVERFLOW;
    for (size_t i = 0; i < count.value; ++i) {
        if (modules.value[i] > INT32_MAX) return EPROTO;
        for (size_t j = 0; j < i; ++j) if (modules.value[i] == modules.value[j]) return EPROTO;
    }
    bool found = false;
    for (size_t i = 0; i < count.value; ++i) {
        struct { uint64_t before; OrbisKernelModuleInfo value; uint64_t after; }
            info = {realpath_guard, {}, realpath_guard};
        info.value.size = sizeof(info.value);
        code = sceKernelGetModuleInfo(modules.value[i], &info.value);
        if (info.before != realpath_guard || info.after != realpath_guard) return EFAULT;
        if (code) return native_code(code);
        if ((info.value.size != 0 && info.value.size != sizeof(info.value)) ||
            strnlen(info.value.name, sizeof(info.value.name)) == sizeof(info.value.name)) return EPROTO;
        if (strcmp(info.value.name, "libSceLibcInternal")) continue;
        if (found) return EEXIST;
        if (!info.value.segmentCount || info.value.segmentCount > 4) return EPROTO;
        for (uint32_t j = 0; j < info.value.segmentCount; ++j) {
            const auto& segment = info.value.segmentInfo[j];
            const uintptr_t start = reinterpret_cast<uintptr_t>(segment.address);
            if (start < 16384 || !segment.size || start > UINTPTR_MAX - segment.size || (segment.prot & ~7)) return EPROTO;
            for (uint32_t k = 0; k < j; ++k) {
                const auto& previous = info.value.segmentInfo[k];
                const uintptr_t prior = reinterpret_cast<uintptr_t>(previous.address);
                if (start < prior + previous.size && prior < start + segment.size) return EPROTO;
            }
        }
        struct { uint64_t before; void* value; uint64_t after; }
            path = {realpath_guard, nullptr, realpath_guard};
        code = sceKernelDlsym(modules.value[i], "realpath", &path.value);
        if (path.before != realpath_guard || path.after != realpath_guard) return EFAULT;
        if (code) return native_code(code);
        code = checked_export(info.value, path.value);
        if (code) return code;
        *backend = {static_cast<int>(modules.value[i]), reinterpret_cast<NativeRealpath>(path.value)};
        found = true;
    }
    return found ? 0 : ENOENT;
}
}
extern "C" char* ps4jvm_zero_native_realpath(const char* path, char* output) {
    if (!path || !output) { errno = EINVAL; return nullptr; }
    if (strnlen(path, native_path_max + 1) >= native_path_max) { errno = ENAMETOOLONG; return nullptr; }
    ps4jvm_zero_record_vm_phase(626);
    NativeBackend backend;
    const int resolved = resolve_backend(&backend);
    const uint64_t address = resolved ? 0 : reinterpret_cast<uintptr_t>(backend.path);
    ps4jvm_zero_record_canonicalizer(resolved, backend.id, address, 0, ENOSYS, resolved);
    ps4jvm_zero_record_vm_phase(627);
    if (resolved) { errno = resolved; return nullptr; }
    ps4jvm_zero_record_vm_phase(628);
    // The SDK does not establish a typed ABI for the native errno accessor.
    // Do not call an inferred signature or invent a filesystem error.
    ps4jvm_zero_record_canonicalizer(0, backend.id, address, 0, ENOSYS, ENOSYS);
    ps4jvm_zero_record_vm_phase(629);
    struct { uint64_t before; char value[native_path_max]; uint64_t after; }
        result = {realpath_guard, {}, realpath_guard};
    memset(result.value, 0xa5, sizeof(result.value));
    ps4jvm_zero_record_canonicalizer(0, backend.id, address, 1, ENOSYS, ENOSYS);
    ps4jvm_zero_record_vm_phase(630);
    char* returned = backend.path(path, result.value);
    const int observed_errno = ENOSYS; // Native errno is explicitly unavailable.
    ps4jvm_zero_record_canonicalizer(0, backend.id, address, 2, observed_errno, ENOSYS);
    ps4jvm_zero_record_vm_phase(631);
    int code = 0;
    size_t length = 0;
    if (result.before != realpath_guard || result.after != realpath_guard) code = EFAULT;
    else if (!returned) code = ENOSYS;
    else if (returned != result.value || result.value[0] != '/' ||
             (length = strnlen(result.value, sizeof(result.value))) == sizeof(result.value)) code = EPROTO;
    ps4jvm_zero_record_canonicalizer(0, backend.id, address, code ? 2 : 3, observed_errno, code);
    ps4jvm_zero_record_vm_phase(632);
    if (!code) memcpy(output, result.value, length + 1);
    errno = code;
    ps4jvm_zero_record_vm_phase(633);
    return code ? nullptr : output;
}
'''


LOAD_JAVA_STATIC = r'''
  assert(CanonicalizeEntry == NULL, "should not load java library twice");
  // This genuine pinned libjava C export is statically linked, with the
  // original jdk_util.h signature. JNI bindings retain their own registry.
  CanonicalizeEntry = &JDK_Canonicalize;
'''


CLASS_LOADER_TRACE = [
    ('void ClassLoader::initialize(', [
        ('load_java_library();', 600, 'class_loader_java_library'),
        ('setup_bootstrap_search_path(THREAD);', 602, 'class_loader_bootstrap_search'),
    ]),
    ('void ClassLoader::load_java_library()', [
        ('CanonicalizeEntry = &JDK_Canonicalize;', 604, 'class_loader_canonicalizer_bind'),
    ]),
    ('void ClassLoader::setup_bootstrap_search_path(JavaThread* current)', [
        ('const char* sys_class_path = Arguments::get_sysclasspath();', 606, 'class_loader_sys_classpath'),
        ('setup_bootstrap_search_path_impl(current, sys_class_path);', 608, 'class_loader_search_impl'),
    ]),
    ('void ClassLoader::setup_bootstrap_search_path_impl(', [
        ('ClasspathStream cp_stream(class_path);', 610, 'class_loader_classpath_stream'),
        ('const char* path = cp_stream.get_next();', 612, 'class_loader_next_path'),
        ('if (os::stat(path, &st) == 0) {', 614, 'class_loader_path_stat', False),
        ('const char* canonical_path = get_canonical_path(path, current);', 616, 'class_loader_canonical_path'),
        ('_jrt_entry = new ClassPathImageEntry(JImage_file, canonical_path);', 618, 'class_loader_image_entry'),
    ]),
    ('char* ClassLoader::get_canonical_path(', [
        ('if ((CanonicalizeEntry)(os::native_path(orig_copy), canonical_path, JVM_MAXPATHLEN) < 0) {',
         620, 'class_loader_canonicalizer_call', False),
        ('return canonical_path;', 622, 'class_loader_canonicalizer_success', False),
    ]),
    ('ClassPathImageEntry::ClassPathImageEntry(', [
        ('_name = copy_path(name);', 624, 'class_loader_image_name'),
    ]),
]


# Each marker surrounds an actual pinned call; calls and return paths are kept.
# Number ranges identify the source scope, rather than a progress percentage.
THREAD_TRACE = [
    ('SafepointMechanism::initialize();', 100, 'safepoint_initialize'),
    ('jint adjust_after_os_result = Arguments::adjust_after_os();', 102, 'adjust_after_os'),
    ('ostream_init_log();', 104, 'ostream_init_log'),
    ('vm_init_globals();', 106, 'vm_init_globals'),
    ('_thread_oop_storage = OopStorageSet::create_strong("Thread OopStorage", mtThread);', 108, 'thread_oop_storage'),
    ('JavaThread* main_thread = new JavaThread();', 110, 'main_thread_construct'),
    ('main_thread->initialize_thread_current();', 112, 'main_thread_current'),
    ('main_thread->record_stack_base_and_size();', 114, 'main_thread_stack_bounds'),
    ('main_thread->register_thread_stack_with_NMT();', 116, 'main_thread_stack_nmt'),
    ('main_thread->set_active_handles(JNIHandleBlock::allocate_block());', 118, 'main_thread_jni_handles'),
    ('if (!main_thread->set_as_starting_thread()) {', 120, 'main_thread_os_attach', False),
    ('main_thread->stack_overflow_state()->create_stack_guard_pages();', 122, 'main_thread_stack_guards'),
    ('ObjectMonitor::Initialize();', 124, 'object_monitor_initialize'),
    ('ObjectSynchronizer::initialize();', 126, 'object_synchronizer_initialize'),
    ('jint status = init_globals();', 128, 'init_globals'),
    ('main_thread->cache_global_variables();', 130, 'main_thread_cache_globals'),
    ('VMThread::create();', 132, 'vm_thread_construct'),
    ('if (!os::create_thread(vmthread, os::vm_thread)) {', 134, 'vm_thread_os_create', False),
    ('os::start_thread(vmthread);', 136, 'vm_thread_start'),
    ('Arguments::update_vm_info_property(VM_Version::vm_info_string());', 138, 'vm_info_property'),
    ('initialize_java_lang_classes(main_thread, CHECK_JNI_ERR);', 140, 'java_lang_classes'),
    ('quicken_jni_functions();', 142, 'quicken_jni_functions'),
    ('set_init_completed();', 144, 'set_init_completed'),
    ('LogConfiguration::post_initialize();', 146, 'logging_post_initialize'),
    ('Metaspace::post_initialize();', 148, 'metaspace_post_initialize'),
    ('os::initialize_jdk_signal_support(CHECK_JNI_ERR);', 150, 'jdk_signal_support'),
    ('ServiceThread::initialize();', 152, 'service_thread_initialize'),
    ('MonitorDeflationThread::initialize();', 154, 'monitor_deflation_thread'),
    ('initialize_jsr292_core_classes(CHECK_JNI_ERR);', 156, 'jsr292_core_classes'),
    ('call_initPhase2(CHECK_JNI_ERR);', 158, 'system_init_phase_2'),
    ('call_initPhase3(CHECK_JNI_ERR);', 160, 'system_init_phase_3'),
    ('SystemDictionary::compute_java_loaders(CHECK_JNI_ERR);', 162, 'java_loaders'),
    ('call_postVMInitHook(THREAD);', 164, 'post_vm_init_hook'),
    ('create_vm_timer.end();', 166, 'vm_creation_timer_end'),
    ('return JNI_OK;', 168, 'create_vm_jni_ok', False),
]
VM_GLOBAL_TRACE = [
    (name + '();', 200 + index * 2, name)
    for index, name in enumerate(('check_ThreadShadow', 'basic_types_init', 'eventlog_init', 'mutex_init',
                                 'universe_oopstorage_init', 'chunkpool_init', 'perfMemory_init', 'SuspendibleThreadSet_init'))
]
INIT_GLOBAL_TRACE = [
    (name + '();', 400 + index * 2, name)
    for index, name in enumerate(('management_init', 'JvmtiExport::initialize_oop_storage', 'bytecodes_init',
                                 'classLoader_init1', 'compilationPolicy_init', 'codeCache_init', 'VM_Version_init',
                                 'stubRoutines_init1', 'AsyncLogWriter::initialize', 'gc_barrier_stubs_init',
                                 'interpreter_init_stub', 'accessFlags_init', 'InterfaceSupport_init', 'VMRegImpl::set_regName',
                                 'SharedRuntime::generate_stubs', 'universe2_init', 'javaClasses_init', 'interpreter_init_code',
                                 'referenceProcessor_init', 'jni_handles_init', 'vtableStubs_init', 'InlineCacheBuffer_init',
                                 'compilerOracle_init', 'dependencyContext_init', 'dependencies_init', 'stubRoutines_init2',
                                 'MethodHandles::generate_adapters'))
] + [
    ('jint status = universe_init();', 460, 'universe_init'),
    ('if (!compileBroker_init()) {', 462, 'compileBroker_init', False),
    ('if (!universe_post_init()) {', 464, 'universe_post_init', False),
]
POLLING_TRACE = [
    (300, 'polling_reserve_begin'), (301, 'polling_reserve_return'),
    (302, 'polling_commit_begin'), (303, 'polling_commit_return'),
    (304, 'polling_bad_protect_begin'), (305, 'polling_bad_protect_return'),
    (306, 'polling_good_protect_begin'), (307, 'polling_good_protect_return'),
]


# Universe entry and its initial guarantees are traced because the outer 460
# marker does not establish that any work inside universe_init has completed.
UNIVERSE_TRACE = [
    ('jint universe_init()', [
        ('assert(!Universe::_fully_initialized, "called after initialize_vtables");',
         700, 'universe_body_entry', False),
        ('guarantee(1 << LogHeapWordSize == sizeof(HeapWord),\n'
         '         "LogHeapWordSize is incorrect.");', 702, 'universe_heap_word_size_guarantee'),
        ('guarantee(sizeof(oop) >= sizeof(HeapWord), "HeapWord larger than oop?");',
         704, 'universe_oop_word_size_guarantee'),
        ('guarantee(sizeof(oop) % sizeof(HeapWord) == 0,\n'
         '            "oop size is not not a multiple of HeapWord size");',
         706, 'universe_oop_size_multiple_guarantee'),
        ('TraceTime timer("Genesis", TRACETIME_LOG(Info, startuptime));', 708, 'universe_genesis_timer'),
        ('initialize_global_behaviours();', 710, 'universe_global_behaviours'),
        ('GCLogPrecious::initialize();', 712, 'universe_gc_precious_log'),
        ('GCConfig::arguments()->initialize_heap_sizes();', 714, 'universe_heap_arguments'),
        ('jint status = Universe::initialize_heap();', 716, 'universe_initialize_heap'),
        ('Universe::initialize_tlab();', 718, 'universe_initialize_tlab'),
        ('Metaspace::global_initialize();', 720, 'universe_metaspace_initialize'),
        ('MetaspaceCounters::initialize_performance_counters();', 722, 'universe_metaspace_counters'),
        ('if (!JVMFlagLimit::check_all_constraints(JVMFlagConstraintPhase::AfterMemoryInit)) {',
         724, 'universe_after_memory_constraints', False),
        ('return JNI_EINVAL;', 725, 'universe_after_memory_constraints_rejected', False),
        ('return status;', 727, 'universe_heap_initialize_rejected', False),
        ('ClassLoaderData::init_null_class_loader_data();', 728, 'universe_null_class_loader_data'),
        ('Universe::_finalizer_register_cache = new LatestMethodCache();', 730, 'universe_finalizer_cache'),
        ('Universe::_loader_addClass_cache    = new LatestMethodCache();', 732, 'universe_loader_cache'),
        ('Universe::_throw_illegal_access_error_cache = new LatestMethodCache();', 734, 'universe_illegal_access_cache'),
        ('Universe::_throw_no_such_method_error_cache = new LatestMethodCache();', 736, 'universe_no_such_method_cache'),
        ('Universe::_do_stack_walk_cache = new LatestMethodCache();', 738, 'universe_stack_walk_cache'),
        ('SymbolTable::create_table();', 740, 'universe_symbol_table'),
        ('Universe::initialize_verify_flags();', 744, 'universe_verify_flags'),
        ('ResolvedMethodTable::create_table();', 746, 'universe_resolved_method_table'),
        ('return JNI_OK;', 748, 'universe_jni_ok', False),
    ]),
    ('jint Universe::initialize_heap()', [
        ('_collectedHeap = GCConfig::arguments()->create_heap();', 770, 'universe_create_heap'),
        ('log_info(gc)("Using %s", _collectedHeap->name());', 772, 'universe_heap_name_log'),
        ('return _collectedHeap->initialize();', 774, 'universe_heap_initialize', False),
    ]),
    ('void Universe::initialize_tlab()', [
        ('ThreadLocalAllocBuffer::set_max_size(Universe::heap()->max_tlab_size());', 780, 'universe_tlab_max_size'),
        ('ThreadLocalAllocBuffer::startup_initialization();', 782, 'universe_tlab_startup'),
    ]),
    ('ReservedHeapSpace Universe::reserve_heap(', [
        ('ReservedHeapSpace total_rs(total_reserved, alignment, page_size, AllocateHeapAt);',
         790, 'universe_heap_reservation'),
        ('CompressedOops::initialize(total_rs);', 792, 'universe_compressed_oops'),
        ('Universe::calculate_verify_data((HeapWord*)total_rs.base(), (HeapWord*)total_rs.end());',
         794, 'universe_heap_verify_data'),
        ('vm_exit_during_initialization(\n'
         '    err_msg("Could not reserve enough space for " SIZE_FORMAT "KB object heap",\n'
         '            total_reserved/K));', 796, 'universe_heap_reservation_failed', False),
    ]),
]
GEN_HEAP_TRACE = [
    ('jint GenCollectedHeap::initialize()', [
        ('guarantee(HeapWordSize == wordSize, "HeapWordSize must equal wordSize");', 810, 'gen_heap_word_size_guarantee'),
        ('ReservedHeapSpace heap_rs = allocate(HeapAlignment);', 812, 'gen_heap_allocate'),
        ('initialize_reserved_region(heap_rs);', 814, 'gen_heap_reserved_region'),
        ('_rem_set = create_rem_set(heap_rs.region());', 816, 'gen_heap_card_table_construct'),
        ('_rem_set->initialize();', 818, 'gen_heap_card_table_initialize'),
        ('CardTableBarrierSet *bs = new CardTableBarrierSet(_rem_set);', 820, 'gen_heap_barrier_set_construct'),
        ('bs->initialize();', 822, 'gen_heap_barrier_set_initialize'),
        ('BarrierSet::set_barrier_set(bs);', 824, 'gen_heap_barrier_set_publish'),
        ('ReservedSpace young_rs = heap_rs.first_part(_young_gen_spec->max_size());', 826, 'gen_heap_young_reservation'),
        ('_young_gen = _young_gen_spec->init(young_rs, rem_set());', 828, 'gen_heap_young_generation_initialize'),
        ('ReservedSpace old_rs = heap_rs.last_part(_young_gen_spec->max_size());', 830, 'gen_heap_old_reservation'),
        ('old_rs = old_rs.first_part(_old_gen_spec->max_size());', 832, 'gen_heap_old_reservation_trim'),
        ('_old_gen = _old_gen_spec->init(old_rs, rem_set());', 834, 'gen_heap_old_generation_initialize'),
        ('GCInitLogger::print();', 836, 'gen_heap_init_log'),
        ('return JNI_OK;', 838, 'gen_heap_jni_ok', False),
        ('return JNI_ENOMEM;', 839, 'gen_heap_jni_enomem', False),
    ]),
    ('ReservedHeapSpace GenCollectedHeap::allocate(', [
        ('ReservedHeapSpace heap_rs = Universe::reserve_heap(total_reserved, alignment);',
         840, 'gen_heap_reserve'),
        ('os::trace_page_sizes("Heap",\n'
         '                       MinHeapSize,\n'
         '                       total_reserved,\n'
         '                       used_page_size,\n'
         '                       heap_rs.base(),\n'
         '                       heap_rs.size());', 842, 'gen_heap_page_sizes_log'),
    ]),
]
METASPACE_TRACE = [
    ('void Metaspace::global_initialize()', [
        ('MetaspaceGC::initialize();', 902, 'metaspace_gc_initialize'),
        ('metaspace::ChunkHeaderPool::initialize();', 904, 'metaspace_chunk_header_pool'),
        ('if (using_class_space() && !class_space_is_initialized()) {', 906, 'metaspace_class_space_branch', False),
        ('ReservedSpace rs;', 908, 'metaspace_empty_reserved_space'),
        ('const size_t size = align_up(CompressedClassSpaceSize, Metaspace::reserve_alignment());',
         910, 'metaspace_class_space_size'),
        ('rs = ReservedSpace(size, Metaspace::reserve_alignment(),\n'
         '                         os::vm_page_size() /* large */, (char*)base);',
         912, 'metaspace_forced_class_reservation'),
        ('rs = ReservedSpace(size, Metaspace::reserve_alignment(),\n'
         '                             os::vm_page_size(), (char*)base);',
         914, 'metaspace_preferred_class_reservation'),
        ('rs = Metaspace::reserve_address_space_for_compressed_classes(size);',
         916, 'metaspace_fallback_class_reservation'),
        ('vm_exit_during_initialization(\n'
         '          err_msg("Could not allocate compressed class space: " SIZE_FORMAT " bytes",\n'
         '                   CompressedClassSpaceSize));', 918, 'metaspace_class_reservation_failed', False),
        ('MemTracker::record_virtual_memory_type((address)rs.base(), mtClass);', 920, 'metaspace_class_memory_type'),
        ('Metaspace::initialize_class_space(rs);', 922, 'metaspace_class_space_initialize'),
        ('CompressedKlassPointers::initialize((address)rs.base(), rs.size());', 924, 'metaspace_compressed_klass_initialize'),
        ('MetaspaceContext::initialize_nonclass_space_context();', 926, 'metaspace_nonclass_context'),
        ('_tracer = new MetaspaceTracer();', 928, 'metaspace_tracer_construct'),
        ('MetaspaceContext::context_class()->cm()->get_chunk(metaspace::chunklevel::HIGHEST_CHUNK_LEVEL);',
         930, 'metaspace_dummy_class_chunk'),
        ('Metaspace::print_compressed_class_space(&ls);', 932, 'metaspace_class_space_log'),
        ('CompressedKlassPointers::print_mode(&ls);', 934, 'metaspace_compressed_klass_log'),
    ]),
    ('ReservedSpace Metaspace::reserve_address_space_for_compressed_classes(', [
        ('return ReservedSpace(size, Metaspace::reserve_alignment(), os::vm_page_size(), (char*)NULL);',
         940, 'metaspace_arbitrary_class_reservation', False),
    ]),
    ('void Metaspace::initialize_class_space(', [
        ('MetaspaceContext::initialize_class_space_context(rs);', 942, 'metaspace_class_context'),
    ]),
]
METASPACE_CONTEXT_TRACE = [
    ('MetaspaceContext* MetaspaceContext::create_expandable_context(', [
        ('VirtualSpaceList* vsl = new VirtualSpaceList(name, commit_limiter);', 960, 'metaspace_expandable_vsl'),
        ('ChunkManager* cm = new ChunkManager(name, vsl);', 962, 'metaspace_expandable_chunk_manager'),
        ('return new MetaspaceContext(name, vsl, cm);', 964, 'metaspace_expandable_context_construct', False),
    ]),
    ('MetaspaceContext* MetaspaceContext::create_nonexpandable_context(', [
        ('VirtualSpaceList* vsl = new VirtualSpaceList(name, rs, commit_limiter);', 966, 'metaspace_nonexpandable_vsl'),
        ('ChunkManager* cm = new ChunkManager(name, vsl);', 968, 'metaspace_nonexpandable_chunk_manager'),
        ('return new MetaspaceContext(name, vsl, cm);', 970, 'metaspace_nonexpandable_context_construct', False),
    ]),
    ('void MetaspaceContext::initialize_class_space_context(', [
        ('_class_space_context = create_nonexpandable_context("class-space", rs, CommitLimiter::globalLimiter());',
         974, 'metaspace_class_context_publish'),
    ]),
    ('void MetaspaceContext::initialize_nonclass_space_context()', [
        ('_nonclass_space_context = create_expandable_context("non-class-space", CommitLimiter::globalLimiter());',
         976, 'metaspace_nonclass_context_publish'),
    ]),
]
METASPACE_CHUNK_TRACE = [
    ('Metachunk* ChunkManager::get_chunk(', [
        ('assert(preferred_level <= max_level, "Sanity");', 980, 'metaspace_get_chunk_entry', False),
        ('MutexLocker fcl(Metaspace_lock, Mutex::_no_safepoint_check_flag);', 982, 'metaspace_get_chunk_lock'),
        ('c = _chunks.search_chunk_ascending(preferred_level, MIN2((chunklevel_t)(preferred_level + 2), max_level), min_committed_words);',
         984, 'metaspace_chunk_search_small_committed'),
        ('c = _chunks.search_chunk_descending(preferred_level, min_committed_words);', 986, 'metaspace_chunk_search_large_committed'),
        ('c = _chunks.search_chunk_ascending(preferred_level, max_level, min_committed_words);',
         988, 'metaspace_chunk_search_all_committed'),
        ('c = _chunks.search_chunk_ascending(preferred_level, max_level, 0);', 990, 'metaspace_chunk_search_small_uncommitted'),
        ('c = _chunks.search_chunk_descending(preferred_level, 0);', 992, 'metaspace_chunk_search_large_uncommitted'),
        ('c = _vslist->allocate_root_chunk();', 994, 'metaspace_root_chunk_allocate'),
        ('split_chunk_and_add_splinters(c, preferred_level);', 996, 'metaspace_chunk_split'),
        ('if (c->ensure_committed_locked(to_commit) == false) {', 998, 'metaspace_chunk_ensure_committed', False),
        ('return_chunk_locked(c);', 1002, 'metaspace_failed_commit_chunk_return'),
        ('c->set_in_use();', 1004, 'metaspace_chunk_set_in_use'),
        ('InternalStats::inc_num_chunks_taken_from_freelist();', 1006, 'metaspace_chunk_taken_counter'),
        ('return c;', 1008, 'metaspace_get_chunk_result', False),
    ]),
    ('void ChunkManager::split_chunk_and_add_splinters(', [
        ('c->vsnode()->split(target_level, c, &_chunks);', 1020, 'metaspace_virtual_node_split'),
        ('InternalStats::inc_num_chunk_splits();', 1022, 'metaspace_chunk_split_counter'),
    ]),
]


def instrument_calls(text, signature, calls, overlay):
    original = overlay.extract_function(text, signature)
    instrumented = original
    phases = []
    for row in calls:
        anchor, phase, name = row[:3]
        after = len(row) == 3 or row[3]
        if original.count(anchor) != 1:
            raise ValueError('Pinned startup trace anchor differs: ' + anchor)
        beginning = original.rfind('\n', 0, original.index(anchor)) + 1
        indent = original[beginning:original.index(anchor)]
        if indent.strip():
            raise ValueError('Startup trace anchor must begin a statement: ' + anchor)
        replacement = f'ps4jvm_zero_record_vm_phase({phase});\n{indent}' + anchor
        phases.append({'phase': phase, 'name': name + '_begin'})
        if after:
            replacement += f'\n{indent}ps4jvm_zero_record_vm_phase({phase + 1});'
            phases.append({'phase': phase + 1, 'name': name + '_return'})
        instrumented = instrumented.replace(anchor, replacement, 1)
    return text.replace(original, instrumented, 1), phases


def instrument_universe_completions(text, overlay):
    """Finish markers whose original return/conditional statements stay intact."""
    signature = 'jint universe_init()'
    original = overlay.extract_function(text, signature)
    instrumented = original
    constraints_end = ('    return JNI_EINVAL;\n  }\n\n'
                       '  // Create memory for metadata.')
    if original.count(constraints_end) != 1:
        raise ValueError('Pinned universe constraint completion anchor differs')
    instrumented = instrumented.replace(constraints_end,
        '    return JNI_EINVAL;\n  }\n  ps4jvm_zero_record_vm_phase(726);\n\n'
        '  // Create memory for metadata.', 1)
    # Only the non-CDS table branch exists in this build. Preserve the pinned
    # excluded CDS branch, including its distinct StringTable call, verbatim.
    string_table = ('    ps4jvm_zero_record_vm_phase(741);\n'
                    '    StringTable::create_table();')
    if original.count(string_table) != 1:
        raise ValueError('Pinned universe non-CDS string table anchor differs')
    instrumented = instrumented.replace(string_table,
        '    ps4jvm_zero_record_vm_phase(741);\n'
        '    ps4jvm_zero_record_vm_phase(742);\n'
        '    StringTable::create_table();\n'
        '    ps4jvm_zero_record_vm_phase(743);', 1)
    text = text.replace(original, instrumented, 1)
    heap_signature = 'jint Universe::initialize_heap()'
    original = overlay.extract_function(text, heap_signature)
    direct_return = '  return _collectedHeap->initialize();'
    if original.count(direct_return) != 1:
        raise ValueError('Pinned universe heap direct return anchor differs')
    text = text.replace(original, original.replace(direct_return,
        '  Ps4jvmZeroVmPhaseReturn zero_heap_initialize_return(775);\n' + direct_return, 1), 1)
    return text, [
        {'phase': 726, 'name': 'universe_after_memory_constraints_return', 'function': signature},
        {'phase': 742, 'name': 'universe_string_table_begin', 'function': signature},
        {'phase': 743, 'name': 'universe_string_table_return', 'function': signature},
        {'phase': 775, 'name': 'universe_heap_initialize_return', 'function': heap_signature},
    ]


def instrument_metaspace_completions(text, relative, overlay):
    """Record direct returns and conditional results without rewriting calls."""
    phases = []
    return_sites = []
    if relative.endswith('/metaspace.cpp'):
        signature = 'void Metaspace::global_initialize()'
        original = overlay.extract_function(text, signature)
        instrumented = original.replace('  ps4jvm_zero_record_vm_phase(902);',
            '  ps4jvm_zero_record_vm_phase(900);\n  ps4jvm_zero_record_vm_phase(902);', 1)
        instrumented = instrumented[:-1] + '  ps4jvm_zero_record_vm_phase(936);\n}'
        text = text.replace(original, instrumented, 1)
        phases.extend([
            {'phase': 900, 'name': 'metaspace_global_initialize_entry', 'function': signature},
            {'phase': 936, 'name': 'metaspace_global_initialize_return', 'function': signature},
        ])
        return_sites.append(('ReservedSpace Metaspace::reserve_address_space_for_compressed_classes(',
            'return ReservedSpace(size, Metaspace::reserve_alignment(), os::vm_page_size(), (char*)NULL);',
            'zero_metaspace_arbitrary_reservation_return', 941, 'metaspace_arbitrary_class_reservation_return'))
    elif relative.endswith('/metaspaceContext.cpp'):
        return_sites.extend([
            ('MetaspaceContext* MetaspaceContext::create_expandable_context(',
             'return new MetaspaceContext(name, vsl, cm);', 'zero_metaspace_expandable_context_return',
             965, 'metaspace_expandable_context_construct_return'),
            ('MetaspaceContext* MetaspaceContext::create_nonexpandable_context(',
             'return new MetaspaceContext(name, vsl, cm);', 'zero_metaspace_nonexpandable_context_return',
             971, 'metaspace_nonexpandable_context_construct_return'),
        ])
    elif relative.endswith('/chunkManager.cpp'):
        signature = 'Metachunk* ChunkManager::get_chunk('
        original = overlay.extract_function(text, signature)
        ensure_begin = '      if (c->ensure_committed_locked(to_commit) == false) {\n'
        ensure_end = '        c = NULL;\n      }\n    }\n    if (c != NULL) {'
        if original.count(ensure_begin) != 1 or original.count(ensure_end) != 1:
            raise ValueError('Pinned metaspace chunk commit completion anchor differs')
        instrumented = original.replace(ensure_begin,
            ensure_begin + '        ps4jvm_zero_record_vm_phase(999);\n', 1)
        instrumented = instrumented.replace(ensure_end,
            '        c = NULL;\n      }\n      ps4jvm_zero_record_vm_phase(1000);\n'
            '    }\n    if (c != NULL) {', 1)
        text = text.replace(original, instrumented, 1)
        phases.extend([
            {'phase': 999, 'name': 'metaspace_chunk_commit_rejected', 'function': signature},
            {'phase': 1000, 'name': 'metaspace_chunk_ensure_committed_return', 'function': signature},
        ])
        return_sites.append((signature, 'return c;', 'zero_metaspace_get_chunk_result_return',
                             1009, 'metaspace_get_chunk_result_return'))
    for signature, anchor, variable, phase, name in return_sites:
        original = overlay.extract_function(text, signature)
        if original.count(anchor) != 1:
            raise ValueError('Pinned metaspace direct return anchor differs: ' + anchor)
        instrumented = original.replace(anchor,
            f'Ps4jvmZeroVmPhaseReturn {variable}({phase});\n  ' + anchor, 1)
        text = text.replace(original, instrumented, 1)
        phases.append({'phase': phase, 'name': name, 'function': signature})
    return text, phases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUT)
    parser.add_argument('--report', type=Path, default=ROOT / 'artifacts/openjdk-zero-runtime-build.json')
    parser.add_argument('--runtime-image-report', type=Path,
                        default=ROOT / 'artifacts/openjdk-runtime-image.json',
                        help='Evidence receipt for the source-built runtime image selected by this Zero build')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = args.output.resolve() / ('run-' + stamp)
    out.mkdir(parents=True, exist_ok=False)
    embedded, embedded_input = load_report('artifacts/openjdk-embedded-components.json')
    base, base_input = load_report('build/openjdk-ps4/compile-report.json')
    old_link, link_input = load_report('build/openjdk-ps4/link-report.json')
    libjava, libjava_input = load_report('artifacts/libjava-embedded-build.json')
    properties, properties_input = load_report('artifacts/libjava-properties-build.json')
    image, image_input = load_report(str(args.runtime_image_report.resolve()))
    safe_jimage, safe_jimage_input = load_report('artifacts/openjdk-zero-jimage-build.json')
    zip_build, zip_input = load_report('artifacts/libzip-native-build.json')
    if zip_build['status'] != 'compiled_and_strict_linked' or zip_build['sourceCommit'] != PIN or not zip_build['upstreamBodiesPreserved'] or not zip_build['staticNative'] or zip_build['libraryName'] != 'zip' or not zip_build['allRequiredSymbolsLinked']:
        raise ValueError('Require pinned unchanged strict-linked static libzip')
    if embedded['status'] != 'compiled_and_strict_linked' or properties['status'] != 'compiled_native_adapter':
        raise ValueError('Required embedded/property build is not verified')
    if image['status'] != 'built_candidate' or image['hostClassesCopied'] is not False or image.get('sourceCommit') != PIN:
        raise ValueError('Runtime image must be source built, without host class copying')
    image_variant = image.get('baseRuntimeImage') is not None and image['baseRuntimeImage'] != image['runtimeImage']
    variant_inputs = []
    if image_variant:
        original_image, original_image_input = load_report('artifacts/openjdk-runtime-image.json')
        if original_image['status'] != 'built_candidate' or original_image['hostClassesCopied'] is not False or original_image.get('sourceCommit') != PIN:
            raise ValueError('Source-built base image provenance is unavailable')
        for field in ('path', 'sha256', 'bytes'):
            if image['baseRuntimeImage'].get(field) != original_image['runtimeImage'].get(field):
                raise ValueError('Variant base image differs from the original source-built receipt')
        class_audit = image.get('imageClassVerification', {})
        reproduction = image.get('reproduction', {})
        if not image.get('systemModulesPlugin', {}).get('normalizedPinnedSourceIdentical') or \
                class_audit.get('status') != 'passed' or not class_audit.get('descriptorBytesPreserved') or \
                class_audit.get('imageSourceClassByteComparisons') != original_image['classCount'] - 1 or \
                class_audit.get('addedMetadataClasses') != 1 or class_audit.get('replacedMetadataClasses') != 1 or \
                class_audit.get('moduleTarget') != 'freebsd-amd64' or not class_audit.get('generatedMetadataDiffersFromHost') or \
                class_audit.get('candidateClassesExecuted') is not False or \
                reproduction.get('status') != 'passed' or not reproduction.get('identicalSha256') or \
                reproduction.get('independentJlinkRuns', 0) < 2 or not reproduction.get('structuralAuditsIdentical'):
            raise ValueError('Selected image variant lacks pinned-source, core-class, or independent reproduction proof')
        variant_inputs = [original_image_input,
                          verify(original_image['runtimeImage']['path'], original_image['runtimeImage']['sha256'])]
    if safe_jimage['status'] != 'compiled_and_strict_linked' or not safe_jimage['mappingFailureCheckedBeforeIndexAccess']:
        raise ValueError('Separate mapping-safe jimage archive is required')
    inputs = [embedded_input, base_input, link_input, libjava_input, properties_input, image_input, safe_jimage_input, zip_input] + variant_inputs
    for row in zip_build['inputs'] + zip_build['generatedHeaders'] + [zip_build['archive'], zip_build['externalZlibArchive']]:
        inputs.append(verify(row['path'], row['sha256']))
    for unit in zip_build['units']:
        inputs.append(verify(unit['object']['path'], unit['object']['sha256']))
    for field in ('builder', 'archive', 'overlay', 'object'):
        inputs.append(verify(safe_jimage[field]['path'], safe_jimage[field]['sha256']))
    if not safe_jimage.get('nativeJni', {}).get('staticNative'):
        raise ValueError('Pinned static jimage JNI integration is required')
    for prefix in ('source', 'object', 'generatedHeader', 'markerHeader'):
        inputs.append(verify(safe_jimage['nativeJni'][prefix], safe_jimage['nativeJni'][prefix + 'Sha256']))
    inputs.append(verify(embedded['archive'], embedded['archiveSha256']))
    embedded_members = archive_member_hashes(embedded['archive'])
    inputs.append(verify(libjava['archive'], libjava['archiveSha256']))
    for row in base['forcedIncludeInputs']:
        inputs.append(verify(row['path'], row['sha256']))
    for prefix in ('source', 'header', 'object'):
        inputs.append(verify(properties[prefix], properties[prefix + 'Sha256']))
    for prefix in ('source', 'header', 'object'):
        inputs.append(verify(libjava['ioAdapter'][prefix], libjava['ioAdapter'][prefix + 'Sha256']))
    inputs.append(verify(image['runtimeImage']['path'], image['runtimeImage']['sha256']))
    pinned_status = subprocess.run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE),
                                   'status', '--porcelain', '--untracked-files=no'], capture_output=True, text=True, check=True)
    pinned_commit = subprocess.run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE),
                                   'rev-parse', 'HEAD'], capture_output=True, text=True, check=True)
    if pinned_status.stdout.strip() or pinned_commit.stdout.strip() != PIN:
        raise ValueError('Pinned upstream tree was modified or changed revision')
    spec = importlib.util.spec_from_file_location('zero_overlay', ROOT / 'native/openjdk/prepare-source.py')
    overlay = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(overlay)
    commands, records, replacements = [], [], {}

    def run(command, name):
        command = [str(x) for x in command]
        log = out / (name + '.log')
        result = subprocess.run(command, capture_output=True, text=True)
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)})
        if result.returncode:
            raise RuntimeError(name + ' failed: ' + str(log))
        return result.stdout

    def compile_source(unit, text, name, origin, suffix='.cpp'):
        generated = out / (name + suffix)
        generated.write_text(text, encoding='utf-8')
        obj = out / (name + '.o')
        command = list(unit['command'])
        command[command.index('-c') + 1] = str(generated)
        command[command.index('-o') + 1] = str(obj)
        command[1:1] = ['-I', str(out), '-I', str(SOURCE / 'src/java.base/share/native/libjava'),
                          '-I', str(SOURCE / 'src/java.base/unix/native/libjava'), '-I', str(ROOT / 'native/openjdk'),
                          '-I', str(ROOT / 'native/libjava'), '-I', str(ROOT / 'native/ps4')]
        run(command, 'compile-' + name)
        records.append({'source': str(generated), 'sourceSha256': sha(generated),
                        'object': str(obj), 'objectSha256': sha(obj), 'original': origin})
        return obj

    header = out / 'zero_runtime_config.h'
    header.write_text(HEADER, encoding='utf-8')
    unit = next(x for x in base['hotspot'] if x['source'] == 'native/openjdk/orbis_hotspot_primitives.cpp')
    original = ROOT / unit['source']
    inputs.append(verify(original, unit['sourceSha256']))
    text = original.read_text(encoding='utf-8')
    text = text.replace('#include "../libjava/orbis_io.h"', '#include "orbis_io.h"')
    text = text.replace('#include "../ps4/runtime_host.h"', '#include "runtime_host.h"')
    anchor = 'int os::vm_page_size() {'
    if text.count(anchor) != 1:
        raise ValueError('Primitives insertion anchor differs')
    helpers = GATE_HELPERS.replace('@IMAGE_BYTES@', str(image['runtimeImage']['bytes']))
    text = text.replace(anchor, helpers + '\n' + anchor)
    text = overlay.replace_function(text, 'jint os::init_2()', INIT_2)
    replacements[unit['source']] = compile_source(unit, text, 'zero-hotspot-primitives', str(original))

    unit = next(x for x in base['hotspot'] if x['source'] == 'src/hotspot/os/posix/os_posix.cpp')
    previous = next(x for x in embedded['objects'] if x.get('original', '').endswith('os_posix.cpp'))
    inputs.append(verify(previous['source'], previous['sourceSha256']))
    text = '#include "orbis_io.h"\n' + Path(previous['source']).read_text(encoding='utf-8')
    text = overlay.replace_function(text, 'int os::stat(const char *path, struct stat *sbuf)', STAT)
    text = overlay.replace_function(text, 'bool os::same_files(const char* file1, const char* file2)',
        '  // The bounded metadata adapter does not expose device/inode identities.\n'
        '  // Claim identity only for equal paths; never compare invented zero IDs.\n'
        '  return file1 == file2 || (file1 && file2 && strcmp(file1, file2) == 0);')
    text = overlay.replace_function(text, 'bool os::has_allocatable_memory_limit(size_t* limit)',
        '  // The SDK RLIMIT_AS node and return contract are not console verified.\n'
        '  // Return unavailable, not an invented native/application limit.\n'
        '  if (limit) *limit = 0;\n  errno = ENOTSUP;\n  return false;')
    replacements[unit['source']] = compile_source(unit, text, 'zero-os-posix', previous['source'])
    # The actual class loader still uses its internal SDK structure, populated
    # only by the translated os::stat above. All selected fields are audited.
    loader = next(x for x in base['hotspot'] if x['source'].endswith('/classLoader.cpp'))
    loader_path = Path(loader['overlay']['compiledSource'])
    inputs.append(verify(loader_path, loader['overlay']['compiledSourceSha256']))
    loader_text = loader_path.read_text(encoding='utf-8')
    if '::stat(' in loader_text.replace('os::stat(', '') or '::fstat(' in loader_text:
        raise ValueError('Unexpected direct native metadata call in class loader')
    original_load_java = overlay.extract_function(loader_text, 'void ClassLoader::load_java_library()')
    if 'dll_lookup(javalib_handle, "JDK_Canonicalize", NULL)' not in original_load_java:
        raise ValueError('Pinned ClassLoader libjava export lookup differs')
    canonicalizer = next(row for row in libjava['units'] if Path(row['source']).name == 'canonicalize_md.c')
    inputs.append(verify(canonicalizer['compiledSource'], canonicalizer['compiledSourceSha256']))
    canonicalizer_headers = []
    for relative in ('src/java.base/share/native/libjava/jdk_util.h', 'src/java.base/unix/native/libjava/jdk_util_md.h'):
        source = SOURCE / relative
        canonicalizer_headers.append({'path': str(source), 'sha256': sha(source)})
        inputs.append(canonicalizer_headers[-1])
    loader_text = overlay.replace_function(loader_text, 'void ClassLoader::load_java_library()', LOAD_JAVA_STATIC)
    loader_phases = []
    for signature, calls in CLASS_LOADER_TRACE:
        loader_text, phases = instrument_calls(loader_text, signature, calls, overlay)
        loader_phases.extend(dict(row, source=loader['source'], function=signature) for row in phases)
    loader_text = '#include "zero_runtime_config.h"\n#include "jdk_util.h"\n' + loader_text
    loader_obj = compile_source(loader, loader_text, 'zero-class-loader', str(loader_path))
    replacements[loader['source']] = loader_obj

    runtime_source = ROOT / 'native/ps4/runtime_host.cpp'
    inputs.append(verify(runtime_source, old_link['runtimeHostSourceSha256']))
    runtime_text = runtime_source.read_text(encoding='utf-8')
    runtime_text = runtime_text.replace('namespace {', '#undef MAP_ANON\n#define MAP_ANON 0x1000\nnamespace {', 1)
    runtime_unit = {'command': old_link['runtimeHostCompile']['command']}
    runtime_obj = compile_source(runtime_unit, runtime_text, 'zero-runtime-host', str(runtime_source))
    startup_trace = loader_phases
    startup_overrides = []
    for relative, name, signatures in (
        ('src/hotspot/share/runtime/thread.cpp', 'zero-runtime-thread',
         [('jint Threads::create_vm(', THREAD_TRACE)]),
        ('src/hotspot/share/runtime/init.cpp', 'zero-runtime-init',
         [('void vm_init_globals()', VM_GLOBAL_TRACE), ('jint init_globals()', INIT_GLOBAL_TRACE)]),
        ('src/hotspot/share/memory/universe.cpp', 'zero-memory-universe', UNIVERSE_TRACE),
        ('src/hotspot/share/gc/shared/genCollectedHeap.cpp', 'zero-gen-collected-heap', GEN_HEAP_TRACE),
        ('src/hotspot/share/memory/metaspace.cpp', 'zero-memory-metaspace', METASPACE_TRACE),
        ('src/hotspot/share/memory/metaspace/metaspaceContext.cpp', 'zero-metaspace-context', METASPACE_CONTEXT_TRACE),
        ('src/hotspot/share/memory/metaspace/chunkManager.cpp', 'zero-metaspace-chunk-manager', METASPACE_CHUNK_TRACE),
    ):
        startup_unit = next(row for row in base['hotspot'] if row['source'] == relative)
        startup_source = SOURCE / relative
        inputs.append(verify(startup_source, startup_unit['sourceSha256']))
        startup_text = startup_source.read_text(encoding='utf-8')
        for signature, calls in signatures:
            startup_text, phases = instrument_calls(startup_text, signature, calls, overlay)
            startup_trace.extend(dict(row, source=relative, function=signature) for row in phases)
        if relative == 'src/hotspot/share/memory/universe.cpp':
            startup_text, phases = instrument_universe_completions(startup_text, overlay)
            startup_trace.extend(dict(row, source=relative) for row in phases)
        if relative in ('src/hotspot/share/memory/metaspace.cpp',
                        'src/hotspot/share/memory/metaspace/metaspaceContext.cpp',
                        'src/hotspot/share/memory/metaspace/chunkManager.cpp'):
            startup_text, phases = instrument_metaspace_completions(startup_text, relative, overlay)
            startup_trace.extend(dict(row, source=relative) for row in phases)
        startup_text = '#include "zero_runtime_config.h"\n' + startup_text
        replacements[relative] = compile_source(startup_unit, startup_text, name, str(startup_source))
        startup_overrides.append({'source': relative, 'generated': str(out / (name + '.cpp')),
                                  'object': str(replacements[relative]), 'originalSha256': startup_unit['sourceSha256']})
    polling_relative = 'src/hotspot/share/runtime/safepointMechanism.cpp'
    polling_unit = next(row for row in base['hotspot'] if row['source'] == polling_relative)
    polling_source = SOURCE / polling_relative
    inputs.append(verify(polling_source, polling_unit['sourceSha256']))
    polling_text = polling_source.read_text(encoding='utf-8')
    reserve_anchor = 'char* polling_page = os::reserve_memory(allocation_size);'
    commit_anchor = 'os::commit_memory_or_exit(polling_page, allocation_size, false, "Unable to commit Safepoint polling page");'
    bad_anchor = 'os::protect_memory(bad_page,  page_size, os::MEM_PROT_NONE);'
    good_anchor = 'os::protect_memory(good_page, page_size, os::MEM_PROT_READ);'
    polling_record = ('ps4jvm_zero_record_polling_pages(page_size, allocation_size, '
                      'reinterpret_cast<uintptr_t>(polling_page), @BAD@, @GOOD@);')
    polling_changes = [
        (reserve_anchor, 'ps4jvm_zero_record_polling_pages(page_size, allocation_size, 0, ENOSYS, ENOSYS);\n'
         '    ps4jvm_zero_record_vm_phase(300);\n    ' + reserve_anchor + '\n    '
         + polling_record.replace('@BAD@', 'ENOSYS').replace('@GOOD@', 'ENOSYS')
         + '\n    ps4jvm_zero_record_vm_phase(301);'),
        (commit_anchor, 'ps4jvm_zero_record_vm_phase(302);\n    ' + commit_anchor
         + '\n    ps4jvm_zero_record_vm_phase(303);'),
        (bad_anchor, 'ps4jvm_zero_record_vm_phase(304);\n'
         '    const bool zero_bad_protected = ' + bad_anchor + '\n'
         '    const int zero_bad_code = zero_bad_protected ? 0 : (errno > 0 ? errno : EIO);\n    '
         + polling_record.replace('@BAD@', 'zero_bad_code').replace('@GOOD@', 'ENOSYS')
         + '\n    ps4jvm_zero_record_vm_phase(305);'),
        (good_anchor, 'ps4jvm_zero_record_vm_phase(306);\n'
         '    const bool zero_good_protected = ' + good_anchor + '\n'
         '    const int zero_good_code = zero_good_protected ? 0 : (errno > 0 ? errno : EIO);\n    '
         + polling_record.replace('@BAD@', 'zero_bad_code').replace('@GOOD@', 'zero_good_code')
         + '\n    ps4jvm_zero_record_vm_phase(307);'),
    ]
    for anchor, replacement in polling_changes:
        if polling_text.count(anchor) != 1:
            raise ValueError('Pinned polling-page trace anchor differs: ' + anchor)
        polling_text = polling_text.replace(anchor, replacement, 1)
    polling_text = '#include "zero_runtime_config.h"\n#include <errno.h>\n' + polling_text
    replacements[polling_relative] = compile_source(polling_unit, polling_text, 'zero-safepoint-mechanism', str(polling_source))
    startup_overrides.append({'source': polling_relative, 'generated': str(out / 'zero-safepoint-mechanism.cpp'),
                              'object': str(replacements[polling_relative]), 'originalSha256': polling_unit['sourceSha256']})
    startup_trace.extend({'phase': phase, 'name': name, 'source': polling_relative,
                          'function': 'void SafepointMechanism::default_initialize()'} for phase, name in POLLING_TRACE)
    # Actual production adapters, not reference-test substitute implementations.
    adapter_objects = []
    primitive_unit = next(x for x in base['hotspot'] if x['source'] == 'native/openjdk/orbis_hotspot_primitives.cpp')
    # Orbis does not supply a usable unnamed POSIX semaphore in this process.
    # Preserve the pinned HotSpot control flow and redirect only its six calls.
    semaphore_relative = 'src/hotspot/os/posix/semaphore_posix.cpp'
    semaphore_unit = next(row for row in base['hotspot'] if row['source'] == semaphore_relative)
    semaphore_original = SOURCE / semaphore_relative
    inputs.append(verify(semaphore_original, semaphore_unit['sourceSha256']))
    semaphore_text = semaphore_original.read_text(encoding='utf-8')
    semaphore_calls = ('init', 'destroy', 'post', 'wait', 'trywait', 'timedwait')
    for call in semaphore_calls:
        anchor = 'sem_' + call + '('
        if semaphore_text.count(anchor) != 1:
            raise ValueError('Pinned semaphore call differs: ' + anchor)
        semaphore_text = semaphore_text.replace(anchor, 'ps4jvm_orbis_' + anchor, 1)
    semaphore_text = '#include "orbis_semaphore.h"\n' + semaphore_text
    semaphore_generated_obj = compile_source(semaphore_unit, semaphore_text, 'zero-posix-semaphore', str(semaphore_original))
    replacements[semaphore_relative] = semaphore_generated_obj
    semaphore_source = ROOT / 'native/openjdk/orbis_semaphore.cpp'
    semaphore_header = ROOT / 'native/openjdk/orbis_semaphore.h'
    for source in (semaphore_source, semaphore_header):
        inputs.append({'path': str(source), 'sha256': sha(source)})
    semaphore_sdk = Path(primitive_unit['command'][primitive_unit['command'].index('-isysroot') + 1])
    semaphore_headers = [{'path': str(semaphore_sdk / 'include' / relative),
                         'sha256': sha(semaphore_sdk / 'include' / relative)}
                        for relative in ('orbis/libkernel.h', 'orbis/_types/kernel.h', 'semaphore.h')]
    inputs.extend(semaphore_headers)
    semaphore_obj = compile_source(primitive_unit, semaphore_source.read_text(encoding='utf-8'),
                                   'zero-orbis-semaphore', str(semaphore_source))
    adapter_objects.append(semaphore_obj)
    primitive_unit = next(x for x in base['hotspot'] if x['source'] == 'native/openjdk/orbis_hotspot_primitives.cpp')
    for name in ('orbis_memory_audit', 'orbis_signal_context', 'orbis_zero_signals', 'orbis_zero_sigjmp'):
        source = ROOT / ('native/openjdk/' + name + '.cpp')
        inputs.append({'path': str(source), 'sha256': sha(source)})
        inputs.append({'path': str(source.with_suffix('.h')), 'sha256': sha(source.with_suffix('.h'))})
        adapter_objects.append(compile_source(primitive_unit, source.read_text(encoding='utf-8'), name, str(source)))
    native_realpath_obj = compile_source(primitive_unit, NATIVE_REALPATH, 'zero-native-realpath', 'generated native libc resolver')
    adapter_objects.append(native_realpath_obj)
    startup_trace.extend({'phase': phase, 'name': name, 'source': 'zero-native-realpath.cpp',
                          'function': 'ps4jvm_zero_native_realpath'} for phase, name in (
        (626, 'canonicalizer_backend_resolve_begin'), (627, 'canonicalizer_backend_resolve_return'),
        (628, 'canonicalizer_native_errno_unavailable_begin'), (629, 'canonicalizer_native_errno_unavailable_recorded'),
        (630, 'canonicalizer_native_realpath_begin'), (631, 'canonicalizer_native_realpath_return'),
        (632, 'canonicalizer_native_output_validated'), (633, 'canonicalizer_native_result_published')))
    asm = ROOT / 'native/openjdk/orbis_zero_sigjmp.S'
    inputs.append({'path': str(asm), 'sha256': sha(asm)})
    asm_obj = out / 'orbis_zero_sigjmp-asm.o'
    run([LLVM / 'clang.exe', '--target=x86_64-pc-freebsd12-elf', '-g', '-fPIC', '-c', asm, '-o', asm_obj], 'compile-owned-jump-assembly')
    adapter_objects.append(asm_obj)

    # Reconstruct from evidence-bound original objects and embedded replacements.
    objects = []
    for unit in base['hotspot']:
        if not unit['compiled'] or unit['source'] in ('native/libjava/orbis_io.cpp', 'native/openjdk/orbis_signal_context.cpp'):
            continue
        obj = replacements.get(unit['source'])
        if obj is None and unit['source'] == 'src/hotspot/share/runtime/os.cpp':
            previous = next(x for x in embedded['objects'] if x.get('original', '').endswith('share\\runtime\\os.cpp'))
            inputs.append(verify(previous['source'], previous['sourceSha256']))
            obj = Path(previous['object'])
            inputs.append(verify(obj, previous['objectSha256']))
        if obj is None:
            obj = Path(unit['object'])
            expected = unit.get('objectSha256') or embedded_members[obj.name]
            inputs.append(verify(obj, expected))
        objects.append(obj)
    baseline_registry = next(x for x in embedded['objects'] if x.get('source', '').endswith('orbis_builtin_java.cpp'))
    for prefix in ('source', 'header', 'object'):
        inputs.append(verify(baseline_registry[prefix], baseline_registry[prefix + 'Sha256']))
    registry_source = ROOT / 'native/openjdk/orbis_zero_builtin_java.cpp'
    inputs.append({'path': str(registry_source), 'sha256': sha(registry_source)})
    registry_headers = [{'path': str(SOURCE / relative), 'sha256': sha(SOURCE / relative)}
                        for relative in ('src/java.base/share/native/libjava/jni_util.h',
                                         'src/java.base/share/native/include/jni.h',
                                         'src/java.base/unix/native/include/jni_md.h')]
    inputs.extend(registry_headers)
    registry_obj = compile_source(primitive_unit, registry_source.read_text(encoding='utf-8'),
                                  'zero-builtin-registry', str(registry_source))
    objects.extend([registry_obj] + adapter_objects)

    def archive_objects(name, members):
        archive = out / name
        rsp = out / (name + '.rsp')
        rsp.write_text('\n'.join('"' + x.as_posix() + '"' for x in members) + '\n', encoding='utf-8')
        run([LLVM / 'llvm-ar.exe', 'rcs', archive, '@' + str(rsp)], 'archive-' + name)
        return archive

    hotspot_archive = archive_objects('libhotspot-zero-runtime.a', objects)
    canonicalizer_redirect = '#define realpath ps4jvm_zero_native_realpath\n'
    canonicalizer_obj = compile_source({'command': canonicalizer['command']['command']},
        canonicalizer_redirect + Path(canonicalizer['compiledSource']).read_text(encoding='utf-8'),
        'zero-canonicalize-md', canonicalizer['compiledSource'], suffix='.c')
    jni_util_unit = next(x for x in libjava['units'] if Path(x['source']).name == 'jni_util_md.c')
    jni_util_original = Path(jni_util_unit['compiledSource'])
    inputs.append(verify(jni_util_original, jni_util_unit['compiledSourceSha256']))
    jni_util_text = '#include "orbis_builtin_java.h"\n' + jni_util_original.read_text(encoding='utf-8')
    jni_util_text = overlay.replace_function(jni_util_text, 'void* getProcessHandle()', JNI_GET_PROCESS_HANDLE)
    jni_util_obj = compile_source({'command': jni_util_unit['command']['command']}, jni_util_text,
                                  'zero-jni-util-md', str(jni_util_original), suffix='.c')
    native_libraries = next(x for x in libjava['units'] if Path(x['source']).name == 'NativeLibraries.c')
    inputs.append(verify(native_libraries['compiledSource'], native_libraries['compiledSourceSha256']))
    native_libraries_text = Path(native_libraries['compiledSource']).read_text(encoding='utf-8')
    find_jni = overlay.extract_function(native_libraries_text, 'static void *findJniFunction(')
    if 'JVM_FindLibraryEntry(handle, jniFunctionName)' not in find_jni or 'dlsym(' in find_jni:
        raise ValueError('Pinned builtin JNI symbol route differs')
    for required_path in ('handle = isBuiltin ? procHandle : JVM_LoadLibrary(cname, throwExceptionIfFail);',
                          '(*env)->SetLongField(env, lib, handleID, ptr_to_jlong(handle));'):
        if native_libraries_text.count(required_path) != 1:
            raise ValueError('Pinned builtin JNI handle path differs')
    java_objects, excluded = [], []
    for unit in libjava['units']:
        if not unit['compiled']:
            continue
        inputs.append(verify(unit['object'], unit['objectSha256']))
        if Path(unit['source']).name == 'java_props_md.c':
            excluded.append(unit['object'])
        elif Path(unit['source']).name == 'jni_util_md.c':
            excluded.append(unit['object'])
            java_objects.append(jni_util_obj)
        elif Path(unit['source']).name == 'canonicalize_md.c':
            excluded.append(unit['object'])
            java_objects.append(canonicalizer_obj)
        else:
            java_objects.append(Path(unit['object']))
    if len(excluded) != 3:
        raise ValueError('Expected old properties, JNI process-handle and canonicalizer dependency objects to be replaced')
    java_objects += [Path(libjava['ioAdapter']['object']), Path(properties['object'])]
    java_archive = archive_objects('libjava-zero-runtime.a', java_objects)
    java_members = run([LLVM / 'llvm-ar.exe', 't', java_archive], 'audit-java-members').splitlines()
    if any('java_props_md' in member or member in ('unix-jni_util_md.o', 'unix-canonicalize_md.o') for member in java_members) or \
            'orbis_properties.o' not in java_members or 'zero-jni-util-md.o' not in java_members or 'zero-canonicalize-md.o' not in java_members:
        raise ValueError('Old native properties/JNI handle object retained or replacement absent')
    # The earlier jimage-only archive included its own inflate shim. Use the
    # actual pinned libzip ZIP_InflateFully now, without duplicate definitions.
    jimage_members = []
    for row in safe_jimage['reusedObjects']:
        inputs.append(verify(row['path'], row['sha256']))
        if Path(row['path']).name != 'zip_inflate.o':
            jimage_members.append(Path(row['path']))
    jimage_members.extend([Path(safe_jimage['object']['path']), Path(safe_jimage['nativeJni']['object'])])
    jimage_archive = archive_objects('libjimage-zero-with-libzip.a', jimage_members)
    if len(jimage_members) != 6 or 'zip_inflate.o' in run([LLVM / 'llvm-ar.exe', 't', jimage_archive], 'audit-jimage-members').splitlines():
        raise ValueError('Expected exactly six preserved jimage objects without the old ZIP shim')
    table = embedded['builtinTable']
    inputs.append(verify(table['source'], table['sourceSha256']))
    inputs.append(verify(table['object'], table['objectSha256']))
    jimage_symbols = safe_jimage['nativeJni']['symbols']
    expected_jimage_symbols = ['JNI_OnLoad_jimage', 'Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap']
    if sorted(jimage_symbols) != sorted(expected_jimage_symbols):
        raise ValueError('Unexpected jimage static JNI exports')
    zip_symbols = zip_build['jniExports'] + ['JNI_OnLoad_zip']
    if len(zip_build['jniExports']) != 27 or any(not name.startswith('Java_java_util_zip_') for name in zip_build['jniExports']):
        raise ValueError('Expected exactly 27 pinned libzip JNI bindings')
    symbols = sorted(table['symbols'] + jimage_symbols + zip_symbols)
    if len(symbols) != table['symbolCount'] + 30 or len(set(symbols)) != len(symbols):
        raise ValueError('Zero JNI table must add two jimage and 28 zip bindings')
    table_source = out / 'zero-builtin-table.cpp'
    table_text = ('#include "orbis_builtin_java.h"\n#include "jni.h"\n'
                  '#include "jdk_internal_jimage_NativeImageBuffer.h"\n'
                  'extern "C" JNIEXPORT jint JNICALL JNI_OnLoad_jimage(JavaVM*, void*);\n'
                  'extern "C" JNIEXPORT jint JNICALL JNI_OnLoad_zip(JavaVM*, void*);\n' +
                  ''.join('#include "' + Path(row['path']).name + '"\n' for row in zip_build['generatedHeaders']))
    aliases = {name: i for i, name in enumerate(table['symbols'])}
    for name, i in aliases.items():
        table_text += f'extern "C" void builtin_symbol_{i}(void) __asm__("{name}");\n'
    table_text += 'static const Ps4jvmBuiltinSymbol table[] = {\n'
    for name in symbols:
        address = ('&builtin_symbol_' + str(aliases[name])) if name in aliases else f'reinterpret_cast<Ps4jvmBuiltinFunction>(&{name})'
        table_text += f'  {{"{name}", {address}}},\n'
    table_text += ('};\nextern "C" int ps4jvm_register_compiled_java() {\n'
                   '  return ps4jvm_register_builtin_java(table, sizeof(table)/sizeof(table[0]));\n}\n')
    table_source.write_text(table_text, encoding='utf-8')
    table_obj = out / 'zero-builtin-table.o'
    table_command = list(table['compileCommand'])
    table_command[table_command.index('-c') + 1] = str(table_source)
    table_command[table_command.index('-o') + 1] = str(table_obj)
    table_command[1:1] = ['-I', str(Path(zip_build['generatedHeaders'][0]['path']).parent),
                          '-I', str(Path(safe_jimage['nativeJni']['generatedHeader']).parent),
                          '-I', str(SOURCE / 'src/java.base/share/native/include'),
                          '-I', str(SOURCE / 'src/java.base/unix/native/include')]
    run(table_command, 'compile-zero-builtin-table')
    zero_table = {'schema': 1, 'status': 'compiled', 'source': str(table_source), 'sourceSha256': sha(table_source),
                  'object': str(table_obj), 'objectSha256': sha(table_obj), 'symbolCount': len(symbols),
                  'symbols': symbols, 'addedSymbols': jimage_symbols + zip_symbols, 'zipSymbols': zip_symbols, 'compileCommand': table_command,
                  'baselineTable': {'source': table['source'], 'sourceSha256': table['sourceSha256'],
                                    'object': table['object'], 'objectSha256': table['objectSha256'],
                                    'symbolCount': table['symbolCount']},
                  'jniExecuted': False, 'javaExecuted': False, 'consoleTested': False,
                  'scope': 'Immutable addresses of all baseline libjava JNI bindings plus pinned static jimage and zip JNI bindings'}
    candidate = out / 'libjvm-zero-link-candidate.so'
    link = list(embedded['strictLink']['command'])
    for old, new in ((embedded['archive'], hotspot_archive), (embedded['libjavaArchive']['path'], java_archive),
                     (table['object'], table_obj),
                     (safe_jimage['baselineArchive']['path'], str(jimage_archive)),
                     (old_link['runtimeHostCompile']['command'][-1], runtime_obj)):
        if str(old) not in link:
            raise ValueError('Required strict-link input absent: ' + str(old))
        link[link.index(str(old))] = str(new)
    link[link.index('-o'):link.index('-o')] = [zip_build['archive']['path'], zip_build['externalZlibArchive']['path']]
    link[link.index('-o') + 1] = str(candidate)
    run(link, 'zero-runtime-strict-link')
    symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', '--extern-only', candidate], 'audit-linked-symbols')
    required = ['ps4jvm_configure_zero_runtime', 'ps4jvm_get_zero_runtime_report', 'ps4jvm_configure_properties',
                'GetJavaProperties', 'ps4jvm_zero_signal_preflight', 'ps4jvm_zero_jump_probe', 'sigsetjmp', 'siglongjmp',
                'JNI_OnLoad_jimage', 'Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap',
                'ps4jvm_register_compiled_java', 'ps4jvm_register_builtin_java', 'getProcessHandle',
                'JDK_Canonicalize', 'ps4jvm_zero_native_realpath', 'ps4jvm_zero_record_canonicalizer',
                'ps4jvm_zero_record_vm_phase', 'ps4jvm_zero_record_polling_pages']
    required.extend('ps4jvm_orbis_sem_' + call for call in semaphore_calls)
    required.extend(('JNU_NewStringPlatform', 'GetStringPlatformChars'))
    required.extend(zip_symbols)
    observed = {line.split()[-1] for line in symbols.splitlines() if line.split()}
    if not set(required).issubset(observed):
        raise ValueError('Missing linked required adapter symbols: ' + str(set(required) - observed))
    report = {'schema': 1, 'status': 'compiled_and_strict_linked', 'sourceCommit': PIN,
        'builder': {'path': str(Path(__file__).resolve()), 'sha256': sha(__file__)}, 'directory': str(out),
        'inputs': inputs, 'objects': records, 'commands': commands,
        'hotspotArchive': {'path': str(hotspot_archive), 'sha256': sha(hotspot_archive), 'members': len(objects)},
        'libjavaArchive': {'path': str(java_archive), 'sha256': sha(java_archive), 'members': java_members, 'excluded': excluded},
        'runtimeHost': {'path': str(runtime_obj), 'sha256': sha(runtime_obj)},
        'semaphoreAdapter': {
            'source': str(semaphore_source), 'sourceSha256': sha(semaphore_source),
            'header': str(semaphore_header), 'headerSha256': sha(semaphore_header),
            'object': str(semaphore_obj), 'objectSha256': sha(semaphore_obj),
            'generatedSource': str(out / 'zero-posix-semaphore.cpp'),
            'generatedSourceSha256': sha(out / 'zero-posix-semaphore.cpp'),
            'generatedObject': str(semaphore_generated_obj), 'generatedObjectSha256': sha(semaphore_generated_obj),
            'pinnedSource': str(semaphore_original), 'pinnedSourceSha256': semaphore_unit['sourceSha256'],
            'sdkHeaders': semaphore_headers, 'redirectedCalls': list(semaphore_calls),
            'pinnedControlFlowPreserved': True, 'consoleTested': False,
            'policy': 'Private HotSpot POSIX-style calls use typed native kernel semaphores; guarded handle and timeout outputs; no global SDK symbols replaced'},
        'configurationHeader': {'path': str(header), 'sha256': sha(header)},
        'jimageArchive': {'path': str(jimage_archive), 'sha256': sha(jimage_archive), 'members': len(jimage_members)}, 'jimageBuildReport': safe_jimage_input,
        'jimageZipDependency': {'baselineSafeArchive': safe_jimage['archive'], 'removedMember': 'zip_inflate.o',
                                'replacementExport': 'ZIP_InflateFully', 'replacementLibrary': zip_build['archive'],
                                'preservedMembers': [{'path': str(member), 'sha256': sha(member)} for member in jimage_members]},
        'zipArchive': zip_build['archive'], 'zipBuildReport': zip_input, 'zipZlibArchive': zip_build['externalZlibArchive'],
        'zipIntegration': {'jniBindings': 27, 'staticOnLoad': 'JNI_OnLoad_zip', 'generatedHeaders': zip_build['generatedHeaders'], 'jniExecuted': False, 'consoleTested': False, 'javaJarClasspathVerified': False,
                           'scope': 'Immutable static JNI bindings to unchanged pinned libzip; native ZIP file-loader routing and Java NIO metadata remain separate dependencies'},
        'builtinTable': zero_table,
        'classLoaderBootstrap': {
            'source': str(out / 'zero-class-loader.cpp'), 'sourceSha256': sha(out / 'zero-class-loader.cpp'),
            'object': str(loader_obj), 'objectSha256': sha(loader_obj),
            'baselineSource': str(loader_path), 'baselineSourceSha256': loader['overlay']['compiledSourceSha256'],
            'upstreamSource': str(SOURCE / loader['source']), 'upstreamSourceSha256': loader['sourceSha256'],
            'canonicalizerSource': canonicalizer['compiledSource'], 'canonicalizerSourceSha256': canonicalizer['compiledSourceSha256'],
            'canonicalizerObject': str(canonicalizer_obj), 'canonicalizerObjectSha256': sha(canonicalizer_obj),
            'canonicalizerCompiledSource': str(out / 'zero-canonicalize-md.c'),
            'canonicalizerCompiledSourceSha256': sha(out / 'zero-canonicalize-md.c'),
            'canonicalizerBaselineObject': canonicalizer['object'],
            'canonicalizerBaselineObjectSha256': canonicalizer['objectSha256'],
            'canonicalizerHeaders': canonicalizer_headers,
            'binding': 'CanonicalizeEntry = &JDK_Canonicalize; (actual pinned libjava C export)',
            'reason': 'The immutable JNI registry cannot resolve the non-JNI JDK_Canonicalize requested by the original loader',
            'jniRegistryExpanded': False, 'vmExitGuardRelaxed': False,
        },
        'canonicalizerBackend': {
            'source': str(out / 'zero-native-realpath.cpp'), 'sourceSha256': sha(out / 'zero-native-realpath.cpp'),
            'object': str(native_realpath_obj), 'objectSha256': sha(native_realpath_obj),
            'nativeModuleIdentity': 'libSceLibcInternal', 'nativeExports': ['realpath'],
            'dependencyRedirection': canonicalizer_redirect.strip(), 'pinnedCanonicalizerBodyUnchanged': True,
            'policy': 'Enumerate existing native modules; resolve exact module/export; validate canaries, ranges and actual executable mappings; guard the bounded native output; native NULL is unsupported without a verified native errno ABI',
            'nativeErrnoAvailable': False,
            'nativeErrnoAccessorCalled': False,
            'nativeBackendExecuted': False, 'consoleTested': False,
        },
        'builtinRegistry': {'source': str(registry_source), 'sourceSha256': sha(registry_source),
                            'object': str(registry_obj), 'objectSha256': sha(registry_obj),
                            'baselineRegistry': baseline_registry, 'headers': registry_headers,
                            'auxiliaryExports': ['JNU_NewStringPlatform', 'GetStringPlatformChars'],
                            'auxiliaryPolicy': 'Exactly two typed real libjava helpers after published immutable handle validation; JNI table remains unchanged'},
        'builtinHandleAdapter': {'source': str(out / 'zero-jni-util-md.c'), 'sourceSha256': sha(out / 'zero-jni-util-md.c'),
                                 'object': str(jni_util_obj), 'objectSha256': sha(jni_util_obj),
                                 'baselineSource': str(jni_util_original), 'baselineSourceSha256': jni_util_unit['compiledSourceSha256'],
                                 'baselineObject': jni_util_unit['object'], 'baselineObjectSha256': jni_util_unit['objectSha256'],
                                 'lookupRoute': 'getProcessHandle -> builtin token -> NativeLibraries.findJniFunction -> JVM_FindLibraryEntry -> os::dll_lookup -> immutable registry',
                                 'nativeLibrariesSource': native_libraries['compiledSource'],
                                 'nativeLibrariesSourceSha256': native_libraries['compiledSourceSha256'],
                                 'builtinLoadPreservesRegisteredHandle': True},
        'runtimeImage': image['runtimeImage'], 'runtimeImageBuildReport': image_input,
        'baseRuntimeImage': image.get('baseRuntimeImage', image['runtimeImage']),
        'builtinJniSymbols': zero_table['symbolCount'],
        'strictLink': commands[-2], 'candidate': {'path': str(candidate), 'sha256': sha(candidate)},
        'requiredLinkedSymbols': required, 'configurationRequiredBeforeJni': True,
        'requiredJvmOptions': ['-XX:ThreadPriorityPolicy=0', '-XX:MaxRAM=128m', '-Xmx32m', '-Xms8m',
            '-XX:CompressedClassSpaceSize=16m', '-XX:MaxMetaspaceSize=64m',
            '-XX:+UseSerialGC', '-XX:+ReduceSignalUsage', '-XX:-UseNUMA', '-XX:-UseNUMAInterleaving',
            '-XX:-UseLargePages', '-XX:-MaxFDLimit', '-XX:-PerfAllowAtExitRegistration'],
        'startupStages': ['configuration_and_priority', 'explicit_limits_and_properties', 'actual_bsd_32mib_mapping',
            'runtime_image_and_module_files', 'seven_signal_queries_and_controlled_restoration', 'owned_jump_two_cases',
            'pinned_Posix_init_2', 'pinned_PosixSignals_init', 'pinned_minimum_stack_sizes', 'JNI_OK'],
        'metadataPolicy': 'ClassLoader and os boot paths use os::stat translated through verified Orbis adapter; SDK stat is internal storage only',
        'memoryPolicy': 'Explicit diagnostic policy: MaxRAM=128MiB, Xmx=32MiB, CompressedClassSpaceSize=16MiB and MaxMetaspaceSize=64MiB; metadata caps are a configuration experiment, not a proven crash fix; native physical/available counters remain unsupported when native calls fail',
        'anonymousMappingFlag': 4096, 'imageMappingFlag': 1, 'imageMappingProtection': 'PROT_READ',
        'imageMappingChecks': ['full_file_mapping', 'mapped_image_header', 'unmap_original_full_file_length'],
        'runtimeReportSchema': 4, 'runtimeTraceHook': 'ps4jvm_zero_runtime_trace', 'upstreamSourcesModified': False,
        'vmStartupTraceHook': 'ps4jvm_zero_vm_trace', 'vmStartupTracePhases': startup_trace,
        'vmStartupOverrides': startup_overrides,
        'vmStartupTracePolicy': 'Entry/return markers around actual pinned calls; polling-page protection results recorded without changing startup control flow',
        'consoleTested': False, 'jniVmCreated': False, 'javaExecuted': False, 'orbisRuntimeCompatible': False,
        'limitations': ['Target link has not executed on a console', 'No deliberate fault recovery, alternate-stack, or FP context proof',
            'Image startup gate checks mode, exact size, fd metadata, complete read-only file mapping, mapped header and full-length unmap; installer must verify complete image SHA256',
            'Device/inode file identity is unavailable; same_files claims equality only for equal path strings',
            'RLIMIT_AS memory limit query is unavailable; explicit probe heap policies are required',
            'File-backed heap allocation is unsupported by the gated probe',
            'Bounded mapping does not guarantee later VM heap reservation or all HotSpot memory needs',
            'Existing remaining SDK APIs and JNI libraries require console runtime evidence']}
    if image.get('imageVariant') is not None:
        report['imageVariant'] = image['imageVariant']
    (out / 'build-evidence.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'directory': str(out), 'candidate': report['candidate'], 'javaExecuted': False}))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
