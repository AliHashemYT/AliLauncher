#!/usr/bin/env python3
"""Reproduce missing libjava helper lookup and test the exact production registry.

PC helper functions are typed fixtures. Real JNI encoding bodies are verified
by pinned source/object/archive hashes and target symbol/relocation audits;
they are never substituted in the target or executed here without a JVM.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / '.deps/openjdk17-bsd'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
FROZEN_INDEX = Path('D:/PS4-Java-Builds/diagnostics-1.25/preserved-inputs/index.json')
FROZEN_INDEX_SHA = 'a2b203b2710964e5bf5b6ce0fe9a78b9cb5c24a4bcfc626547b1aa89e58e2b81'
EXPORTS = ('JNU_NewStringPlatform', 'GetStringPlatformChars')
ZIP_JNI = sorted('Java_java_util_zip_' + name + '_' + method for name, methods in (
    ('Adler32', ('update', 'updateBytes', 'updateByteBuffer')),
    ('CRC32', ('update', 'updateBytes0', 'updateByteBuffer0')),
    ('Inflater', ('initIDs', 'init', 'setDictionary', 'setDictionaryBuffer', 'inflateBytesBytes',
                  'inflateBytesBuffer', 'inflateBufferBytes', 'inflateBufferBuffer', 'getAdler', 'reset', 'end')),
    ('Deflater', ('init', 'setDictionary', 'setDictionaryBuffer', 'deflateBytesBytes', 'deflateBytesBuffer',
                  'deflateBufferBytes', 'deflateBufferBuffer', 'getAdler', 'reset', 'end')))
    for method in methods)
JNI_UTIL_SHA = '48d44fb5a97c5f4cb1e9a7b5c541a0de4bfd1c46357e013e4e9e4cb2e6b35e6f'
JNI_INCLUDES = [SOURCE / item for item in (
    'src/java.base/share/native/include', 'src/java.base/unix/native/include',
    'src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava')]


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def binding(path, expected=None):
    path = Path(path).resolve()
    actual = sha(path)
    if expected is not None and actual != expected:
        raise ValueError('Evidence-bound input changed: ' + str(path))
    return {'path': str(path), 'sha256': actual}


def verify_all(inputs):
    for item in inputs:
        binding(item['path'], item['sha256'])


FIXTURE = r'''
#include "orbis_builtin_java.h"
#include "jni_util.h"
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wunused-parameter"
extern "C" { DEF_STATIC_JNI_OnLoad }
#pragma clang diagnostic pop
static_assert(__is_same(decltype(&JNI_OnLoad_zip), jint (JNICALL *)(JavaVM*, void*)),
              "Pinned ZIP OnLoad declaration differs");
static unsigned checks, helper_calls;
static _jstring string_marker;
static const char platform_bytes[] = "\xc3\xa9";
static JNIEnv* const fixture_env = reinterpret_cast<JNIEnv*>(uintptr_t(0x3344));
static void fixture_jni() {}
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv* env, const char* bytes) {
  assert(env == fixture_env && bytes == platform_bytes);
  ++helper_calls; return &string_marker;
}
extern "C" JNIEXPORT const char* GetStringPlatformChars(JNIEnv* env, jstring string, jboolean* is_copy) {
  assert(env == fixture_env && string == &string_marker);
  ++helper_calls; if (is_copy) *is_copy = JNI_TRUE; return platform_bytes;
}
static_assert(__is_same(decltype(&JNU_NewStringPlatform),
  jstring (JNICALL *)(JNIEnv*, const char*)), "Real JNU declaration differs");
static_assert(__is_same(decltype(&GetStringPlatformChars),
  const char* (*)(JNIEnv*, jstring, jboolean*)), "Real libjava wrapper declaration differs");
@TABLE@
#define CHECK(expression) do { assert(expression); ++checks; } while (0)
int main(int argc, char** argv) {
  assert(argc == 2);
  const bool old = !strcmp(argv[1], "old");
  CHECK(ps4jvm_builtin_java_handle() == nullptr);
  void* address = reinterpret_cast<void*>(uintptr_t(1));
  for (const char* name : {"JNU_NewStringPlatform", "GetStringPlatformChars"}) {
    address = reinterpret_cast<void*>(uintptr_t(1));
    CHECK(ps4jvm_builtin_java_lookup(nullptr, name, &address) == EINVAL && address == nullptr);
    CHECK(ps4jvm_builtin_java_lookup(nullptr, name, nullptr) == EINVAL);
  }
  const Ps4jvmBuiltinSymbol forbidden_jnu[] = {
    {"JNI_OnLoad_java", fixture_jni}, {"JNI_OnLoad_jimage", fixture_jni},
    {"JNU_NewStringPlatform", fixture_jni}
  };
  const Ps4jvmBuiltinSymbol forbidden_unknown[] = {
    {"JNI_OnLoad_java", fixture_jni}, {"JNI_OnLoad_jimage", fixture_jni},
    {"JNU_Unsupported", fixture_jni}
  };
  const Ps4jvmBuiltinSymbol forbidden_wrapper[] = {
    {"GetStringPlatformChars", fixture_jni}, {"JNI_OnLoad_java", fixture_jni},
    {"JNI_OnLoad_jimage", fixture_jni}
  };
  CHECK(ps4jvm_register_builtin_java(forbidden_jnu, 3) == EINVAL);
  CHECK(ps4jvm_register_builtin_java(forbidden_unknown, 3) == EINVAL);
  CHECK(ps4jvm_register_builtin_java(forbidden_wrapper, 3) == EINVAL);
  CHECK(ps4jvm_builtin_java_handle() == nullptr);
  CHECK(sizeof(table) / sizeof(table[0]) == @TABLE_SIZE@);
  CHECK(ps4jvm_register_builtin_java(table, @TABLE_SIZE@) == 0);
  void* handle = ps4jvm_builtin_java_handle(); CHECK(handle != nullptr);
  for (const auto& entry : table) {
    address = reinterpret_cast<void*>(uintptr_t(1));
    CHECK(ps4jvm_builtin_java_lookup(handle, entry.name, &address) == 0 &&
          address == reinterpret_cast<void*>(entry.function));
  }
  if (@HAS_ZIP@) {
    CHECK(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_zip", &address) == 0);
    CHECK(address == reinterpret_cast<void*>(&JNI_OnLoad_zip));
    CHECK(reinterpret_cast<decltype(&JNI_OnLoad_zip)>(address)(nullptr, nullptr) == JNI_VERSION_1_8);
  } else {
    CHECK(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_zip", &address) == ENOENT && address == nullptr);
  }
  if (old) {
    for (const char* name : {"JNU_NewStringPlatform", "GetStringPlatformChars"}) {
      address = reinterpret_cast<void*>(uintptr_t(1));
      CHECK(ps4jvm_builtin_java_lookup(handle, name, &address) == ENOENT && address == nullptr);
    }
    CHECK(helper_calls == 0);
    printf("{\"checksPassed\":%u,\"oldMissingHelpersReproduced\":2,\"typedFixtureCalls\":0}\n", checks);
    return 0;
  }
  CHECK(ps4jvm_builtin_java_lookup(handle, "JNU_NewStringPlatform", &address) == 0);
  CHECK(address == reinterpret_cast<void*>(&JNU_NewStringPlatform));
  auto new_string = reinterpret_cast<decltype(&JNU_NewStringPlatform)>(address);
  CHECK(new_string(fixture_env, platform_bytes) == &string_marker);
  CHECK(ps4jvm_builtin_java_lookup(handle, "GetStringPlatformChars", &address) == 0);
  CHECK(address == reinterpret_cast<void*>(&GetStringPlatformChars));
  auto get_chars = reinterpret_cast<decltype(&GetStringPlatformChars)>(address);
  jboolean copied = JNI_FALSE;
  CHECK(get_chars(fixture_env, &string_marker, &copied) == platform_bytes && copied == JNI_TRUE);
  CHECK(get_chars(fixture_env, &string_marker, nullptr) == platform_bytes);
  CHECK(helper_calls == 3);
  for (const char* name : {"JNU_NewStringPlatform", "GetStringPlatformChars"}) {
    address = reinterpret_cast<void*>(uintptr_t(1));
    CHECK(ps4jvm_builtin_java_lookup(nullptr, name, &address) == EINVAL && address == nullptr);
    address = reinterpret_cast<void*>(uintptr_t(1));
    CHECK(ps4jvm_builtin_java_lookup(reinterpret_cast<void*>(uintptr_t(1)), name, &address) == EINVAL && address == nullptr);
    CHECK(ps4jvm_builtin_java_lookup(handle, name, nullptr) == EINVAL);
  }
  for (const char* name : {"JNU_Unsupported", "JNU_GetStringPlatformChars",
       "JNU_NewStringPlatformSuffix", "jnu_NewStringPlatform", "GetStringPlatformChar",
       "@ZIP_BAD_LOOKUP@", "", static_cast<const char*>(nullptr)}) {
    address = reinterpret_cast<void*>(uintptr_t(1));
    const int expected = !name || !name[0] ? EINVAL : ENOENT;
    CHECK(ps4jvm_builtin_java_lookup(handle, name, &address) == expected && address == nullptr);
  }
  char overlong[512]; memset(overlong, 'A', sizeof(overlong));
  address = reinterpret_cast<void*>(uintptr_t(1));
  CHECK(ps4jvm_builtin_java_lookup(handle, overlong, &address) == EINVAL && address == nullptr);
  char bounded[512]; memset(bounded, 'A', sizeof(bounded)); bounded[511] = '\0';
  address = reinterpret_cast<void*>(uintptr_t(1));
  CHECK(ps4jvm_builtin_java_lookup(handle, bounded, &address) == ENOENT && address == nullptr);
  CHECK(ps4jvm_register_builtin_java(table, @TABLE_SIZE@) == 0);
  CHECK(helper_calls == 3);
  printf("{\"checksPassed\":%u,\"oldMissingHelpersReproduced\":0,\"typedFixtureCalls\":3}\n", checks);
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-report', type=Path,
                        help='Also bind the tests to rebuilt production registry relocations and linked candidate')
    args = parser.parse_args()
    out = ROOT / 'build/openjdk-helper-exports' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = [], []

    def run(command, name):
        command = list(map(str, command))
        env = dict(os.environ)
        env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')
        result = subprocess.run(command, capture_output=True, text=True, env=env)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)})
        if result.returncode:
            raise RuntimeError(name + ' failed: ' + str(log))
        return result.stdout

    inputs.append(binding(FROZEN_INDEX, FROZEN_INDEX_SHA))
    index = json.loads(FROZEN_INDEX.read_text(encoding='utf-8'))
    if index['appVersion'] != '1.25':
        raise ValueError('Missing the actual failing 1.25 snapshot')

    def frozen(original):
        original = os.path.normcase(str(Path(original).resolve()))
        rows = [item for item in index['files']
                if os.path.normcase(str(Path(item['originalPath']).resolve())) == original]
        if len(rows) != 1 or rows[0]['expectedSha256'] != rows[0]['preservedSha256']:
            raise ValueError('Unambiguous frozen input unavailable: ' + original)
        item = binding(rows[0]['preservedPath'], rows[0]['expectedSha256'])
        inputs.append(item)
        return Path(item['path'])

    registry_source = ROOT / 'native/openjdk/orbis_zero_builtin_java.cpp'
    old_registry = frozen(registry_source)
    old_report_path = frozen(ROOT / 'artifacts/openjdk-zero-runtime-build.json')
    old_report = json.loads(old_report_path.read_text(encoding='utf-8'))
    libjava_report_path = frozen(ROOT / 'artifacts/libjava-embedded-build.json')
    libjava_report = json.loads(libjava_report_path.read_text(encoding='utf-8'))
    inputs += [binding(registry_source), binding(ROOT / 'native/openjdk/orbis_builtin_java.h'), binding(__file__)]
    for include, name in ((JNI_INCLUDES[0], 'jni.h'), (JNI_INCLUDES[1], 'jni_md.h'),
                          (JNI_INCLUDES[2], 'jlong.h'), (JNI_INCLUDES[2], 'jni_util.h')):
        inputs.append(binding(include / name))

    base_path = ROOT / 'build/openjdk-ps4/compile-report.json'
    inputs.append(binding(base_path))
    base = json.loads(base_path.read_text(encoding='utf-8'))
    selected = [row['source'] for row in base['hotspot'] if row['compiled'] and
                row['source'].startswith('src/hotspot/')]
    helper_sites = []
    for relative in selected:
        text = (SOURCE / relative).read_text(encoding='utf-8')
        for line_number, line in enumerate(text.splitlines(), 1):
            if 'dll_lookup' in line:
                for name in re.findall(r'"([A-Za-z_][A-Za-z_0-9]*)"', line):
                    if name in EXPORTS or name.startswith('JNU_') or name == 'InitializeEncoding':
                        helper_sites.append({'source': relative, 'line': line_number, 'name': name})
    if {row['name'] for row in helper_sites} != set(EXPORTS) or len(helper_sites) != 2:
        raise ValueError('Selected HotSpot libjava helper lookup audit changed')
    java_classes = SOURCE / 'src/hotspot/share/classfile/javaClasses.cpp'
    inputs.append(binding(java_classes))
    table = old_report['builtinTable']
    if table['symbolCount'] != 218 or len(table['symbols']) != 218 or any(name in table['symbols'] for name in EXPORTS):
        raise ValueError('Actual immutable JNI table schema differs')
    current_symbols, zip_build_binding = table['symbols'], None
    if args.runtime_report:
        prepared_report_path = args.runtime_report.resolve()
        inputs.append(binding(prepared_report_path))
        prepared_report = json.loads(prepared_report_path.read_text(encoding='utf-8'))
        zip_build_binding = prepared_report['zipBuildReport']
        inputs.append(binding(zip_build_binding['path'], zip_build_binding['sha256']))
        zip_build = json.loads(Path(zip_build_binding['path']).read_text(encoding='utf-8'))
        if (zip_build['status'] != 'compiled_and_strict_linked' or zip_build['sourceCommit'] != PIN or
                zip_build['staticNative'] is not True or zip_build['upstreamBodiesPreserved'] is not True or
                zip_build['jniExports'] != ZIP_JNI or 'JNI_OnLoad_zip' not in zip_build['nativeExports']):
            raise ValueError('Production ZIP bindings do not match27 actual JNI exports and the real static hook')
        current_symbols = prepared_report['builtinTable']['symbols']
        if (prepared_report['builtinTable']['symbolCount'] != 246 or current_symbols != sorted(set(current_symbols)) or
                set(current_symbols) != set(table['symbols']) | set(ZIP_JNI) | {'JNI_OnLoad_zip'}):
            raise ValueError('Current table must preserve218 Java+jimage bindings and add exactly28 ZIP bindings')
        for row in [*zip_build['inputs'], *zip_build['generatedHeaders'], zip_build['archive']]:
            inputs.append(binding(row['path'], row['sha256']))

    def fixture_source(path, symbols):
        has_zip = 'JNI_OnLoad_zip' in symbols
        table_text = 'static const Ps4jvmBuiltinSymbol table[] = {\n' + ''.join(
            '  {' + json.dumps(name) + ', ' +
            ('reinterpret_cast<Ps4jvmBuiltinFunction>(&JNI_OnLoad_zip)' if name == 'JNI_OnLoad_zip' else 'fixture_jni') +
            '},\n' for name in symbols) + '};\n'
        text = FIXTURE.replace('@TABLE@', table_text).replace('@TABLE_SIZE@', str(len(symbols)))
        text = text.replace('@HAS_ZIP@', 'true' if has_zip else 'false')
        text = text.replace('@ZIP_BAD_LOOKUP@', 'JNI_OnLoad_zipSuffix' if has_zip else 'JNI_OnLoad_zip')
        path.write_text('#include <initializer_list>\n' + text, encoding='utf-8')
        inputs.append(binding(path))

    old_fixture, current_fixture = out / 'frozen218-helper-fixture.cpp', out / 'current-helper-fixture.cpp'
    fixture_source(old_fixture, table['symbols'])
    fixture_source(current_fixture, current_symbols)
    pc_command = [LLVM / 'clang++.exe', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
                  '-DSTATIC_BUILD=1', '-DLIBRARY_NAME=zip',
                  '-I', ROOT / 'native/openjdk']
    for include in JNI_INCLUDES:
        pc_command += ['-I', include]
    old_exe = out / 'old-registry.exe'
    current_exe = out / 'current-registry.exe'
    run(pc_command + [old_fixture, old_registry, '-o', old_exe], 'compile-frozen-125-registry')
    old_result = json.loads(run([old_exe, 'old'], 'reproduce-frozen-125-missing-helpers'))
    if old_result['oldMissingHelpersReproduced'] != 2:
        raise ValueError('The actual old registry did not reproduce missing helper lookup')
    run(pc_command + [current_fixture, registry_source, '-o', current_exe], 'compile-current-production-registry')
    current_result = json.loads(run([current_exe, 'new'], 'exercise-current-production-registry'))
    if current_result['typedFixtureCalls'] != 3:
        raise ValueError('Retrieved exact typed helper pointers were not called')

    unit = next(row for row in base['hotspot'] if row['source'] == 'native/openjdk/orbis_hotspot_primitives.cpp')
    target_obj = out / 'current-registry.o'
    target_command = list(unit['command'])
    target_command[target_command.index('-c') + 1] = str(registry_source)
    target_command[target_command.index('-o') + 1] = str(target_obj)
    for include in JNI_INCLUDES:
        target_command[1:1] = ['-I', str(include)]
    run(target_command, 'compile-current-registry-real-target-headers')
    relocations = run([LLVM / 'llvm-readobj.exe', '--relocations', target_obj], 'audit-current-registry-helper-relocations')
    for name in EXPORTS:
        if not re.search(r'R_X86_64_\w+ ' + name + r'\b', relocations):
            raise ValueError('Current target registry has no real helper relocation: ' + name)

    actual_report = old_report
    production = None
    if args.runtime_report:
        report_path = args.runtime_report.resolve()
        build_binding = binding(report_path)
        inputs.append(build_binding)
        actual_report = json.loads(report_path.read_text(encoding='utf-8'))
        if actual_report['sourceCommit'] != PIN or actual_report['status'] != 'compiled_and_strict_linked':
            raise ValueError('Invalid current production runtime')
        registry = actual_report['builtinRegistry']
        if Path(registry['source']).resolve() != registry_source.resolve() or sha(registry_source) != registry['sourceSha256']:
            raise ValueError('Production registry does not match the PC-tested source')
        for prefix in ('source', 'object'):
            inputs.append(binding(registry[prefix], registry[prefix + 'Sha256']))
        for item in registry['headers']:
            inputs.append(binding(item['path'], item['sha256']))
        expected_headers = {str((JNI_INCLUDES[0] / 'jni.h').resolve()),
                            str((JNI_INCLUDES[1] / 'jni_md.h').resolve()),
                            str((JNI_INCLUDES[2] / 'jni_util.h').resolve())}
        if {str(Path(item['path']).resolve()) for item in registry['headers']} != expected_headers:
            raise ValueError('Production registry lacks exact pinned typed JNI header bindings')
        if actual_report['builtinTable']['symbolCount'] != 246 or actual_report['builtinTable']['symbols'] != current_symbols:
            raise ValueError('Production246-entry JNI table differs from the PC-tested exact inventory')
        for prefix in ('source', 'object'):
            current_table = actual_report['builtinTable']
            inputs.append(binding(current_table[prefix], current_table[prefix + 'Sha256']))
        if not set(EXPORTS).issubset(actual_report['requiredLinkedSymbols']):
            raise ValueError('Production does not require both auxiliary helper symbols')
        relocations = run([LLVM / 'llvm-readobj.exe', '--relocations', registry['object']],
                          'audit-production-registry-helper-relocations')
        for name in EXPORTS:
            if not re.search(r'R_X86_64_\w+ ' + name + r'\b', relocations):
                raise ValueError('Actual production registry object lacks helper relocation: ' + name)
        production = {'buildReport': build_binding, 'productionRegistry': registry,
                      'productionCandidate': actual_report['candidate'],
                      'integrationChecks': {'productionRegistrySourceMatchesPcTests': True,
                                            'productionTypedHeadersVerified': True,
                                            'productionRegistryHelperRelocationsVerified': True,
                                            'immutable218EntryJniTablePreserved': True}}

    jni_util = next(row for row in libjava_report['units'] if Path(row['source']).name == 'jni_util.c')
    if jni_util['compiledSource'] != jni_util['source'] or jni_util['sourceSha256'] != JNI_UTIL_SHA or jni_util['compiledSourceSha256'] != JNI_UTIL_SHA:
        raise ValueError('Actual JNI encoding helpers differ from the full pinned body')
    inputs.append(binding(jni_util['source'], JNI_UTIL_SHA))
    inputs.append(binding(jni_util['object'], jni_util['objectSha256']))
    for field in ('libjavaArchive', 'candidate'):
        item = actual_report[field]
        inputs.append(binding(item['path'], item['sha256']))
        defined = run([LLVM / 'llvm-nm.exe', '--defined-only', '--extern-only', item['path']],
                      'audit-' + field + '-real-helper-definitions')
        for name in EXPORTS:
            if not re.search(r'\bT ' + name + r'$', defined, re.M):
                raise ValueError('Real helper body absent from ' + field + ': ' + name)
    archive = actual_report['libjavaArchive']['path']
    if archive not in actual_report['strictLink']['command']:
        raise ValueError('Actual full libjava archive is not a selected link input')
    extracted = out / 'actual-share-jni_util.o'
    extract_command = [str(LLVM / 'llvm-ar.exe'), 'p', archive, 'share-jni_util.o']
    extracted_result = subprocess.run(extract_command, capture_output=True)
    extracted.write_bytes(extracted_result.stdout)
    extract_log = out / 'extract-actual-jni-util-member.log'
    extract_log.write_text(extracted_result.stderr.decode('utf-8', errors='replace'), encoding='utf-8')
    commands.append({'name': 'extract-actual-jni-util-member', 'command': extract_command,
                     'exitCode': extracted_result.returncode, 'log': str(extract_log)})
    if extracted_result.returncode or sha(extracted) != jni_util['objectSha256']:
        raise ValueError('Actual libjava archive does not contain the full pinned helper object')
    verify_all(inputs)
    evidence = {
        'schema': 1, 'status': 'passed', 'sourceCommit': PIN, 'inputs': inputs, 'commands': commands,
        'registrySource': binding(registry_source), 'frozen125Registry': binding(old_registry),
        'frozen125Index': binding(FROZEN_INDEX, FROZEN_INDEX_SHA),
        'helperExports': list(EXPORTS), 'helperLookupSites': helper_sites,
        'helperSignatures': {'JNU_NewStringPlatform': 'jstring (JNICALL *)(JNIEnv*, const char*)',
                             'GetStringPlatformChars': 'const char* (*)(JNIEnv*, jstring, jboolean*)'},
        'tableSymbolsVerified': len(current_symbols), 'frozenTableSymbolsVerified': 218,
        'baselineJavaBindingsPreserved': 216, 'jimageBindingsPreserved': 2,
        'zipBindingsAdded': len(current_symbols) - 218,
        'zipOnLoadFixtureVerified': 'JNI_OnLoad_zip' in current_symbols,
        'oldMissingHelpersReproduced': old_result['oldMissingHelpersReproduced'],
        'registryBoundaryChecksPassed': current_result['checksPassed'], 'typedFixtureCalls': 3,
        'targetRegistry': binding(target_obj), 'fullPinnedHelperObject': binding(extracted),
        'fullPinnedJniUtilBodyPreserved': True, 'actualLibjavaAndCandidateDefineHelpers': True,
        'auxiliaryExportsSeparatedFromJniTable': True, 'allBoundInputsVerifiedAfterTests': True,
        'scope': 'Exact frozen 1.25/current production registry PC tests call typed fixture functions; '
                 'actual target objects/archives/relocations and full JNI utility bodies are audited without executing a VM',
        'nativeSyscallsExecuted': False, 'targetJniExecuted': False, 'consoleTested': False, 'javaExecuted': False,
    }
    if production:
        evidence.update(production)
        evidence.update(zipBuildReport=zip_build_binding, productionZipSymbols=sorted([*ZIP_JNI, 'JNI_OnLoad_zip']))
    path = ROOT / 'artifacts/openjdk-zero-helper-exports-reference.json'
    path.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: evidence[key] for key in ('status', 'tableSymbolsVerified',
        'oldMissingHelpersReproduced', 'registryBoundaryChecksPassed', 'typedFixtureCalls')}))
    print('Receipt: ' + str(path))


if __name__ == '__main__':
    main()
