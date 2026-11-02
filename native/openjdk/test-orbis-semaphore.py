#!/usr/bin/env python3
"""Compile real SDK declarations and execute injected PC semaphore boundaries.

The PC backend is a condition-variable mock of the native count contract.
Neither its passing cases nor target object compilation establish console ABI
correctness, native scheduling, or Java execution.
"""
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SDK = ROOT / '.deps/openorbis-0.5.4/include'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
SEMAPHORE_CALLS = ('init', 'destroy', 'post', 'wait', 'trywait', 'timedwait')
PINNED_SEMAPHORE_SHA256 = 'd63b9bd38ecbe7441ffdb0b153ebfce8267d7547b33eb54c374e3cff30a4c274'


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def unique_inputs(inputs):
    result = {}
    for item in inputs:
        key = os.path.normcase(str(Path(item['path']).resolve()))
        if key in result and result[key]['sha256'] != item['sha256']:
            raise ValueError('Conflicting production input hashes: ' + item['path'])
        result[key] = {'path': str(Path(item['path']).resolve()), 'sha256': item['sha256']}
    return list(result.values())


def verify_inputs(inputs):
    for item in inputs:
        if sha(item['path']) != item['sha256']:
            raise ValueError('Evidence-bound input changed: ' + item['path'])


def verify_runtime_integration(path, run):
    path = Path(path).resolve()
    report_sha = sha(path)
    report = json.loads(path.read_text(encoding='utf-8'))
    if report['status'] != 'compiled_and_strict_linked' or report['sourceCommit'] != PIN:
        raise ValueError('Runtime report is not a strict-linked pinned source candidate')
    adapter = report['semaphoreAdapter']
    source = ROOT / 'native/openjdk/orbis_semaphore.cpp'
    header = ROOT / 'native/openjdk/orbis_semaphore.h'
    pinned = ROOT / '.deps/openjdk17-bsd/src/hotspot/os/posix/semaphore_posix.cpp'
    for field, expected in (('source', source), ('header', header), ('pinnedSource', pinned)):
        if Path(adapter[field]).resolve() != expected.resolve():
            raise ValueError('Runtime uses a different production adapter input: ' + field)
    if adapter['pinnedSourceSha256'] != PINNED_SEMAPHORE_SHA256:
        raise ValueError('Runtime semaphore original is not the known pinned source')
    bound = [{'path': str(path), 'sha256': report_sha}, report['builder'], report['candidate']]
    for field in ('source', 'header', 'object', 'generatedSource', 'generatedObject', 'pinnedSource'):
        bound.append({'path': adapter[field], 'sha256': adapter[field + 'Sha256']})
    bound.extend(adapter['sdkHeaders'])
    bound.extend(report['inputs'])
    bound = unique_inputs(bound)
    verify_inputs(bound)

    if adapter['redirectedCalls'] != list(SEMAPHORE_CALLS) or adapter['pinnedControlFlowPreserved'] is not True:
        raise ValueError('Runtime does not declare the exact six private semaphore redirects')
    if adapter['consoleTested'] is not False:
        raise ValueError('Target compile receipt unexpectedly claims hardware testing')
    original = pinned.read_text(encoding='utf-8')
    expected = original
    for call in SEMAPHORE_CALLS:
        anchor = 'sem_' + call + '('
        if expected.count(anchor) != 1:
            raise ValueError('Pinned original call differs: ' + anchor)
        expected = expected.replace(anchor, 'ps4jvm_orbis_' + anchor, 1)
    expected = '#include "orbis_semaphore.h"\n' + expected
    generated = Path(adapter['generatedSource']).read_text(encoding='utf-8')
    if generated != expected or generated.count('#include "orbis_semaphore.h"') != 1:
        raise ValueError('Generated HotSpot semaphore differs beyond six calls and single include')
    expected_sdk = {str((SDK / name).resolve()) for name in
                    ('orbis/libkernel.h', 'orbis/_types/kernel.h', 'semaphore.h')}
    if {str(Path(item['path']).resolve()) for item in adapter['sdkHeaders']} != expected_sdk:
        raise ValueError('Runtime semaphore SDK bindings differ from tested headers')
    symbols = {'ps4jvm_orbis_sem_' + call for call in SEMAPHORE_CALLS}
    if not symbols.issubset(set(report['requiredLinkedSymbols'])):
        raise ValueError('Runtime report does not require all six linked semaphore symbols')
    linked = run([LLVM / 'llvm-nm.exe', '--defined-only', '--extern-only', report['candidate']['path']],
                 'audit-production-candidate-symbols')
    observed = {line.split()[-1] for line in linked.splitlines() if line.split()}
    if not symbols.issubset(observed):
        raise ValueError('Actual production candidate lacks private semaphore symbols')
    checks = {
        'pinnedControlFlowPreserved': True,
        'exactSixCallRedirectionsAndSingleInclude': True,
        'productionSourceAndHeaderMatchPcTests': True,
        'productionAdapterAndGeneratedObjectsHashesVerified': True,
        'pinnedSourceHashVerified': True,
        'sdkHeadersMatchProductionBindings': True,
        'requiredLinkedSymbolsDeclared': True,
        'requiredLinkedSymbolsPresentInCandidate': True,
        'candidateSha256Verified': True,
        'allProductionInputsVerifiedBeforeTests': True,
    }
    return {'buildReport': {'path': str(path), 'sha256': report_sha},
            'productionAdapter': adapter, 'productionCandidate': report['candidate'],
            'productionInputs': bound, 'requiredLinkedSymbols': sorted(symbols),
            'integrationChecks': checks}


