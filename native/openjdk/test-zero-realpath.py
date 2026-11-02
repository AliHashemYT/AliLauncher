#!/usr/bin/env python3
"""Exercise the exact generated native canonicalizer adapter on the Windows PC.

The kernel and native-libc boundaries are injected. These tests provide no
console syscall, JNI, VM startup, or Java-execution evidence.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / 'artifacts/openjdk-zero-runtime-build.json'


def load_builder():
    spec = importlib.util.spec_from_file_location('zero_realpath_builder', ROOT / 'native/openjdk/build-zero-runtime.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    return builder


def extract_function(source, signature):
    start = source.index(signature)
    opening = source.index('{', start)
    depth = 1
    position = opening + 1
    while depth:
        depth += (source[position] == '{') - (source[position] == '}')
        position += 1
    return source[start:position]


FIXTURE = r'''
#include "zero_runtime_config.h"
#include <orbis/libkernel.h>
#include <algorithm>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <functional>
#include <string>
#include <vector>
static const char* active_case = "initialization";
#define CHECK(test) do { if (!(test)) { fprintf(stderr, "%s line %u: %s\n", active_case, __LINE__, #test); abort(); } } while (0)
struct RecorderState {
    int canonicalizer_resolve_code, canonicalizer_module_id, canonicalizer_native_errno, canonicalizer_adapter_code;
    uint64_t canonicalizer_backend_address;
    unsigned canonicalizer_native_calls, canonicalizer_native_returned, canonicalizer_native_succeeded;
};
static RecorderState zero_state;
@RECORDER@
static std::vector<unsigned> phases;
extern "C" void ps4jvm_zero_record_vm_phase(unsigned phase) { phases.push_back(phase); }
extern "C" char* ps4jvm_zero_native_realpath(const char*, char*);

enum class List { normal, empty, oversized, untouched_count, duplicate_id, invalid_id,
                  canary_before, canary_after, count_before, count_after, native_error,
                  generic_error, positive_error, unrelated_then_native, duplicate_native,
                  native_then_malformed, maximum_last };
enum class Info { normal, wrong_name, prefix_name, suffix_name, untouched, zero_size,
                  wrong_size, unterminated, canary_before, canary_after, native_error,
                  count_zero, count_five, overlapping, low_address, zero_bytes,
                  overflowing, invalid_prot, no_execute, two_segments, four_segments };
enum class Export { normal, missing, untouched, low, outside, before, after, native_error, at_end };
enum class Mapping { normal, native_error, generic_error, untouched, before, after,
                     padding, low_start, start_after, reversed, empty, short_range,
                     invalid_prot, missing_execute, exact_mismatch, read_only, exact_endpoint };
enum class Native { success, max_success, null_enoent, null_eio, null_enosys,
                    null_zero, null_negative, null_256, null_encoded_error,
                    wrong_pointer, relative, empty, unterminated, untouched,
                    canary_before, canary_after, success_errno, throws };
struct Scenario {
    List list = List::normal;
    Info info = Info::normal;
    Export path = Export::normal;
    Mapping path_mapping = Mapping::normal;
    Native native = Native::success;
} scenario;
static unsigned lists, infos, exports, queries, native_calls;
static int native_errno_value;
static std::string native_seen_path;
static std::vector<int> export_ids;
static uintptr_t text_start, text_end;
static const uint32_t orbis_error = 0x80020000U;
static void corrupt(void* pointer, ptrdiff_t offset) {
    unsigned char* target = reinterpret_cast<unsigned char*>(reinterpret_cast<uintptr_t>(pointer) + offset);
    unsigned char value; memcpy(&value, target, 1); value ^= 1; memcpy(target, &value, 1);
}
static char* injected_realpath(const char* path, char* out) {
    ++native_calls;
    native_seen_path = path;
    CHECK(native_errno_value == 123);
    switch (scenario.native) {
    case Native::throws: throw 1;
    case Native::max_success: memset(out, 'x', 4095); out[0] = '/'; out[4095] = 0; return out;
    case Native::null_enoent: native_errno_value = ENOENT; return nullptr;
    case Native::null_eio: native_errno_value = EIO; return nullptr;
    case Native::null_enosys: native_errno_value = ENOSYS; return nullptr;
    case Native::null_zero: native_errno_value = 0; return nullptr;
    case Native::null_negative: native_errno_value = -1; return nullptr;
    case Native::null_256: native_errno_value = 256; return nullptr;
    case Native::null_encoded_error: native_errno_value = static_cast<int>(orbis_error | ENOENT); return nullptr;
    case Native::wrong_pointer: strcpy(out, "/app0/runtime/lib/modules"); return out + 1;
    case Native::relative: strcpy(out, "app0/runtime/lib/modules"); return out;
    case Native::empty: out[0] = 0; return out;
    case Native::unterminated: memset(out, '/', 4096); return out;
    case Native::untouched: return out;
    case Native::canary_before: corrupt(out, -1); strcpy(out, "/app0/runtime/lib/modules"); return out;
    case Native::canary_after: corrupt(out, 4096); strcpy(out, "/app0/runtime/lib/modules"); return out;
    case Native::success_errno: native_errno_value = 77; break;
    default: break;
    }
    strcpy(out, "/app0/runtime/lib/modules"); return out;
}
extern "C" int32_t sceKernelGetModuleList(OrbisKernelModule* array, size_t capacity, size_t* count) {
    ++lists; CHECK(capacity == 256);
    if (scenario.list == List::native_error) return static_cast<int>(orbis_error | ENOENT);
    if (scenario.list == List::generic_error) return -123;
    if (scenario.list == List::positive_error) return EACCES;
    if (scenario.list == List::untouched_count) return 0;
    *count = 1; array[0] = 42;
    switch (scenario.list) {
    case List::empty: *count = 0; break;
    case List::oversized: *count = 257; break;
    case List::duplicate_id: *count = 2; array[1] = 42; break;
    case List::invalid_id: array[0] = UINT32_MAX; break;
    case List::canary_before: corrupt(array, -1); break;
    case List::canary_after: corrupt(array, 256 * sizeof(*array)); break;
    case List::count_before: corrupt(count, -1); break;
    case List::count_after: corrupt(count, sizeof(*count)); break;
    case List::unrelated_then_native: *count = 2; array[0] = 41; array[1] = 42; break;
    case List::duplicate_native: case List::native_then_malformed: *count = 2; array[1] = 43; break;
    case List::maximum_last:
        *count = 256;
        for (size_t i = 0; i < 255; ++i) array[i] = static_cast<OrbisKernelModule>(1000 + i);
        array[255] = 42; break;
    default: break;
    }
    return 0;
}
extern "C" int32_t sceKernelGetModuleInfo(OrbisKernelModule id, OrbisKernelModuleInfo* out) {
    ++infos; CHECK(out->size == sizeof(*out));
    if (scenario.info == Info::native_error) return static_cast<int>(orbis_error | EACCES);
    if (scenario.info == Info::untouched) return 0;
    memset(out, 0, sizeof(*out)); out->size = sizeof(*out);
    strcpy(out->name, id == 41 || (scenario.list == List::maximum_last && id != 42)
        ? "libSceLibcInternalWrapper" : "libSceLibcInternal");
    out->segmentCount = 1;
    out->segmentInfo[0] = {reinterpret_cast<void*>(text_start), static_cast<uint32_t>(text_end - text_start), 5};
    if (scenario.list == List::native_then_malformed && id == 43) { out->size = 1; return 0; }
    switch (scenario.info) {
    case Info::wrong_name: strcpy(out->name, "libSceLibc"); break;
    case Info::prefix_name: strcpy(out->name, "xlibSceLibcInternal"); break;
    case Info::suffix_name: strcpy(out->name, "libSceLibcInternal.sprx"); break;
    case Info::zero_size: out->size = 0; break;
    case Info::wrong_size: out->size = sizeof(*out) - 1; break;
    case Info::unterminated: memset(out->name, 'x', sizeof(out->name)); break;
    case Info::canary_before: corrupt(out, -1); break;
    case Info::canary_after: corrupt(out, sizeof(*out)); break;
    case Info::count_zero: out->segmentCount = 0; break;
    case Info::count_five: out->segmentCount = 5; break;
    case Info::overlapping: out->segmentCount = 2; out->segmentInfo[1] = out->segmentInfo[0]; break;
    case Info::low_address: out->segmentInfo[0].address = reinterpret_cast<void*>(1); break;
    case Info::zero_bytes: out->segmentInfo[0].size = 0; break;
    case Info::overflowing: out->segmentInfo[0] = {reinterpret_cast<void*>(UINTPTR_MAX - 8), 16, 5}; break;
    case Info::invalid_prot: out->segmentInfo[0].prot = 13; break;
    case Info::no_execute: out->segmentInfo[0].prot = 3; break;
    case Info::two_segments: out->segmentCount = 2; out->segmentInfo[1] = {reinterpret_cast<void*>(0x10000), 4096, 3}; break;
    case Info::four_segments:
        out->segmentCount = 4;
        for (uint32_t i = 1; i < 4; ++i)
            out->segmentInfo[i] = {reinterpret_cast<void*>(uintptr_t(0x10000) * i), 4096, 3};
        break;
    default: break;
    }
    return 0;
}
extern "C" int32_t sceKernelDlsym(int32_t id, const char* symbol, void** out) {
    ++exports; export_ids.push_back(id); CHECK(id == 42);
    CHECK(!strcmp(symbol, "realpath"));
    const Export mode = scenario.path;
    if (mode == Export::native_error) return static_cast<int>(orbis_error | ENOENT);
    if (mode == Export::untouched) return 0;
    *out = reinterpret_cast<void*>(&injected_realpath);
    switch (mode) {
    case Export::missing: *out = nullptr; break;
    case Export::low: *out = reinterpret_cast<void*>(8); break;
    case Export::outside: *out = reinterpret_cast<void*>(text_end + 16); break;
    case Export::at_end: *out = reinterpret_cast<void*>(text_end); break;
    case Export::before: corrupt(out, -1); break;
    case Export::after: corrupt(out, sizeof(*out)); break;
    default: break;
    }
    return 0;
}
extern "C" int sceKernelQueryMemoryProtection(void* pointer, void** start, void** end, int32_t* protection) {
    ++queries;
    CHECK(pointer == reinterpret_cast<void*>(&injected_realpath));
    const Mapping mode = scenario.path_mapping;
    if (mode == Mapping::native_error) return static_cast<int>(orbis_error | EACCES);
    if (mode == Mapping::generic_error) return -42;
    if (mode == Mapping::untouched) return 0;
    const uintptr_t address = reinterpret_cast<uintptr_t>(pointer);
    *start = reinterpret_cast<void*>(text_start);
    *end = reinterpret_cast<void*>(text_end);
    *protection = 5;
    switch (mode) {
    case Mapping::before: corrupt(start, -1); break;
    case Mapping::after: corrupt(protection, sizeof(*protection) + sizeof(uint32_t)); break;
    case Mapping::padding: corrupt(protection, sizeof(*protection)); break;
    case Mapping::low_start: *start = reinterpret_cast<void*>(1); break;
    case Mapping::start_after: *start = reinterpret_cast<void*>(address + 1); break;
    case Mapping::reversed: *end = reinterpret_cast<void*>(reinterpret_cast<uintptr_t>(*start) - 1); break;
    case Mapping::empty: *end = *start; break;
    case Mapping::short_range: *end = reinterpret_cast<void*>(address); break;
    case Mapping::invalid_prot: *protection |= 8; break;
    case Mapping::missing_execute: *protection = 1; break;
    case Mapping::exact_mismatch: *protection = 7; break;
    case Mapping::read_only: *protection = 1; break;
    case Mapping::exact_endpoint: *end = reinterpret_cast<void*>(address + 1); break;
    default: break;
    }
    return 0;
}
struct Case {
    std::string name; std::function<void()> setup;
    int expected; unsigned native_count; int native_error; unsigned stop;
    bool success = false, interrupted = false;
};
int main() {
    const uintptr_t path_address = reinterpret_cast<uintptr_t>(&injected_realpath);
    text_start = path_address & ~uintptr_t(4095);
    text_end = (path_address + 4096) & ~uintptr_t(4095);
    CHECK(text_end > text_start && text_end - text_start <= UINT32_MAX);
    std::vector<Case> cases;
    auto resolver = [&](const std::string& name, std::function<void()> setup, int error) { cases.push_back({name, setup, error, 0, ENOSYS, 627}); };
    auto native = [&](const char* name, Native mode, int error, bool success = false) {
        cases.push_back({name, [=] { scenario.native = mode; }, error, 1, ENOSYS, 633, success});
    };
    native("absolute_success_native_errno_unavailable", Native::success, 0, true);
    native("maximum_bounded_success", Native::max_success, 0, true);
    native("success_does_not_infer_native_errno", Native::success_errno, 0, true);
    cases.push_back({"zero_module_info_size_supported", [] { scenario.info = Info::zero_size; }, 0, 1, ENOSYS, 633, true});
    cases.push_back({"nonoverlapping_second_segment", [] { scenario.info = Info::two_segments; }, 0, 1, ENOSYS, 633, true});
    cases.push_back({"unrelated_module_skipped_exact_native_selected", [] { scenario.list = List::unrelated_then_native; }, 0, 1, ENOSYS, 633, true});
    cases.push_back({"maximum_module_count_native_last", [] { scenario.list = List::maximum_last; }, 0, 1, ENOSYS, 633, true});
    cases.push_back({"maximum_valid_nonoverlapping_segments", [] { scenario.info = Info::four_segments; }, 0, 1, ENOSYS, 633, true});
    cases.push_back({"mapping_end_exactly_covers_export_byte", [] { scenario.path_mapping = Mapping::exact_endpoint; }, 0, 1, ENOSYS, 633, true});
    resolver("export_at_segment_exclusive_end_rejected", [] { scenario.path = Export::at_end; }, EFAULT);
    resolver("empty_module_list", [] { scenario.list = List::empty; }, ENOENT);
    resolver("oversized_module_count", [] { scenario.list = List::oversized; }, EOVERFLOW);
    resolver("unreturned_module_count", [] { scenario.list = List::untouched_count; }, EOVERFLOW);
    resolver("duplicate_module_ids", [] { scenario.list = List::duplicate_id; }, EPROTO);
    resolver("out_of_range_module_id", [] { scenario.list = List::invalid_id; }, EPROTO);
    resolver("module_list_leading_canary", [] { scenario.list = List::canary_before; }, EFAULT);
    resolver("module_list_trailing_canary", [] { scenario.list = List::canary_after; }, EFAULT);
    resolver("module_count_leading_canary", [] { scenario.list = List::count_before; }, EFAULT);
    resolver("module_count_trailing_canary", [] { scenario.list = List::count_after; }, EFAULT);
    resolver("module_list_encoded_native_error", [] { scenario.list = List::native_error; }, ENOENT);
    resolver("module_list_unknown_native_error", [] { scenario.list = List::generic_error; }, EIO);
    resolver("module_list_positive_errno", [] { scenario.list = List::positive_error; }, EACCES);
    resolver("wrong_module_name", [] { scenario.info = Info::wrong_name; }, ENOENT);
    resolver("module_name_prefix_rejected", [] { scenario.info = Info::prefix_name; }, ENOENT);
    resolver("module_name_suffix_rejected", [] { scenario.info = Info::suffix_name; }, ENOENT);
    resolver("unreturned_module_metadata", [] { scenario.info = Info::untouched; }, ENOENT);
    resolver("wrong_module_info_size", [] { scenario.info = Info::wrong_size; }, EPROTO);
    resolver("unterminated_module_name", [] { scenario.info = Info::unterminated; }, EPROTO);
    resolver("module_info_leading_canary", [] { scenario.info = Info::canary_before; }, EFAULT);
    resolver("module_info_trailing_canary", [] { scenario.info = Info::canary_after; }, EFAULT);
    resolver("module_info_native_error", [] { scenario.info = Info::native_error; }, EACCES);
    resolver("duplicate_native_identity", [] { scenario.list = List::duplicate_native; }, EEXIST);
    resolver("later_module_metadata_failure_blocks_call", [] { scenario.list = List::native_then_malformed; }, EPROTO);
    resolver("zero_segment_count", [] { scenario.info = Info::count_zero; }, EPROTO);
    resolver("oversized_segment_count", [] { scenario.info = Info::count_five; }, EPROTO);
    resolver("overlapping_segments", [] { scenario.info = Info::overlapping; }, EPROTO);
    resolver("low_segment_address", [] { scenario.info = Info::low_address; }, EPROTO);
    resolver("zero_segment_bytes", [] { scenario.info = Info::zero_bytes; }, EPROTO);
    resolver("segment_address_overflow", [] { scenario.info = Info::overflowing; }, EPROTO);
    resolver("invalid_segment_protection", [] { scenario.info = Info::invalid_prot; }, EPROTO);
    resolver("nonexecutable_segment", [] { scenario.info = Info::no_execute; }, EACCES);
    {
        for (auto item : std::vector<std::pair<Export, int>>{{Export::missing, ENOENT}, {Export::untouched, ENOENT},
             {Export::low, ENOENT}, {Export::outside, EFAULT}, {Export::before, EFAULT}, {Export::after, EFAULT}, {Export::native_error, ENOENT}}) {
            static const char* names[] = {"normal", "missing", "unreturned", "low", "outside", "leading_canary", "trailing_canary", "native_error"};
            std::string name = std::string("realpath_export_") + names[static_cast<unsigned>(item.first)];
            resolver(name, [=] { scenario.path = item.first; }, item.second);
        }
    }
    for (auto item : std::vector<std::pair<Mapping, int>>{{Mapping::native_error, EACCES}, {Mapping::generic_error, EIO},
         {Mapping::untouched, EPROTO}, {Mapping::before, EFAULT}, {Mapping::after, EFAULT}, {Mapping::padding, EFAULT},
         {Mapping::low_start, EPROTO}, {Mapping::start_after, EPROTO}, {Mapping::reversed, EPROTO}, {Mapping::empty, EPROTO},
         {Mapping::short_range, EPROTO}, {Mapping::invalid_prot, EPROTO}, {Mapping::missing_execute, EPROTO}, {Mapping::exact_mismatch, EPROTO}}) {
        static const char* names[] = {"normal", "native_error", "unknown_error", "unreturned", "leading_canary", "trailing_canary",
            "padding_canary", "low_start", "start_after_export", "reversed", "empty", "short_range", "invalid_protection", "missing_execute", "exact_protection_mismatch", "read_only"};
        std::string name = std::string("export_mapping_") + names[static_cast<unsigned>(item.first)];
        resolver(name, [=] { scenario.path_mapping = item.first; }, item.second);
    }
    native("native_null_with_unavailable_enoent", Native::null_enoent, ENOSYS);
    native("native_null_with_unavailable_eio", Native::null_eio, ENOSYS);
    native("native_null_with_unavailable_enosys", Native::null_enosys, ENOSYS);
    native("native_null_without_errno", Native::null_zero, ENOSYS);
    native("native_null_negative_unknown_errno", Native::null_negative, ENOSYS);
    native("native_null_oversized_unknown_errno", Native::null_256, ENOSYS);
    native("native_null_encoded_error_does_not_fabricate_filesystem_errno", Native::null_encoded_error, ENOSYS);
    native("native_wrong_return_pointer", Native::wrong_pointer, EPROTO);
    native("native_relative_output", Native::relative, EPROTO);
    native("native_empty_output", Native::empty, EPROTO);
    native("native_unterminated_output", Native::unterminated, EPROTO);
    native("native_unreturned_output", Native::untouched, EPROTO);
    native("native_output_leading_canary", Native::canary_before, EFAULT);
    native("native_output_trailing_canary", Native::canary_after, EFAULT);
    cases.push_back({"interrupted_native_call_has_not_returned", [] { scenario.native = Native::throws; }, ENOSYS, 1, ENOSYS, 630, false, true});

    unsigned passed = 0, success_count = 0, native_case_count = 0, interrupted_count = 0;
    std::vector<std::string> passed_names;
    for (const auto& test : cases) {
        active_case = test.name.c_str(); scenario = {}; test.setup(); zero_state = {};
        lists = infos = exports = queries = native_calls = 0;
        phases.clear(); export_ids.clear(); native_errno_value = 123; native_seen_path.clear();
        char output[4097]; memset(output, 0x5a, sizeof(output)); errno = 0;
        char* returned = nullptr; bool interrupted = false;
        try { returned = ps4jvm_zero_native_realpath("/app0/runtime/lib/modules", output); }
        catch (int) { interrupted = true; }
        CHECK(interrupted == test.interrupted);
        CHECK(native_calls == test.native_count);
        CHECK(zero_state.canonicalizer_native_calls == test.native_count);
        CHECK(phases.front() == 626 && phases.back() == test.stop);
        CHECK(phases.size() == test.stop - 625);
        for (unsigned i = 0; i < phases.size(); ++i) CHECK(phases[i] == 626 + i);
        CHECK(lists == 1);
        if (scenario.list == List::maximum_last) CHECK(infos == 256);
        CHECK(zero_state.canonicalizer_native_errno == ENOSYS);
        CHECK(native_seen_path == (test.native_count ? "/app0/runtime/lib/modules" : ""));
        if (test.stop == 627) {
            CHECK(!zero_state.canonicalizer_native_returned && !zero_state.canonicalizer_native_succeeded);
            CHECK(zero_state.canonicalizer_resolve_code == test.expected && zero_state.canonicalizer_adapter_code == test.expected);
            CHECK(zero_state.canonicalizer_backend_address == 0);
        } else {
            CHECK(exports == 1 && queries == 1 && zero_state.canonicalizer_resolve_code == 0);
            CHECK(zero_state.canonicalizer_module_id == 42 && zero_state.canonicalizer_backend_address == path_address);
            CHECK(zero_state.canonicalizer_native_returned == (test.stop == 633));
            CHECK(zero_state.canonicalizer_native_succeeded == test.success);
            CHECK(zero_state.canonicalizer_native_errno == test.native_error);
            CHECK(zero_state.canonicalizer_adapter_code == test.expected);
        }
        if (test.success) {
            CHECK(returned == output && errno == 0 && output[4096] == 0x5a);
            CHECK(strlen(output) == (scenario.native == Native::max_success ? 4095 : strlen("/app0/runtime/lib/modules")));
            if (scenario.native != Native::max_success) CHECK(!strcmp(output, "/app0/runtime/lib/modules"));
            ++success_count;
        } else {
            CHECK(returned == nullptr);
            if (!interrupted) CHECK(errno == test.expected);
            for (char byte : output) CHECK(byte == 0x5a);
        }
        native_case_count += test.native_count != 0; interrupted_count += interrupted;
        passed_names.emplace_back(test.name); ++passed;
    }
    auto input = [&](const char* name, const char* path, char* output, int code) {
        active_case = name; lists = native_calls = 0; phases.clear(); errno = 0;
        CHECK(ps4jvm_zero_native_realpath(path, output) == nullptr && errno == code);
        CHECK(lists == 0 && native_calls == 0 && phases.empty()); passed_names.emplace_back(name); ++passed;
    };
    char output[4097]; memset(output, 0x5a, sizeof(output));
    input("null_input", nullptr, output, EINVAL);
    input("null_output", "/app0/runtime", nullptr, EINVAL);
    std::string too_long(4096, 'x'); input("input_at_native_limit", too_long.c_str(), output, ENAMETOOLONG);
    std::string longer(4097, 'x'); input("input_beyond_native_limit", longer.c_str(), output, ENAMETOOLONG);
    for (char byte : output) CHECK(byte == 0x5a);
    scenario = {}; native_errno_value = 123; zero_state = {}; phases.clear();
    std::string bounded(4095, 'x');
    active_case = "input_below_native_limit";
    CHECK(ps4jvm_zero_native_realpath(bounded.c_str(), output) == output && errno == 0 && output[4096] == 0x5a);
    CHECK(native_seen_path == bounded && zero_state.canonicalizer_native_errno == ENOSYS);
    passed_names.emplace_back(active_case); ++passed; ++success_count; ++native_case_count;
    printf("{\"passed\":%u,\"successCases\":%u,\"nativeCallCases\":%u,\"interruptedCases\":%u,\"caseNames\":[", passed, success_count, native_case_count, interrupted_count);
    for (size_t i = 0; i < passed_names.size(); ++i) printf("%s\"%s\"", i ? "," : "", passed_names[i].c_str());
    puts("]}");
}
'''


def main():
    builder = load_builder()
    report_sha = builder.sha(REPORT)
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    backend = report['canonicalizerBackend']
    if report['runtimeReportSchema'] != 4:
        raise ValueError('Expected typed canonicalizer runtime metadata schema 4')
    if (backend['nativeExports'] != ['realpath'] or backend.get('nativeErrnoAvailable') is not False or
            backend.get('nativeErrnoAccessorCalled') is not False):
        raise ValueError('Expected realpath-only backend with explicitly unavailable native errno ABI')
    builder.verify(report['builder']['path'], report['builder']['sha256'])
    generated = Path(backend['source']).read_text(encoding='utf-8')
    if generated != builder.NATIVE_REALPATH:
        raise ValueError('Owning build report does not contain the exact current generated native-realpath body; rebuild before reference testing')
    gate = next(item for item in report['objects'] if Path(item['source']).name == 'zero-hotspot-primitives.cpp')
    recorder_signature = 'extern "C" void ps4jvm_zero_record_canonicalizer('
    recorder = extract_function(Path(gate['source']).read_text(encoding='utf-8'), recorder_signature)
    if recorder != extract_function(builder.GATE_HELPERS, recorder_signature):
        raise ValueError('Compiled metadata recorder differs from current builder')
    bindings = [report['builder'], {'path': str(REPORT), 'sha256': report_sha}]
    for item in (backend, gate):
        for prefix in ('source', 'object'):
            bindings.append({'path': item[prefix], 'sha256': item[prefix + 'Sha256']})
    bindings += [report['hotspotArchive'], report['candidate']]
    # Preserve evidence for every read-only source/header/script input in the
    # owning build, rather than claiming that an injected PC test froze inputs.
    source_inputs = [item for item in report['inputs'] if Path(item['path']).suffix.lower() in
                     ('.c', '.cpp', '.cc', '.cxx', '.h', '.hpp', '.py')]
    bindings += source_inputs
    loader = report['classLoaderBootstrap']
    bindings.append({'path': loader['canonicalizerObject'], 'sha256': loader['canonicalizerObjectSha256']})
    sdk_types = ROOT / '.deps/openorbis-0.5.4/include/orbis/_types/kernel.h'
    sdk_kernel = ROOT / '.deps/openorbis-0.5.4/include/orbis/libkernel.h'
    bindings += [{'path': str(path), 'sha256': builder.sha(path)} for path in (sdk_types, sdk_kernel)]
    for item in bindings:
        builder.verify(item['path'], item['sha256'])
    archive_members = builder.archive_member_hashes(report['hotspotArchive']['path'])
    for item in (backend, gate):
        if archive_members.get(Path(item['object']).name) != item['objectSha256']:
            raise ValueError('Production object absent/different in actual target archive: ' + item['object'])

    out = Path('D:/PS4-Java-Builds/zero-runtime/realpath-reference-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    (out / 'include/orbis').mkdir(parents=True, exist_ok=False)
    types = sdk_types.read_text(encoding='utf-8')
    # Copy actual SDK typedef bodies verbatim; only unrelated declarations and
    # implementations are scoped out for Windows compilation.
    selected = '\n'.join(re.search(r'typedef struct ' + name + r'\s*\{.*?\}\s*' + name + r';', types, re.S).group(0)
                         for name in ('OrbisKernelModuleSegmentInfo', 'OrbisKernelModuleInfo'))
    selected += '\n' + re.search(r'typedef uint32_t OrbisKernelModule;', types).group(0)
    declarations = sdk_kernel.read_text(encoding='utf-8')
    selected += '\nextern "C" {\n' + '\n'.join(re.search(r'int32_t ' + name + r'\([^;]+;', declarations).group(0)
                         for name in ('sceKernelDlsym', 'sceKernelGetModuleInfo', 'sceKernelGetModuleList')) + '\n}\n'
    (out / 'include/orbis/libkernel.h').write_text('#pragma once\n#include <stdint.h>\n#include <stddef.h>\n' + selected, encoding='utf-8')
    (out / 'include/zero_runtime_config.h').write_text('#pragma once\n#include <stdint.h>\n#include <stddef.h>\nextern "C" {\n'
        'void ps4jvm_zero_record_vm_phase(unsigned);\n'
        'void ps4jvm_zero_record_canonicalizer(int, int, uint64_t, unsigned, int, int);\n}\n', encoding='utf-8')
    fixture = out / 'realpath-boundary-fixture.cpp'
    fixture.write_text(FIXTURE.replace('@RECORDER@', recorder), encoding='utf-8')
    host_object = out / 'exact-native-realpath-host.o'
    executable = out / 'realpath-boundary-reference.exe'
    commands = []

    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, text=True)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log), 'logSha256': builder.sha(log)})
        if result.returncode:
            raise RuntimeError(name + ' failed: ' + str(log))
        return result.stdout

    run([builder.LLVM / 'clang++.exe', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', '-I', out / 'include',
         '-DPS4JVM_ZERO_RUNTIME_CONFIG_H', '-include', out / 'include/zero_runtime_config.h',
         '-c', backend['source'], '-o', host_object], 'compile-exact-production-native-realpath')
    run([builder.LLVM / 'clang++.exe', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
         '-I', out / 'include', fixture, host_object, '-o', executable], 'link-injected-boundary-fixture')
    result = json.loads(run([executable], 'run-native-realpath-boundary-cases'))
    nm = builder.LLVM / 'llvm-nm.exe'
    undefined = run([nm, '--undefined-only', backend['object']], 'audit-target-backend-imports')
    expected_imports = ['sceKernelGetModuleList', 'sceKernelGetModuleInfo', 'sceKernelDlsym',
                        'sceKernelQueryMemoryProtection', 'ps4jvm_zero_record_canonicalizer', 'ps4jvm_zero_record_vm_phase']
    for name in expected_imports:
        if not re.search(r'\bU ' + re.escape(name) + r'$', undefined, re.M):
            raise ValueError('Missing actual target backend relocation: ' + name)
    if re.search(r'\bU (realpath|_Errno)$', undefined, re.M):
        raise ValueError('Target adapter still calls an unscoped native export')
    canonicalizer_undefined = run([nm, '--undefined-only', loader['canonicalizerObject']], 'audit-target-canonicalizer-adapter-reference')
    if not re.search(r'\bU ps4jvm_zero_native_realpath$', canonicalizer_undefined, re.M):
        raise ValueError('Actual canonicalizer object does not reference native adapter')
    linked = run([nm, '--defined-only', '--extern-only', report['candidate']['path']], 'audit-target-candidate-exports')
    for name in ('ps4jvm_zero_native_realpath', 'ps4jvm_zero_record_canonicalizer'):
        if not re.search(r'^\S+ T ' + name + r'$', linked, re.M):
            raise ValueError('Candidate missing backend/recorder export: ' + name)
    # Do not emit passed evidence against a replaced report or mutated input.
    for item in bindings:
        builder.verify(item['path'], item['sha256'])
    evidence = {
        'schema': 1, 'status': 'passed', 'sourceCommit': builder.PIN,
        'buildReport': {'path': str(REPORT), 'sha256': report_sha},
        'builder': report['builder'], 'testScript': {'path': str(Path(__file__).resolve()), 'sha256': builder.sha(__file__)},
        'canonicalizerBackend': backend, 'metadataRecorder': gate,
        'exactGeneratedSourceCompiledUnchanged': True, 'exactProductionRecorderBodyCompiledUnchanged': True,
        'sdkTypeDeclarationsCopiedVerbatim': True,
        'sdkHeaders': [{'path': str(path), 'sha256': builder.sha(path)} for path in (sdk_types, sdk_kernel)],
        'sourceInputsVerifiedBeforeAndAfter': source_inputs,
        'actualBackendObjectInTargetArchive': True, 'actualRecorderObjectInTargetArchive': True,
        'targetCanonicalizerRelocationToAdapterVerified': True, 'targetBackendScopedKernelImportsVerified': expected_imports,
        'targetCandidateExportsVerified': ['ps4jvm_zero_native_realpath', 'ps4jvm_zero_record_canonicalizer'],
        'hotspotArchive': report['hotspotArchive'], 'candidate': report['candidate'],
        'boundaryChecksPassed': result['passed'], 'successCases': result['successCases'],
        'nativeCallCases': result['nativeCallCases'], 'interruptedCases': result['interruptedCases'],
        'caseNames': result['caseNames'], 'commands': commands,
        'referenceDirectory': str(out), 'hostObject': {'path': str(host_object), 'sha256': builder.sha(host_object)},
        'referenceExecutable': {'path': str(executable), 'sha256': builder.sha(executable)},
        'nativeErrnoAvailable': False, 'nativeErrnoAccessorCalled': False,
        'nullNativeResultIsUnsupportedDependencyVerified': True,
        'nativeErrnoMetadataRemainsEnosysOnSuccessVerified': True,
        'scope': 'Exact owning-build generated module resolver/native-realpath adapter and exact production metadata recorder executed on Windows; SDK module typedefs retained; kernel list/info/export/protection calls and typed native libc realpath injected; no native errno accessor is present in the adapter or called',
        'interruptedCallMethod': 'Injected C++ exception stops fake native call before return; verifies exact recorder call/return/success markers, not console crash recovery',
        'nativeKernelSyscallsExecuted': False, 'nativeLibcBackendExecuted': False,
        'jniVmCreated': False, 'javaExecuted': False, 'consoleTested': False,
    }
    destination = ROOT / 'artifacts/openjdk-zero-realpath-reference.json'
    destination.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'boundaryChecksPassed': result['passed'], 'successCases': result['successCases'],
                      'interruptedCases': result['interruptedCases'], 'report': str(destination), 'buildReportSha256': report_sha}))


if __name__ == '__main__':
    main()
