#!/usr/bin/env python3
"""Exercise actual generated gate bodies against dependency failure boundaries.

This executes Windows reference code, not HotSpot, native syscalls, or Java.
It also verifies actual target archive inventory and linked ELF function bytes.
"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def elf_function(path, name):
    """Read the actual ELF64 function and its section-specific relocations."""
    data = Path(path).read_bytes()
    if data[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<H', data, 18)[0] != 62:
        raise ValueError('Expected x86_64 little-endian ELF64')
    offset = struct.unpack_from('<Q', data, 40)[0]
    entry_size, count = struct.unpack_from('<HH', data, 58)
    if entry_size != 64:
        raise ValueError('Unexpected ELF section header size')
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, offset + index * entry_size) for index in range(count)]

    def string(section, position):
        start = section[4] + position
        return data[start:data.index(b'\0', start)].decode('utf-8')

    tables = {}
    definitions = []
    for index, section in enumerate(sections):
        if section[1] != 2:  # Exact ordinary symbol table, not duplicate dynsym entries.
            continue
        if section[9] != 24:
            raise ValueError('Unexpected ELF symbol size')
        symbols = []
        for position in range(section[4], section[4] + section[5], section[9]):
            symbol = struct.unpack_from('<IBBHQQ', data, position)
            symbol_name = string(sections[section[6]], symbol[0])
            symbols.append((symbol_name, symbol))
            if symbol_name == name and symbol[3] != 0:
                if symbol[1] & 15 != 2 or symbol[1] >> 4 != 1:
                    raise ValueError('Required export is not a strong global function')
                definitions.append(symbol)
        tables[index] = symbols
    if len(definitions) != 1:
        raise ValueError('Expected exactly one actual function definition: ' + name)
    symbol = definitions[0]
    owner = sections[symbol[3]]
    start = symbol[4] - owner[3]
    if start < 0 or not symbol[5] or start + symbol[5] > owner[5]:
        raise ValueError('Function bytes escape their ELF section')
    body = data[owner[4] + start:owner[4] + start + symbol[5]]
    relocations = []
    for section in sections:
        if section[1] != 4 or section[7] != symbol[3]:
            continue
        if section[9] != 24:
            raise ValueError('Unexpected ELF RELA size')
        for position in range(section[4], section[4] + section[5], section[9]):
            location, info, addend = struct.unpack_from('<QQq', data, position)
            if start <= location < start + len(body):
                kind = info & 0xffffffff
                if kind not in (2, 4):  # These pinned bytes use only PC32 and PLT32.
                    raise ValueError('Unreviewed function relocation type: ' + str(kind))
                if location - start + 4 > len(body):
                    raise ValueError('Relocation escapes actual function')
                relocations.append({'offset': location - start, 'type': kind,
                                    'symbol': tables[section[6]][info >> 32][0], 'addend': addend})
    return body, relocations


def validate_jimage_derivative(dependency, current, safe, safe_binding, zip_binding, preserved):
    if dependency['baselineSafeArchive'] != safe_binding or dependency['removedMember'] != 'zip_inflate.o' or \
            dependency['replacementExport'] != 'ZIP_InflateFully' or dependency['replacementLibrary'] != zip_binding:
        raise ValueError('Derivative jimage dependency metadata changed')
    expected = {name: digest for name, digest in safe.items() if name != 'zip_inflate.o'}
    names = {'endian.o', 'imageDecompressor.o', 'jimage.o', 'osSupport_unix.o', 'imageFile.o', 'NativeImageBuffer.o'}
    if len(safe) != 7 or 'zip_inflate.o' not in safe or set(expected) != names or current != expected:
        raise ValueError('Derivative must preserve exactly six safe objects and remove only zip_inflate.o')
    recorded = {Path(row['path']).name: row['sha256'] for row in dependency['preservedMembers']}
    if len(dependency['preservedMembers']) != 6 or recorded != expected or preserved != expected:
        raise ValueError('Actual preserved object bytes differ from original safe archive')


def validate_linked_inflate_body(actual, original, relocations):
    if len(actual) != len(original) or not relocations:
        raise ValueError('Linked inflater is not the full original function')
    actual, original = bytearray(actual), bytearray(original)
    for relocation in relocations:
        start = relocation['offset']
        actual[start:start + 4] = original[start:start + 4] = b'\0' * 4
    if actual != original:
        raise ValueError('Linked inflater bytes differ beyond legitimate link relocations')
    return hashlib.sha256(original).hexdigest()


def audit_jimage_zip_dependency(builder, report, jimage_report, out):
    dependency = report['jimageZipDependency']
    safe = jimage_report['archive']
    builder.verify(safe['path'], safe['sha256'])
    safe_members = builder.archive_member_hashes(safe['path'])
    current_members = builder.archive_member_hashes(report['jimageArchive']['path'])
    expected_objects = [row for row in jimage_report['reusedObjects'] if Path(row['path']).name != 'zip_inflate.o']
    expected_objects += [jimage_report['object'], {'path': jimage_report['nativeJni']['object'],
                                                'sha256': jimage_report['nativeJni']['objectSha256']}]
    for row in expected_objects:
        builder.verify(row['path'], row['sha256'])
    preserved = {Path(row['path']).name: builder.sha(row['path']) for row in expected_objects}
    validate_jimage_derivative(dependency, current_members, safe_members, safe, report['zipArchive'], preserved)
    if report['jimageArchive']['members'] != 6 or safe['path'] in report['strictLink']['command'] or report['zipArchive']['path'] not in report['strictLink']['command']:
        raise ValueError('Wrong actual derivative/library link selection')
    zip_report_path = Path(report['zipBuildReport']['path'])
    builder.verify(zip_report_path, report['zipBuildReport']['sha256'])
    zip_report = json.loads(zip_report_path.read_text(encoding='utf-8'))
    unit = next(row for row in zip_report['units'] if Path(row['source']['path']).name == 'zip_util.c')
    if unit['source'] != unit['compiledSource'] or unit['bodyPreserved'] is not True:
        raise ValueError('Real libzip source body was replaced')
    for row in (unit['source'], unit['object'], zip_report['archive']):
        builder.verify(row['path'], row['sha256'])
    zip_members = builder.archive_member_hashes(report['zipArchive']['path'])
    if zip_report['archive'] != report['zipArchive'] or zip_members['zip_util.o'] != unit['object']['sha256']:
        raise ValueError('Linked zip_util member differs from real compiled object')
    logs = []

    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        path = out / (name + '.log')
        path.write_text(result.stdout + result.stderr, encoding='utf-8')
        logs.append({'command': command, 'log': str(path), 'exitCode': result.returncode})
        return result.stdout

    for path, expected in ((report['candidate']['path'], 1), (report['jimageArchive']['path'], 0), (unit['object']['path'], 1)):
        output = run([LLVM / 'llvm-nm.exe', '--defined-only', '--extern-only', path], 'inflate-definitions-' + Path(path).stem)
        definitions = [line for line in output.splitlines() if line.split()[-2:] == ['T', 'ZIP_InflateFully']]
        if len(definitions) != expected:
            raise ValueError('Wrong actual ZIP_InflateFully definition count')
    original_body, relocations = elf_function(unit['object']['path'], 'ZIP_InflateFully')
    linked_body, _ = elf_function(report['candidate']['path'], 'ZIP_InflateFully')
    if not {'inflateInit2_', 'inflate', 'inflateEnd'}.issubset({row['symbol'] for row in relocations}):
        raise ValueError('Real inflater object lacks required actual zlib call relocations')
    body_digest = validate_linked_inflate_body(linked_body, original_body, relocations)
    negatives = []

    def rejected(name, function):
        try:
            function()
        except ValueError:
            negatives.append(name)
            return
        raise ValueError('Derivative provenance validator accepted tamper: ' + name)

    stub = next(row for row in jimage_report['reusedObjects'] if Path(row['path']).name == 'zip_inflate.o')
    for name, members in (('retained_old_shim', expected_objects + [stub]), ('missing_static_jni', expected_objects[:-1])):
        archive = out / ('negative-' + name + '.a')
        run([LLVM / 'llvm-ar.exe', 'rcs', archive, *[row['path'] for row in members]], 'make-negative-' + name)
        inventory = builder.archive_member_hashes(archive)
        rejected(name, lambda inventory=inventory: validate_jimage_derivative(dependency, inventory, safe_members, safe, report['zipArchive'], preserved))
    tampered = json.loads(json.dumps(dependency))
    tampered['removedMember'] = 'imageDecompressor.o'
    rejected('wrong_removed_member_report', lambda: validate_jimage_derivative(tampered, current_members, safe_members, safe, report['zipArchive'], preserved))
    tampered = json.loads(json.dumps(dependency))
    tampered['preservedMembers'][0]['sha256'] = '0' * 64
    rejected('wrong_preserved_hash_report', lambda: validate_jimage_derivative(tampered, current_members, safe_members, safe, report['zipArchive'], preserved))
    changed = bytearray(linked_body)
    changed[0] ^= 1  # A real unrelocated opcode cannot be accepted as a link fixup.
    rejected('changed_linked_function_opcode', lambda: validate_linked_inflate_body(changed, original_body, relocations))
    builder.verify(safe['path'], safe['sha256'])
    return {'baselineSafeArchive': safe, 'derivativeArchive': report['jimageArchive'],
            'preservedMembers': expected_objects, 'preservedObjectCount': 6, 'removedOnlyOldZipShim': True,
            'originalSafeArchiveUnchanged': True, 'realZipUtilObject': unit['object'], 'realZipUtilSource': unit['source'],
            'candidateZipInflateDefinitions': 1, 'derivativeZipInflateDefinitions': 0,
            'linkedPinnedFunctionBytesVerified': True, 'functionBytes': len(original_body),
            'linkRelocationsMasked': relocations, 'maskedFunctionSha256': body_digest,
            'requiredZlibCallRelocationsVerified': True, 'negativeCasesPassed': negatives,
            'commands': logs, 'scope': 'Archive inventory and actual ELF machine-code provenance; no target function execution'}


PRELUDE = r'''
#include "zero_runtime_config.h"
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define JNI_ERR -1
#define JNI_OK 0
#define DEBUG_ONLY(x)
enum { Flag_MaxRAM_enum, Flag_MaxHeapSize_enum, Flag_CompressedClassSpaceSize_enum, Flag_MaxMetaspaceSize_enum };
#define FLAG_MEMBER_ENUM(name) Flag_##name##_enum
bool explicit_ram, explicit_heap, explicit_class_space, explicit_metaspace;
class JVMFlag { public: static bool is_cmdline(int flag) {
    switch (flag) {
        case Flag_MaxRAM_enum: return explicit_ram;
        case Flag_MaxHeapSize_enum: return explicit_heap;
        case Flag_CompressedClassSpaceSize_enum: return explicit_class_space;
        case Flag_MaxMetaspaceSize_enum: return explicit_metaspace;
        default: return false;
    }
} };
uint64_t MaxRAM, MaxHeapSize, InitialHeapSize, CompressedClassSpaceSize, MaxMetaspaceSize;
int ThreadPriorityPolicy;
bool UseSerialGC, ReduceSignalUsage, UseNUMA, UseNUMAInterleaving, UseLargePages, MaxFDLimit, PerfAllowAtExitRegistration;
const char* AllocateHeapAt;
bool initialization_started;
struct { int phase, memory_code, runtime_image_code; } startup_state;
Ps4jvmZeroRuntimeReport zero_state;
const uint64_t probe_heap_bytes = 32ULL * 1024 * 1024;
const uint64_t max_ram_policy_bytes = 128ULL * 1024 * 1024;
const uint64_t class_space_policy_bytes = 16ULL * 1024 * 1024;
const uint64_t max_metaspace_policy_bytes = 64ULL * 1024 * 1024;
char runtime_home[4096], runtime_module_path[4096], runtime_temporary_path[4096];
int image_error, module_error, configure_properties_error, paths_error, report_properties_error;
int mapping_error, signal_error, jump_error, posix_signal_error, stack_error;
unsigned mutation, visits[10], step_count;
unsigned trace_count, trace_stages[10];
extern "C" void ps4jvm_zero_runtime_trace(unsigned stage) { trace_stages[trace_count++] = stage; }
uint64_t observed_module_bytes;
bool property_configured, property_canaries;
void warning(const char*, ...) { }
bool absolute_path_fits(const char* path) { return path && path[0] == '/' && strlen(path) < 4096; }
int validate_image(const char*, uint64_t expected, uint64_t* observed) {
    *observed = expected;
    return expected == 22044261 ? image_error : EPROTO;
}
int regular_file(const char*, uint64_t* observed) { *observed = observed_module_bytes; return module_error; }
extern "C" int ps4jvm_configure_properties(const Ps4jvmPropertiesConfig*) { return configure_properties_error; }
int ps4jvm_set_runtime_paths(const char* home, const char* module, const char* temporary) {
    if (paths_error) return paths_error;
    strcpy(runtime_home, home); strcpy(runtime_module_path, module); strcpy(runtime_temporary_path, temporary);
    return 0;
}
extern "C" int ps4jvm_get_properties_report(Ps4jvmPropertiesReport* report) {
    *report = {}; report->configured = property_configured; report->canaries_intact = property_canaries;
    return report_properties_error;
}
void visited(unsigned stage) { visits[step_count++] = stage; }
extern "C" int ps4jvm_audit_bounded_mapping(size_t bytes, Ps4jvmBoundedMappingAudit* report) {
    visited(3); *report = {}; report->schema = 1; report->requested_bytes = bytes;
    Ps4jvmMappingAuditCase& bsd = report->bsd_flags;
    bsd.anonymous_flag = 0x1000; bsd.reserved_bytes = bsd.written_bytes = bsd.verified_bytes = bsd.reset_verified_bytes = bytes;
    bsd.readback_passed = bsd.reset_zero_passed = bsd.released = 1;
    if (mutation == 1) bsd.verified_bytes -= 1;
    if (mutation == 2) bsd.released = 0;
    if (mutation == 3) bsd.anonymous_flag = 0x20;
    if (mutation == 4) bsd.reset_zero_passed = 0;
    return mapping_error;
}
extern "C" int ps4jvm_zero_signal_preflight(Ps4jvmZeroSignalReport* report) {
    visited(5); *report = {}; report->queried_signals = PS4JVM_ZERO_SIGNAL_COUNT;
    report->canaries_intact = report->action_readback_matches = report->mask_readback_matches = 1; report->delivered = 1;
    if (mutation == 5) report->queried_signals -= 1;
    if (mutation == 6) report->handler_retained = 1;
    if (mutation == 7) report->canaries_intact = 0;
    if (mutation == 8) report->restore_mask_code = EIO;
    return signal_error;
}
extern "C" int ps4jvm_zero_jump_probe(Ps4jvmZeroJumpReport* report) {
    visited(6); *report = {}; report->cases_completed = 2; report->canaries_intact = report->mask_restored = 1;
    if (mutation == 9) report->cases_completed = 1;
    if (mutation == 10) report->mask_restored = 0;
    if (mutation == 11) report->pair_mask_error = EIO;
    if (mutation == 12) report->cleanup_code = EIO;
    return jump_error;
}
class PosixSignals { public: static int init() { visited(8); return posix_signal_error; } };
class os { public:
    class Posix { public:
        static void init_2() { visited(7); }
        static int set_minimum_stack_sizes() { visited(9); return stack_error; }
    };
    static int init_2();
};
'''


CASES = r'''
void reset() {
    zero_state = {}; zero_state.schema = 1; zero_state.configured = 1; zero_state.configured_image_bytes = 22044261;
    startup_state = {}; initialization_started = false;
    explicit_ram = explicit_heap = true; MaxRAM = max_ram_policy_bytes; MaxHeapSize = probe_heap_bytes; InitialHeapSize = 8ULL * 1024 * 1024;
    explicit_class_space = explicit_metaspace = true;
    CompressedClassSpaceSize = class_space_policy_bytes; MaxMetaspaceSize = max_metaspace_policy_bytes;
    ThreadPriorityPolicy = 0; UseSerialGC = ReduceSignalUsage = true;
    UseNUMA = UseNUMAInterleaving = UseLargePages = MaxFDLimit = PerfAllowAtExitRegistration = false;
    AllocateHeapAt = NULL;
    image_error = module_error = configure_properties_error = paths_error = report_properties_error = 0;
    mapping_error = signal_error = jump_error = posix_signal_error = stack_error = 0;
    property_configured = property_canaries = true;
    mutation = step_count = trace_count = 0; memset(visits, 0, sizeof(visits)); observed_module_bytes = 4096;
    strcpy(runtime_home, "/data/ps4java/runtime"); strcpy(runtime_module_path, "/app0/eboot.bin"); strcpy(runtime_temporary_path, "/data/ps4java/tmp");
}
int main() {
    unsigned cases = 0;
    reset(); assert(os::init_2() == JNI_OK && zero_state.stage == 10 && step_count == 6);
    const unsigned order[6] = {3, 5, 6, 7, 8, 9}; assert(memcmp(visits, order, sizeof(order)) == 0); ++cases;
    assert(trace_count == 10); for (unsigned i = 0; i < trace_count; ++i) assert(trace_stages[i] == i + 1); ++cases;
    reset(); zero_state.configured = 0; assert(os::init_2() == JNI_ERR && step_count == 0); ++cases;
    reset(); ThreadPriorityPolicy = 1; assert(os::init_2() == JNI_ERR && zero_state.priority_code == EINVAL && step_count == 0); ++cases;
    reset(); explicit_ram = false; assert(os::init_2() == JNI_ERR && zero_state.limits_code == EINVAL && step_count == 0); ++cases;
    reset(); explicit_heap = false; assert(os::init_2() == JNI_ERR && zero_state.limits_code == EINVAL && step_count == 0); ++cases;
    reset(); explicit_class_space = false; assert(os::init_2() == JNI_ERR && zero_state.stage == 2 && zero_state.limits_code == EINVAL && step_count == 0); ++cases;
    reset(); explicit_metaspace = false; assert(os::init_2() == JNI_ERR && zero_state.stage == 2 && zero_state.limits_code == EINVAL && step_count == 0); ++cases;
    reset(); CompressedClassSpaceSize *= 2; assert(os::init_2() == JNI_ERR && zero_state.stage == 2 && zero_state.limits_code == EINVAL && step_count == 0); ++cases;
    reset(); CompressedClassSpaceSize /= 2; assert(os::init_2() == JNI_ERR && zero_state.stage == 2 && zero_state.limits_code == EINVAL && step_count == 0); ++cases;
    reset(); MaxMetaspaceSize *= 2; assert(os::init_2() == JNI_ERR && zero_state.stage == 2 && zero_state.limits_code == EINVAL && step_count == 0); ++cases;
    reset(); MaxMetaspaceSize /= 2; assert(os::init_2() == JNI_ERR && zero_state.stage == 2 && zero_state.limits_code == EINVAL && step_count == 0); ++cases;
    reset(); MaxRAM *= 2; assert(os::init_2() == JNI_ERR && step_count == 0); ++cases;
    reset(); MaxHeapSize *= 2; assert(os::init_2() == JNI_ERR && step_count == 0); ++cases;
    reset(); InitialHeapSize = probe_heap_bytes + 1; assert(os::init_2() == JNI_ERR && step_count == 0); ++cases;
    reset(); AllocateHeapAt = "/data/heap"; assert(os::init_2() == JNI_ERR && step_count == 0); ++cases;
    reset(); property_canaries = false; assert(os::init_2() == JNI_ERR && zero_state.properties_code == EPROTO && step_count == 0); ++cases;
    reset(); mapping_error = ENOMEM; assert(os::init_2() == JNI_ERR && step_count == 1); ++cases;
    for (unsigned m = 1; m <= 12; ++m) {
        reset(); mutation = m; assert(os::init_2() == JNI_ERR && zero_state.stage == (m <= 4 ? 3 : m <= 8 ? 5 : 6)); ++cases;
    }
    reset(); image_error = ENOENT; assert(os::init_2() == JNI_ERR && zero_state.image_code == ENOENT && step_count == 1); ++cases;
    reset(); observed_module_bytes = 0; assert(os::init_2() == JNI_ERR && zero_state.module_code == EPROTO && step_count == 1); ++cases;
    reset(); signal_error = ENOSYS; assert(os::init_2() == JNI_ERR && step_count == 2); ++cases;
    reset(); jump_error = EIO; assert(os::init_2() == JNI_ERR && step_count == 3); ++cases;
    reset(); posix_signal_error = JNI_ERR; assert(os::init_2() == JNI_ERR && zero_state.stage == 8 && step_count == 5); ++cases;
    reset(); stack_error = JNI_ERR; assert(os::init_2() == JNI_ERR && zero_state.stage == 9 && step_count == 6); ++cases;
    Ps4jvmPropertiesConfig config = {"/data/ps4java/runtime", "/data/ps4java/tmp", "/data/profile", "PS4 Java Test", "en", ""};
    reset(); assert(ps4jvm_configure_zero_runtime(&config, "/app0/eboot.bin", 22044261) == 0 && zero_state.configured &&
                    zero_state.schema == 4 && !zero_state.vm_phase && zero_state.polling_bad_protect_code == ENOSYS &&
                    zero_state.polling_good_protect_code == ENOSYS && zero_state.canonicalizer_resolve_code == ENOSYS &&
                    zero_state.canonicalizer_module_id == -1 && !zero_state.canonicalizer_native_calls); ++cases;
    reset(); assert(ps4jvm_configure_zero_runtime(NULL, "/app0/eboot.bin", 22044261) == EINVAL && !zero_state.configured); ++cases;
    reset(); assert(ps4jvm_configure_zero_runtime(&config, "relative", 22044261) == EINVAL && !zero_state.configured); ++cases;
    reset(); assert(ps4jvm_configure_zero_runtime(&config, "/app0/eboot.bin", 22044260) == EPROTO && !zero_state.configured); ++cases;
    reset(); observed_module_bytes = 0; assert(ps4jvm_configure_zero_runtime(&config, "/app0/eboot.bin", 22044261) == EPROTO && !zero_state.configured); ++cases;
    reset(); configure_properties_error = ENOTDIR; assert(ps4jvm_configure_zero_runtime(&config, "/app0/eboot.bin", 22044261) == ENOTDIR && !zero_state.configured); ++cases;
    reset(); paths_error = EBUSY; assert(ps4jvm_configure_zero_runtime(&config, "/app0/eboot.bin", 22044261) == EBUSY && !zero_state.configured); ++cases;
    reset(); initialization_started = true; assert(ps4jvm_configure_zero_runtime(&config, "/app0/eboot.bin", 22044261) == EBUSY); ++cases;
    printf("{\"passed\":%u,\"nativeSyscallsExecuted\":false,\"javaExecuted\":false}\n", cases);
    return 0;
}
'''


IMAGE_PRELUDE = r'''
#include "zero_runtime_config.h"
#include "orbis_io.h"
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
typedef intptr_t ssize_t;
#define O_RDONLY 0
#define PROT_READ 1
#define MAP_FAILED ((void*)-1)
Ps4jvmZeroRuntimeReport zero_state;
const uint64_t pinned_image_bytes = 22044261;
int stat_error, fstat_error, open_error, read_error, map_error, unmap_error, close_error;
unsigned read_calls, map_calls, unmap_calls, close_calls, bad_metadata, interrupted_read;
uint64_t actual_bytes;
unsigned char contents[8], mapped_contents[8];
extern "C" int ps4jvm_io_stat(const char*, Ps4jvmIoStat* metadata) {
    if (stat_error) { errno = stat_error; return -1; }
    *metadata = {}; metadata->st_mode = bad_metadata ? 0040000 : 0100000; metadata->st_size = actual_bytes;
    return 0;
}
extern "C" int ps4jvm_io_fstat(int, Ps4jvmIoStat* metadata) {
    if (fstat_error) { errno = fstat_error; return -1; }
    *metadata = {}; metadata->st_mode = 0100000; metadata->st_size = actual_bytes; return 0;
}
int open(const char*, int flags) { assert(flags == O_RDONLY); errno = open_error; return open_error ? -1 : 11; }
ssize_t read(int fd, void* buffer, size_t bytes) {
    assert(fd == 11); ++read_calls;
    if (interrupted_read && read_calls == 1) { errno = EINTR; return -1; }
    if (read_error) { errno = read_error; return -1; }
    memcpy(buffer, contents, bytes); return bytes;
}
void* mmap(void* destination, size_t bytes, int protection, int flags, int fd, int64_t offset) {
    ++map_calls; assert(!destination && bytes == actual_bytes && protection == PROT_READ && flags == 1 && fd == 11 && offset == 0);
    errno = map_error; return map_error ? MAP_FAILED : mapped_contents;
}
int munmap(void* mapped, size_t bytes) {
    ++unmap_calls; assert(mapped == mapped_contents && bytes == actual_bytes);
    errno = unmap_error; return unmap_error ? -1 : 0;
}
int close(int fd) { assert(fd == 11); ++close_calls; errno = close_error; return close_error ? -1 : 0; }
'''


IMAGE_CASES = r'''
void reset() {
    zero_state = {}; stat_error = fstat_error = open_error = read_error = map_error = unmap_error = close_error = 0;
    read_calls = map_calls = unmap_calls = close_calls = bad_metadata = interrupted_read = 0;
    actual_bytes = pinned_image_bytes;
    const unsigned char header[8] = {0xda, 0xda, 0xfe, 0xca, 0, 0, 1, 0};
    memcpy(contents, header, 8); memcpy(mapped_contents, header, 8);
}
int main() {
    unsigned cases = 0; uint64_t observed = 0;
    reset(); assert(!validate_image("/runtime", pinned_image_bytes, &observed));
    assert(observed == actual_bytes && zero_state.image_mapped_bytes == actual_bytes && map_calls == 1 && unmap_calls == 1 && close_calls == 1); ++cases;
    reset(); map_error = EACCES; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EACCES);
    assert(zero_state.image_map_code == EACCES && !zero_state.image_mapped_bytes && !unmap_calls && close_calls == 1); ++cases;
    reset(); unmap_error = EIO; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EIO);
    assert(zero_state.image_unmap_code == EIO && zero_state.image_mapped_bytes == actual_bytes && unmap_calls == 1 && close_calls == 1); ++cases;
    reset(); mapped_contents[0] = 0; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EPROTO);
    assert(map_calls == 1 && unmap_calls == 1 && close_calls == 1); ++cases;
    reset(); close_error = EBADF; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EBADF && unmap_calls == 1); ++cases;
    reset(); map_error = EACCES; close_error = EBADF; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EACCES); ++cases;
    reset(); contents[0] = 0; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EPROTO && !map_calls && close_calls == 1); ++cases;
    reset(); read_error = EIO; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EIO && !map_calls && close_calls == 1); ++cases;
    reset(); fstat_error = EBADF; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EBADF && !map_calls && close_calls == 1); ++cases;
    reset(); open_error = EACCES; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EACCES && !close_calls && !map_calls); ++cases;
    reset(); stat_error = ENOENT; assert(validate_image("/runtime", pinned_image_bytes, &observed) == ENOENT && !close_calls && !map_calls); ++cases;
    reset(); bad_metadata = 1; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EINVAL && !map_calls); ++cases;
    reset(); --actual_bytes; assert(validate_image("/runtime", pinned_image_bytes, &observed) == EPROTO && !map_calls); ++cases;
    reset(); interrupted_read = 1; assert(!validate_image("/runtime", pinned_image_bytes, &observed) && read_calls == 2 && unmap_calls == 1); ++cases;
    reset(); zero_state.image_map_code = EIO; zero_state.image_unmap_code = EIO; zero_state.image_mapped_bytes = 1;
    assert(!validate_image("/runtime", pinned_image_bytes, &observed) && !zero_state.image_map_code && !zero_state.image_unmap_code && zero_state.image_mapped_bytes == actual_bytes); ++cases;
    printf("{\"passed\":%u,\"nativeSyscallsExecuted\":false,\"javaExecuted\":false}\n", cases);
    return 0;
}
'''


def main():
    builder = load_module('zero_builder', ROOT / 'native/openjdk/build-zero-runtime.py')
    overlay = load_module('zero_extract', ROOT / 'native/openjdk/prepare-source.py')
    report_path = ROOT / 'artifacts/openjdk-zero-runtime-build.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    receipt_checks = []
    for field in ('builder', 'hotspotArchive', 'libjavaArchive', 'jimageArchive', 'runtimeHost', 'configurationHeader', 'runtimeImage', 'candidate'):
        item = report[field]
        builder.verify(item['path'], item['sha256'])
        receipt_checks.append(field + '_hash')
    for item in report['inputs']:
        builder.verify(item['path'], item['sha256'])
    receipt_checks.append('all_recorded_input_hashes')
    for field in ('builtinTable', 'builtinRegistry', 'builtinHandleAdapter'):
        for prefix in ('source', 'object'):
            builder.verify(report[field][prefix], report[field][prefix + 'Sha256'])
        receipt_checks.append(field + '_hashes')
    java_members = builder.archive_member_hashes(report['libjavaArchive']['path'])
    assert not any('java_props_md' in name for name in java_members)
    assert 'unix-jni_util_md.o' not in java_members and 'zero-jni-util-md.o' in java_members
    assert java_members['orbis_properties.o'] == builder.sha(ROOT / 'build/libjava-properties/orbis_properties.o')
    receipt_checks.append('one_actual_properties_replacement')
    assert all(not report[key] for key in ('consoleTested', 'jniVmCreated', 'javaExecuted', 'orbisRuntimeCompatible'))
    receipt_checks.append('no_runtime_capability_promotion')
    jimage_report = json.loads(Path(report['jimageBuildReport']['path']).read_text(encoding='utf-8'))
    builder.verify(jimage_report['baselineArchive']['path'], jimage_report['baselineArchive']['sha256'])
    builder.verify(jimage_report['overlay']['path'], jimage_report['overlay']['sha256'])
    assert report['jimageArchive']['path'] in report['strictLink']['command']
    assert jimage_report['baselineArchive']['path'] not in report['strictLink']['command']
    jimage_text = Path(jimage_report['overlay']['path']).read_text(encoding='utf-8')
    assert jimage_text.index('if (_index_data == NULL) {') < jimage_text.index('assert(_index_data && "image file not memory mapped")')
    receipt_checks.append('separate_safe_jimage_selected_and_baseline_preserved')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = Path('D:/PS4-Java-Builds/zero-runtime/reference-' + stamp)
    out.mkdir(parents=True, exist_ok=False)
    jimage_zip = audit_jimage_zip_dependency(builder, report, jimage_report, out)
    receipt_checks.append('actual_jimage_derivative_preserved_and_real_libzip_inflater')
    bounded = overlay.extract_function(builder.GATE_HELPERS, 'bool bounded_mapping_passed(')
    enter_stage = overlay.extract_function(builder.GATE_HELPERS, 'void enter_zero_stage(')
    configure = overlay.extract_function(builder.GATE_HELPERS, 'extern "C" int ps4jvm_configure_zero_runtime(')
    image_bytes = report['runtimeImage']['bytes']
    def selected_image_fixture(text):
        return text.replace('22044261', str(image_bytes)).replace('22044260', str(image_bytes - 1))
    text = selected_image_fixture(PRELUDE) + '\n' + enter_stage + '\n' + bounded + '\n' + configure + '\nint os::init_2() {\n' + builder.INIT_2 + '\n}\n' + selected_image_fixture(CASES)
    source = out / 'gate-reference.cpp'
    source.write_text(text, encoding='utf-8')
    executable = out / 'gate-reference.exe'
    command = [str(LLVM / 'clang++.exe'), '-std=c++17', '-O2', '-I', str(Path(report['configurationHeader']['path']).parent),
               '-I', str(ROOT / 'native/openjdk'), '-I', str(ROOT / 'native/libjava'), str(source), '-o', str(executable)]
    compiled = subprocess.run(command, capture_output=True, text=True)
    (out / 'compile.log').write_text(compiled.stdout + compiled.stderr, encoding='utf-8')
    if compiled.returncode:
        raise RuntimeError('Reference compile failed: ' + str(out / 'compile.log'))
    result = subprocess.run([str(executable)], capture_output=True, text=True, check=True)
    (out / 'run.log').write_text(result.stdout + result.stderr, encoding='utf-8')
    passed = json.loads(result.stdout.strip())
    image_helpers = '\n'.join(overlay.extract_function(builder.GATE_HELPERS, signature)
                              for signature in ('int native_error(', 'int regular_file(', 'int validate_image('))
    image_source = out / 'image-map-reference.cpp'
    image_source.write_text(selected_image_fixture(IMAGE_PRELUDE) + '\n' + image_helpers + '\n' + IMAGE_CASES, encoding='utf-8')
    image_executable = out / 'image-map-reference.exe'
    image_command = list(command)
    image_command[image_command.index(str(source))] = str(image_source)
    image_command[image_command.index('-o') + 1] = str(image_executable)
    image_compiled = subprocess.run(image_command, capture_output=True, text=True)
    (out / 'image-compile.log').write_text(image_compiled.stdout + image_compiled.stderr, encoding='utf-8')
    if image_compiled.returncode:
        raise RuntimeError('Image mapping reference compile failed: ' + str(out / 'image-compile.log'))
    image_result = subprocess.run([str(image_executable)], capture_output=True, text=True, check=True)
    (out / 'image-run.log').write_text(image_result.stdout + image_result.stderr, encoding='utf-8')
    image_passed = json.loads(image_result.stdout.strip())['passed']
    evidence = {'schema': 1, 'status': 'passed', 'scope': 'Windows boundary tests of exact generated gate bodies; native dependencies are injected',
        'receiptChecks': receipt_checks, 'boundaryCasesPassed': passed['passed'], 'sourceCommit': builder.PIN,
        'buildReport': {'path': str(report_path), 'sha256': builder.sha(report_path)},
        'testScript': {'path': str(Path(__file__).resolve()), 'sha256': builder.sha(__file__)},
        'jimageZipDependencyProof': jimage_zip,
        'source': {'path': str(source), 'sha256': builder.sha(source)}, 'compileCommand': command,
        'compileLog': str(out / 'compile.log'), 'runLog': str(out / 'run.log'),
        'imageMappingBoundaryCasesPassed': image_passed,
        'imageMappingReference': {'path': str(image_source), 'sha256': builder.sha(image_source)},
        'imageMappingCompileCommand': image_command, 'imageMappingRunLog': str(out / 'image-run.log'),
        'consoleTested': False, 'nativeSyscallsExecuted': False, 'jniVmCreated': False, 'javaExecuted': False}
    (ROOT / 'artifacts/openjdk-zero-runtime-reference.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'receiptChecks': len(receipt_checks), 'boundaryCasesPassed': passed['passed'],
                      'imageMappingBoundaryCasesPassed': image_passed,
                      'jimageDerivativeNegativeCasesPassed': len(jimage_zip['negativeCasesPassed'])}))


if __name__ == '__main__':
    main()