CASES = r'''
#include "orbis_semaphore.h"
#include <orbis/libkernel.h>
#include <atomic>
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <climits>
#include <mutex>
#include <thread>
#include <vector>

struct Model {
  std::mutex mutex;
  std::condition_variable wake;
  int64_t count;
  int max;
  Model(int initial, int limit) : count(initial), max(limit) {}
};
Model* zero_model = nullptr;
Model* lookup(OrbisKernelSema sem) {
  return sem ? reinterpret_cast<Model*>(sem) : zero_model;
}
std::atomic<int> create_calls{0}, delete_calls{0}, poll_calls{0}, wait_calls{0}, wall_calls{0};
int32_t create_error, delete_error, poll_error, wait_error, wall_error;
bool zero_handle, low32_handle, corrupt_create_before, corrupt_create_after;
bool corrupt_timeout, corrupt_wall, virtual_timeout;
OrbisKernelSema low32_token = reinterpret_cast<OrbisKernelSema>(uintptr_t(0x7a5b));
Model* low32_model = nullptr;
std::vector<int64_t> scripted_wall_us;
size_t wall_index;
uint32_t last_timeout;
char last_native_name[24];
Model* actual(OrbisKernelSema sem) {
  return sem == low32_token ? low32_model : lookup(sem);
}
extern "C" int32_t sceKernelCreateSema(OrbisKernelSema* out, const char* name,
 uint32_t attr, int32_t initial, int32_t max, const OrbisKernelSemaOptParam* opt) {
  ++create_calls;
  assert(out && !strncmp(name, "ps4jvm-", 7) && strlen(name) == 23 && attr == 1 && initial >= 0 &&
         max == INT32_MAX && initial <= max && opt == nullptr);
  memcpy(last_native_name, name, sizeof(last_native_name));
  if (corrupt_create_before) reinterpret_cast<unsigned char*>(out)[-1] ^= 1;
  if (corrupt_create_after) reinterpret_cast<unsigned char*>(out)[sizeof(*out)] ^= 1;
  if (create_error) return create_error;
  Model* model = new Model(initial, max);
  if (zero_handle) { zero_model = model; *out = nullptr; }
  else if (low32_handle) {
    low32_model = model;
    uint32_t token = 0x7a5b;
    memcpy(out, &token, sizeof(token)); // Inject emulator-sized native output.
  } else *out = reinterpret_cast<OrbisKernelSema>(model);
  return 0;
}
extern "C" int32_t sceKernelDeleteSema(OrbisKernelSema sem) {
  ++delete_calls;
  if (delete_error) return delete_error;
  delete actual(sem);
  if (!sem) zero_model = nullptr;
  if (sem == low32_token) low32_model = nullptr;
  return 0;
}
extern "C" int32_t sceKernelSignalSema(OrbisKernelSema sem, int amount) {
  assert(amount == 1);
  Model* model = actual(sem);
  std::lock_guard<std::mutex> lock(model->mutex);
  if (model->count == model->max) return ORBIS_KERNEL_ERROR_EINVAL;
  ++model->count;
  model->wake.notify_one();
  return 0;
}
extern "C" int32_t sceKernelPollSema(OrbisKernelSema sem, int amount) {
  ++poll_calls;
  assert(amount == 1);
  if (poll_error) return poll_error;
  Model* model = actual(sem);
  std::lock_guard<std::mutex> lock(model->mutex);
  if (!model->count) return ORBIS_KERNEL_ERROR_EBUSY;
  --model->count;
  return 0;
}
extern "C" int32_t sceKernelWaitSema(OrbisKernelSema sem, int32_t amount,
                                    OrbisKernelUseconds* timeout) {
  ++wait_calls;
  assert(amount == 1);
  if (timeout) {
    assert(*timeout > 0 && *timeout <= 1000000);
    last_timeout = *timeout;
    if (corrupt_timeout) reinterpret_cast<unsigned char*>(timeout)[4] ^= 1;
    *timeout = 0; // Native API may update remaining microseconds.
  }
  if (wait_error) return wait_error;
  if (virtual_timeout) return ORBIS_KERNEL_ERROR_ETIMEDOUT;
  Model* model = actual(sem);
  std::unique_lock<std::mutex> lock(model->mutex);
  if (timeout) {
    if (!model->wake.wait_for(lock, std::chrono::microseconds(last_timeout),
                             [&] { return model->count != 0; }))
      return ORBIS_KERNEL_ERROR_ETIMEDOUT;
  } else model->wake.wait(lock, [&] { return model->count != 0; });
  --model->count;
  return 0;
}
extern "C" int32_t sceKernelGettimeofday(OrbisKernelTimeval* wall) {
  ++wall_calls;
  if (wall_error) return wall_error;
  int64_t micros;
  if (!scripted_wall_us.empty()) {
    assert(wall_index < scripted_wall_us.size());
    micros = scripted_wall_us[wall_index++];
  } else micros = std::chrono::duration_cast<std::chrono::microseconds>(
    std::chrono::system_clock::now().time_since_epoch()).count();
  wall->tv_sec = micros / 1000000;
  wall->tv_usec = micros % 1000000;
  if (corrupt_wall) reinterpret_cast<unsigned char*>(wall)[sizeof(*wall)] ^= 1;
  return 0;
}
void reset() {
  assert(!zero_model && !low32_model);
  create_error = delete_error = poll_error = wait_error = wall_error = 0;
  zero_handle = low32_handle = corrupt_create_before = corrupt_create_after = false;
  corrupt_timeout = corrupt_wall = virtual_timeout = false;
  scripted_wall_us.clear(); wall_index = 0; last_timeout = 0;
}
struct Surround { uint64_t before; sem_t sem; uint64_t after; };
unsigned groups;
void done(const char* name) { ++groups; printf("passed: %s\n", name); }
void expect(int ret, int expected) { assert(ret == -1 && errno == expected); }
timespec after_ms(int millis) {
  int64_t nanos = std::chrono::duration_cast<std::chrono::nanoseconds>(
    std::chrono::system_clock::now().time_since_epoch()).count() + int64_t(millis) * 1000000;
  timespec ts = {}; ts.tv_sec = nanos / 1000000000; ts.tv_nsec = nanos % 1000000000;
  return ts;
}
int main() {
  Surround protected_sem = {0x192837465ULL, {}, 0x564738291ULL};
  sem_t* sem = &protected_sem.sem;
  reset();
  expect(ps4jvm_orbis_sem_init(nullptr, 0, 0), EINVAL);
  expect(ps4jvm_orbis_sem_init(sem, 1, 0), ENOTSUP);
  expect(ps4jvm_orbis_sem_init(sem, 0, 0xffffffffU), EINVAL);
  assert(create_calls == 0);
  expect(ps4jvm_orbis_sem_trywait(sem), EINVAL);
  done("invalid boundaries do not call native create/poll");

  assert(ps4jvm_orbis_sem_init(sem, 0, 3) == 0);
  for (int i = 0; i < 3; ++i) assert(ps4jvm_orbis_sem_trywait(sem) == 0);
  expect(ps4jvm_orbis_sem_trywait(sem), EAGAIN);
  assert(ps4jvm_orbis_sem_post(sem) == 0);
  assert(ps4jvm_orbis_sem_wait(sem) == 0);
  expect(ps4jvm_orbis_sem_trywait(sem), EAGAIN);
  assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  assert(protected_sem.before == 0x192837465ULL && protected_sem.after == 0x564738291ULL);
  expect(ps4jvm_orbis_sem_destroy(sem), EINVAL);
  done("count conservation, token consumption, caller storage canaries, destruction");

  reset(); assert(ps4jvm_orbis_sem_init(sem, 0, 0) == 0);
  char first_name[24]; memcpy(first_name, last_native_name, sizeof(first_name));
  sem_t other = {}; assert(ps4jvm_orbis_sem_init(&other, 0, 1) == 0);
  assert(strcmp(first_name, last_native_name));
  expect(ps4jvm_orbis_sem_trywait(sem), EAGAIN);
  assert(ps4jvm_orbis_sem_trywait(&other) == 0);
  assert(ps4jvm_orbis_sem_destroy(&other) == 0);
  assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  done("simultaneous anonymous semaphores have distinct labels and independent counts");

  reset(); assert(ps4jvm_orbis_sem_init(sem, 0, INT32_MAX) == 0);
  expect(ps4jvm_orbis_sem_post(sem), EOVERFLOW);
  assert(ps4jvm_orbis_sem_trywait(sem) == 0);
  assert(ps4jvm_orbis_sem_post(sem) == 0);
  assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  done("INT32_MAX is the actual native maximum; overflow does not add a token");

  const struct { uint32_t raw; int translated; } errors[] = {
    {ORBIS_KERNEL_ERROR_ENOSPC, ENOSPC}, {ORBIS_KERNEL_ERROR_EAGAIN, EAGAIN},
    {ORBIS_KERNEL_ERROR_ENOSYS, ENOSYS}, {ORBIS_KERNEL_ERROR_EINVAL, EINVAL},
    {0x81234567U, EIO}, {0xffffffffU, EIO}
  };
  for (auto error : errors) {
    reset(); create_error = static_cast<int32_t>(error.raw);
    expect(ps4jvm_orbis_sem_init(sem, 0, 0), error.translated);
    int polls = poll_calls;
    expect(ps4jvm_orbis_sem_trywait(sem), EINVAL); assert(poll_calls == polls);
  }
  done("native encoded errors translate to compiler errno and failed init is unusable");

  for (int side = 0; side < 2; ++side) {
    reset(); create_error = ORBIS_KERNEL_ERROR_ENOSPC;
    corrupt_create_before = side == 0; corrupt_create_after = side == 1;
    expect(ps4jvm_orbis_sem_init(sem, 0, 0), EFAULT);
  }
  done("typed native create output catches writes before/after handle");

  for (int mode = 0; mode < 2; ++mode) {
    reset(); zero_handle = mode == 0; low32_handle = mode == 1;
    assert(ps4jvm_orbis_sem_init(sem, 0, 1) == 0);
    assert(ps4jvm_orbis_sem_trywait(sem) == 0);
    expect(ps4jvm_orbis_sem_trywait(sem), EAGAIN);
    assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  }
  done("opaque zero and injected low32 handle output round-trip without dereference");

  reset(); assert(ps4jvm_orbis_sem_init(sem, 0, 0) == 0);
  wait_error = ORBIS_KERNEL_ERROR_EINTR;
  expect(ps4jvm_orbis_sem_wait(sem), EINTR);
  poll_error = ORBIS_KERNEL_ERROR_EINTR;
  expect(ps4jvm_orbis_sem_trywait(sem), EINTR);
  poll_error = ORBIS_KERNEL_ERROR_EAGAIN;
  expect(ps4jvm_orbis_sem_trywait(sem), EAGAIN);
  poll_error = 0; wait_error = 0;
  delete_error = ORBIS_KERNEL_ERROR_EBUSY;
  expect(ps4jvm_orbis_sem_destroy(sem), EBUSY);
  assert(ps4jvm_orbis_sem_post(sem) == 0);
  assert(ps4jvm_orbis_sem_trywait(sem) == 0);
  delete_error = 0; assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  done("EINTR reaches upstream retry loop; delete failure retains live state");

  reset(); assert(ps4jvm_orbis_sem_init(sem, 0, 0) == 0);
  std::atomic<unsigned> entered{0}, consumed{0};
  std::vector<std::thread> workers;
  for (unsigned i = 0; i < 8; ++i) workers.emplace_back([&] {
    ++entered;
    assert(ps4jvm_orbis_sem_wait(sem) == 0); ++consumed;
  });
  while (entered != 8) std::this_thread::yield();
  for (unsigned i = 0; i < 8; ++i) assert(ps4jvm_orbis_sem_post(sem) == 0);
  for (auto& worker : workers) worker.join();
  assert(consumed == 8); expect(ps4jvm_orbis_sem_trywait(sem), EAGAIN);
  assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  done("eight real PC workers block, wake, join, and consume exactly eight tokens");

  reset(); assert(ps4jvm_orbis_sem_init(sem, 0, 0) == 0);
  timespec invalid = {0, 1000000000};
  expect(ps4jvm_orbis_sem_timedwait(sem, nullptr), EINVAL);
  expect(ps4jvm_orbis_sem_timedwait(sem, &invalid), EINVAL);
  assert(ps4jvm_orbis_sem_post(sem) == 0);
  assert(ps4jvm_orbis_sem_timedwait(sem, &invalid) == 0);
  timespec expired = {0, 0};
  assert(ps4jvm_orbis_sem_post(sem) == 0);
  assert(ps4jvm_orbis_sem_timedwait(sem, &expired) == 0);
  expect(ps4jvm_orbis_sem_timedwait(sem, &expired), ETIMEDOUT);
  timespec soon = after_ms(20);
  expect(ps4jvm_orbis_sem_timedwait(sem, &soon), ETIMEDOUT);
  assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  done("timedwait immediate tokens beat expired/invalid deadlines; real PC timeout");

  reset(); assert(ps4jvm_orbis_sem_init(sem, 0, 0) == 0);
  timespec wake_deadline = after_ms(500);
  std::thread poster([&] { std::this_thread::sleep_for(std::chrono::milliseconds(10));
                         assert(ps4jvm_orbis_sem_post(sem) == 0); });
  assert(ps4jvm_orbis_sem_timedwait(sem, &wake_deadline) == 0); poster.join();
  assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  done("timed native mock wait consumes a worker-posted token before deadline");

  const timespec conversion_deadlines[] = {{100, 1}, {101, 999999999},
                                           {INT64_MAX, 999999999}};
  const uint32_t conversion_expected[] = {1, 1000000, 1000000};
  for (unsigned i = 0; i < 3; ++i) {
    reset(); assert(ps4jvm_orbis_sem_init(sem, 0, 0) == 0);
    scripted_wall_us = {100000000}; wait_error = ORBIS_KERNEL_ERROR_EINTR;
    expect(ps4jvm_orbis_sem_timedwait(sem, &conversion_deadlines[i]), EINTR);
    assert(last_timeout == conversion_expected[i]);
    assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  }
  done("ceil nanoseconds to microseconds; 1s slices and INT64_MAX avoid truncation/overflow");

  reset(); assert(ps4jvm_orbis_sem_init(sem, 0, 0) == 0);
  scripted_wall_us = {100000000, 99000000, 102000000}; virtual_timeout = true;
  timespec wall_deadline = {101, 0};
  expect(ps4jvm_orbis_sem_timedwait(sem, &wall_deadline), ETIMEDOUT);
  assert(wall_index == 3);
  assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  done("absolute realtime deadline survives injected backward then forward wall clock change");

  for (int mode = 0; mode < 3; ++mode) {
    reset(); assert(ps4jvm_orbis_sem_init(sem, 0, 0) == 0);
    scripted_wall_us = {100000000};
    corrupt_timeout = mode == 0; corrupt_wall = mode == 1;
    wall_error = mode == 2 ? ORBIS_KERNEL_ERROR_ENOSYS : 0;
    wait_error = ORBIS_KERNEL_ERROR_ETIMEDOUT;
    expect(ps4jvm_orbis_sem_timedwait(sem, &wall_deadline), mode == 2 ? ENOSYS : EFAULT);
    assert(ps4jvm_orbis_sem_destroy(sem) == 0);
  }
  done("guarded timeout/timeval outputs and failed native realtime are rejected");
  printf("PASS: %u case groups; PC mock only; consoleVerified=false; javaExecuted=false\n", groups);
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-report', type=Path,
                        help='Bind PC tests to the actual linked production runtime and generated pinned unit')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = ROOT / 'build/openjdk-semaphore-boundary' / ('run-' + stamp)
    mock = out / 'mock'
    (mock / 'orbis').mkdir(parents=True)
    commands = []

    def run(command, name):
        command = [str(x) for x in command]
        process_env = dict(os.environ)
        process_env['PATH'] = str(LLVM) + os.pathsep + process_env.get('PATH', '')
        result = subprocess.run(command, capture_output=True, text=True, env=process_env)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode,
                         'log': str(log)})
        if result.returncode:
            raise RuntimeError(name + ' failed with exit ' + str(result.returncode) + ': ' + str(log))
        return result.stdout

    runtime_integration = verify_runtime_integration(args.runtime_report, run) if args.runtime_report else None
    input_files = [ROOT / 'native/openjdk/orbis_semaphore.cpp',
                   ROOT / 'native/openjdk/orbis_semaphore.h', Path(__file__),
                   SDK / 'orbis/libkernel.h', SDK / 'orbis/_types/kernel.h',
                   SDK / 'orbis/_types/errors.h', SDK / 'semaphore.h', SDK / 'limits.h']
    bound_inputs = [{'path': str(path.resolve()), 'sha256': sha(path)} for path in input_files]
    if runtime_integration:
        bound_inputs.extend(runtime_integration['productionInputs'])
    bound_inputs = unique_inputs(bound_inputs)
    verify_inputs(bound_inputs)

    # Extract actual pinned SDK declarations into the PC mock header. The PC
    # types only adapt platform headers; target compilation below uses the real
    # SDK with all signature and layout static_asserts enabled.
    libkernel_text = (SDK / 'orbis/libkernel.h').read_text(encoding='utf-8')
    names = ('sceKernelCreateSema', 'sceKernelDeleteSema', 'sceKernelSignalSema',
             'sceKernelPollSema', 'sceKernelWaitSema', 'sceKernelGettimeofday')
    declarations = []
    for name in names:
        matches = re.findall(r'^int32_t ' + name + r'\([^;]+;', libkernel_text, re.M)
        if len(matches) != 1:
            raise ValueError('Pinned SDK declaration differs: ' + name)
        declarations.append(matches[0])
    (mock / 'orbis/errors.h').write_bytes((SDK / 'orbis/_types/errors.h').read_bytes())
    (mock / 'orbis/libkernel.h').write_text('''#pragma once
