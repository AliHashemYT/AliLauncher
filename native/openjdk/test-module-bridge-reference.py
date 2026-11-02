#!/usr/bin/env python3
"""Compile the actual module bridge with injected native API boundary responses."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/openjdk-module-bridge/reference'
OUT.mkdir(parents=True, exist_ok=True)
SDK_HEADER = ROOT / '.deps/openorbis-0.5.4/include/orbis/_types/kernel.h'
header = SDK_HEADER.read_text()
declarations = []
for name in ('OrbisKernelModuleSegmentInfo', 'OrbisKernelModuleInfo'):
    declarations.append(re.search(r'typedef struct ' + name + r'\s*\{.*?\}\s*' + name + r';', header, re.S).group())
include = OUT / 'include/orbis'
include.mkdir(parents=True, exist_ok=True)
stub = include / 'libkernel.h'
stub.write_text('#pragma once\n#include <stddef.h>\n#include <stdint.h>\n' + '\n'.join(declarations) + '''
typedef uint32_t OrbisKernelModule;
extern "C" int sceKernelGetModuleInfo(OrbisKernelModule, OrbisKernelModuleInfo*);
extern "C" int sceKernelGetModuleList(OrbisKernelModule*, size_t, size_t*);
''')
fixture = OUT / 'module_bridge_reference.cpp'
fixture.write_text(r'''
#include "orbis_module_bridge.h"
#include <orbis/libkernel.h>
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static const char* scenario;
static unsigned queries;
static bool unload_failure;
static void* unloading_token;
static bool is(const char* name) { return strcmp(scenario, name) == 0; }
extern "C" int sceKernelGetModuleList(OrbisKernelModule* list, size_t capacity, size_t* count) {
  assert(capacity == 256);
  if (is("list_error")) return 101;
  if (is("list_unwritten")) return 0;
  *count = is("list_large") ? 257 : is("list_empty") ? 0 : is("list_duplicate") ? 2 : 1;
  list[0] = list[1] = is("list_signed") ? UINT32_MAX : 7;
  if (is("list_canary")) reinterpret_cast<uint64_t*>(list)[128] = 0;
  if (is("count_canary")) reinterpret_cast<uint64_t*>(count)[1] = 0;
  return 0;
}
extern "C" int sceKernelGetModuleInfo(OrbisKernelModule, OrbisKernelModuleInfo* info) {
  assert(info->size == 352);
  if (is("info_error")) return 102;
  if (is("info_unwritten")) return 0;
  strcpy(info->name, "actual-fixture-module");
  info->segmentCount = 2;
  info->segmentInfo[0] = {reinterpret_cast<void*>(0x20000), 0x1000, 5};
  info->segmentInfo[1] = {reinterpret_cast<void*>(0x22000), 0x1000, 3};
  if (is("zero_size") || is("bootstrap_zero")) info->size = 0;
  if (is("wrong_size")) info->size = 351;
  if (is("no_segments")) info->segmentCount = 0;
  if (is("many_segments")) info->segmentCount = 5;
  if (is("info_canary")) reinterpret_cast<uint64_t*>(info)[44] = 0;
  if (is("name_unterminated")) memset(info->name, 'x', sizeof(info->name));
  if (is("range_low")) info->segmentInfo[0].address = reinterpret_cast<void*>(1);
  if (is("range_empty")) info->segmentInfo[0].size = 0;
  if (is("range_overflow")) info->segmentInfo[0].address = reinterpret_cast<void*>(UINTPTR_MAX);
  if (is("range_overlap")) info->segmentInfo[1].address = reinterpret_cast<void*>(0x20001);
  if (is("protection_unknown")) info->segmentInfo[0].prot = 13;
  if (is("protection_none")) info->segmentInfo[0].prot = 0;
  if (is("bootstrap_no_exec")) info->segmentInfo[0].prot = 1;
  return 0;
}
extern "C" int sceKernelQueryMemoryProtection(void* address, void** start, void** end, int32_t* prot) {
  ++queries;
  if (is("query_error")) return 103;
  if (is("query_unwritten")) return 0;
  const uintptr_t value = reinterpret_cast<uintptr_t>(address);
  *start = reinterpret_cast<void*>(value >= 0x22000 ? 0x22000 : 0x20000);
  *end = reinterpret_cast<void*>(reinterpret_cast<uintptr_t>(*start) + 0x1000);
  *prot = value >= 0x22000 ? 3 : 5;
  if (is("query_before")) *start = reinterpret_cast<void*>(0x1f000);
  if (is("query_after")) *end = reinterpret_cast<void*>(0x21001);
  if (is("query_wrong_address")) *start = reinterpret_cast<void*>(0x20080);
  if (is("query_empty")) *end = *start;
  if (is("query_wrong_protection")) *prot = 1;
  if (is("query_canary")) reinterpret_cast<uint64_t*>(start)[-1] = 0;
  if (is("query_padding")) reinterpret_cast<uint32_t*>(prot)[1] = 0;
  if (is("query_end_canary")) reinterpret_cast<uint64_t*>(prot)[1] = 0;
  return 0;
}
extern "C" int32_t ps4j_load_module(const char*) { return is("loader_error") ? -1 : 9; }
extern "C" int ps4j_module_symbol(int32_t id, const char*, void** address) {
  assert(id == 9 || id == 7);
  *address = reinterpret_cast<void*>(0x20040);
  return 0;
}
extern "C" int ps4j_unload_module(int32_t id) {
  assert(id == 9);
  if (unloading_token) {
    void* symbol = reinterpret_cast<void*>(1);
    assert(ps4jvm_module_lookup(unloading_token, "callback", &symbol) == EINVAL && !symbol);
  }
  return unload_failure ? 104 : 0;
}
int main(int argc, char** argv) {
  assert(argc == 2); scenario = argv[1];
  if (is("registry") || is("loader_error")) {
    assert(!ps4jvm_module_open("relative.prx") && errno == EINVAL);
    void* token = ps4jvm_module_open("/app0/libjvm.prx");
    if (is("loader_error")) { assert(!token && errno == EIO); return 0; }
    assert(token);
    void* symbol = nullptr;
    assert(!ps4jvm_module_lookup(token, "JNI_CreateJavaVM", &symbol) && symbol);
    assert(ps4jvm_module_lookup(reinterpret_cast<void*>(1), "unknown", &symbol) == EINVAL && !symbol);
    assert(ps4jvm_module_lookup(token, nullptr, &symbol) == EINVAL);
    unloading_token = token; unload_failure = true;
    assert(ps4jvm_module_close(token) == 104);
    assert(!ps4jvm_module_lookup(token, "still-loaded", &symbol));
    unload_failure = false;
    assert(!ps4jvm_module_close(token));
    assert(ps4jvm_module_close(token) == EINVAL);
    assert(ps4jvm_module_lookup(token, "unloaded", &symbol) == EINVAL && !symbol);
    return 0;
  }
  if (strncmp(scenario, "bootstrap", 9) == 0) {
    assert(!ps4jvm_bootstrap_module() && !ps4jvm_address_is_bootstrap(reinterpret_cast<void*>(0x20040)));
    assert(ps4jvm_set_bootstrap_module(-1) == EINVAL);
    const int result = ps4jvm_set_bootstrap_module(7);
    if (is("bootstrap_no_exec")) { assert(result == ENOEXEC && !ps4jvm_bootstrap_module()); return 0; }
    assert(!result && queries);
    void* token = ps4jvm_bootstrap_module(); assert(token);
    assert(!ps4jvm_set_bootstrap_module(7));
    assert(ps4jvm_set_bootstrap_module(8) == EBUSY);
    assert(ps4jvm_module_close(token) == EPERM);
    assert(ps4jvm_address_is_bootstrap(reinterpret_cast<void*>(0x20040)) == 1);
    assert(!ps4jvm_address_is_bootstrap(reinterpret_cast<void*>(0x21000)));
    scenario = "query_unwritten";
    assert(!ps4jvm_address_is_bootstrap(reinterpret_cast<void*>(0x20040)));
    return 0;
  }
  char name[256]; memset(name, 'x', sizeof(name));
  int32_t module = 91; uintptr_t base = 99;
  const uintptr_t address = is("data_address") ? 0x22040 : is("address_missing") ? 0x21000 : 0x20040;
  int result = ps4jvm_address_module(reinterpret_cast<void*>(address), name,
                                   is("name_capacity") ? 1 : sizeof(name), &module, &base);
  int expected = EPROTO;
  if (is("valid_size") || is("zero_size") || is("data_address")) expected = 0;
  if (is("list_error")) expected = 101;
  if (is("info_error")) expected = 102;
  if (is("query_error")) expected = 103;
  if (is("list_large") || is("list_unwritten")) expected = EOVERFLOW;
  if (is("list_empty") || is("address_missing")) expected = ENOENT;
  if (strstr(scenario, "canary") || is("query_padding")) expected = EFAULT;
  if (is("name_capacity")) expected = ENAMETOOLONG;
  if (result != expected) fprintf(stderr, "%s result=%d expected=%d\n", scenario, result, expected);
  assert(result == expected);
  if (!result) assert(module == 7 && base == 0x20000 && !strcmp(name, "actual-fixture-module") && queries == 1);
  else assert(!name[0] && module == -1 && !base);
  assert(ps4jvm_address_module(nullptr, name, sizeof(name), &module, &base) == EINVAL);
  assert(ps4jvm_address_module(reinterpret_cast<void*>(address), name, 0, &module, &base) == EINVAL);
}
''')
source = ROOT / 'native/openjdk/orbis_module_bridge.cpp'
exe = OUT / 'module-bridge-reference.exe'
command = list(map(str, [ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe',
    '-std=c++17', '-O2', '-static', '-Wall', '-Wextra', '-Werror',
    '-I', OUT / 'include', '-I', ROOT / 'native/openjdk', source, fixture, '-pthread', '-o', exe]))
compiled = subprocess.run(command, capture_output=True, text=True)
(OUT / 'compile.log').write_text(compiled.stdout + compiled.stderr)
compiled.check_returncode()
cases = ['valid_size', 'zero_size', 'data_address', 'address_missing', 'name_capacity',
    'list_error', 'list_unwritten', 'list_large', 'list_empty', 'list_duplicate', 'list_signed',
    'list_canary', 'count_canary', 'info_error', 'info_unwritten', 'wrong_size', 'no_segments',
    'many_segments', 'info_canary', 'name_unterminated', 'range_low', 'range_empty',
    'range_overflow', 'range_overlap', 'protection_unknown', 'protection_none',
    'query_error', 'query_unwritten', 'query_before', 'query_after', 'query_wrong_address',
    'query_empty', 'query_wrong_protection', 'query_canary', 'query_padding', 'query_end_canary',
    'bootstrap_valid', 'bootstrap_zero', 'bootstrap_no_exec', 'registry', 'loader_error']
results = []
for case in cases:
    result = subprocess.run([str(exe), case], capture_output=True, text=True, timeout=10)
    results.append({'case': case, 'exitCode': result.returncode})
    (OUT / (case + '.log')).write_text(result.stdout + result.stderr)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = {'schema': 1, 'status': 'passed' if all(not r['exitCode'] for r in results) else 'failed',
    'evidence': 'desktop-injected-native-responses', 'consoleTested': False, 'javaExecuted': False,
    'cases': len(cases), 'results': results, 'compileCommand': command,
    'sourceSha256': sha(source), 'headerSha256': sha(ROOT / 'native/openjdk/orbis_module_bridge.h'),
    'sdkHeaderSha256': sha(SDK_HEADER), 'fixtureSha256': sha(fixture), 'executableSha256': sha(exe)}
(ROOT / 'artifacts/openjdk-module-bridge-reference.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'cases': len(cases),
                  'failed': [r for r in results if r['exitCode']]}))
if report['status'] != 'passed': raise SystemExit(1)