#include <stdint.h>
#include <stddef.h>
#include "errors.h"
typedef struct _OrbisKernelSema* OrbisKernelSema;
typedef struct { size_t sz; } OrbisKernelSemaOptParam;
typedef uint32_t OrbisKernelUseconds;
typedef struct { int64_t tv_sec, tv_usec; } OrbisKernelTimeval;
extern "C" {
''' + '\n'.join(declarations) + '\n}\n', encoding='utf-8')
    sem_text = (SDK / 'semaphore.h').read_text(encoding='utf-8')
    sem_type = re.search(r'typedef struct \{\s*volatile int __val\[[^\]]+\];\s*\} sem_t;', sem_text)
    if not sem_type:
        raise ValueError('Pinned SDK sem_t differs')
    # Windows is LLP64 (long == 4), Orbis is LP64 (long == 8). Preserve the
    # target's 32-byte sem_t storage, not Windows' different long width.
    pc_sem_type = sem_type.group(0).replace('sizeof(long)', '8')
    (mock / 'semaphore.h').write_text('#pragma once\n#include <time.h>\n' +
                                     pc_sem_type + '\n', encoding='utf-8')
    cases = out / 'cases.cpp'
    cases.write_text(CASES, encoding='utf-8')
    source = ROOT / 'native/openjdk/orbis_semaphore.cpp'
    header = ROOT / 'native/openjdk/orbis_semaphore.h'
    executable = out / 'cases.exe'
    run([LLVM / 'clang++.exe', '-std=c++14', '-O1', '-Wall', '-Wextra', '-Werror',
         '-I', mock, '-I', header.parent, source, cases, '-o', executable], 'compile-pc')
    results = run([executable], 'execute-pc')
    if 'PASS: 14 case groups' not in results:
        raise ValueError('Expected complete PC case coverage')

    base = json.loads((ROOT / 'build/openjdk-ps4/compile-report.json').read_text(encoding='utf-8'))
    unit = next(x for x in base['hotspot'] if x['source'] == 'native/openjdk/orbis_hotspot_primitives.cpp')
    target_object = out / 'orbis_semaphore.o'
    command = list(unit['command'])
    command[command.index('-c') + 1] = str(source)
    command[command.index('-o') + 1] = str(target_object)
    command[1:1] = ['-Wall', '-Wextra', '-Werror']
    run(command, 'compile-real-sdk-target')
    undefined = run([LLVM / 'llvm-nm.exe', '-u', target_object], 'audit-target-imports')
    for name in names:
        if not re.search(r'\b' + name + r'$', undefined, re.M):
            raise ValueError('Missing actual typed native import: ' + name)
    if re.search(r'\bsem_(init|destroy|wait|trywait|post|timedwait)$', undefined, re.M):
        raise ValueError('Target adapter retains POSIX semaphore import')

    # Recheck exactly the production bytes bound before execution, including
    # report, candidate, objects, original/generated unit, headers, and all
    # runtime build inputs. A mutation during tests invalidates this receipt.
    verify_inputs(bound_inputs)
    if runtime_integration:
        runtime_integration['integrationChecks']['allProductionInputsVerifiedAfterTests'] = True
        runtime_integration['integrationChecks']['buildReportAndCandidateUnchangedDuringTests'] = True
    receipt = {
        'schema': 1, 'status': 'passed_pc_mock_and_real_sdk_target_compile',
        'created': stamp, 'output': str(out), 'caseGroups': 14,
        'inputs': bound_inputs,
        'commands': commands, 'targetObject': {'path': str(target_object),
                                             'sha256': sha(target_object)},
        'typedNativeImports': names, 'mockDeclarationsCopiedFromSdk': declarations,
        'absoluteClock': 'sceKernelGettimeofday realtime epoch',
        'nativeTimeout': 'uint32 microseconds, ceiling rounded, capped to 1000000 per slice',
        'referenceSources': [
            'https://raw.githubusercontent.com/OpenOrbis/OpenOrbis-PS4-Toolchain/v0.5.4/include/orbis/libkernel.h',
            'https://raw.githubusercontent.com/shadps4-emu/shadPS4/v.0.19.0/src/core/libraries/kernel/threads/semaphore.cpp'],
        'sdkHandleBytes': 8, 'sdkSemStorageBytes': 32,
        'emulatorHandleBytes': 4,
        'consoleVerified': False, 'nativeSyscallsExecuted': False, 'javaExecuted': False,
        'limitations': 'PC count/condition-variable backend and injected native outputs/errors; '
                       'target compile checks SDK declaration ABI only; neither verifies hardware native handles or scheduling',
    }
    if runtime_integration:
        receipt.update({key: value for key, value in runtime_integration.items() if key != 'productionInputs'})
        receipt['status'] = 'passed_pc_mock_real_sdk_and_production_integration'
    report = ROOT / 'artifacts/openjdk-zero-semaphore-reference.json'
    report.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(results, end='')
    print('Receipt: ' + str(report))


if __name__ == '__main__':
    main()
