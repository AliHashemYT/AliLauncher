#!/usr/bin/env python3
"""Verify preserved Java+jimage bindings, optional ZIP registry entries and static hooks."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
ZIP_JNI = sorted('Java_java_util_zip_' + name + '_' + method for name, methods in (
    ('Adler32', ('update', 'updateBytes', 'updateByteBuffer')),
    ('CRC32', ('update', 'updateBytes0', 'updateByteBuffer0')),
    ('Inflater', ('initIDs', 'init', 'setDictionary', 'setDictionaryBuffer', 'inflateBytesBytes',
                  'inflateBytesBuffer', 'inflateBufferBytes', 'inflateBufferBuffer', 'getAdler', 'reset', 'end')),
    ('Deflater', ('init', 'setDictionary', 'setDictionaryBuffer', 'deflateBytesBytes', 'deflateBytesBuffer',
                  'deflateBufferBytes', 'deflateBufferBuffer', 'getAdler', 'reset', 'end')))
    for method in methods)

REFERENCE = r'''
#include "orbis_builtin_java.h"
#include "jni_util.h"
#include <assert.h>
#include <errno.h>
#include <initializer_list>
#include <stdio.h>
#include <string.h>
extern "C" { DEF_STATIC_JNI_OnLoad }
static_assert(__is_same(decltype(&JNI_OnLoad_zip), jint (JNICALL *)(JavaVM*, void*)),
              "Pinned ZIP OnLoad declaration differs");
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv*, const char*) { assert(false); return NULL; }
extern "C" JNIEXPORT const char* GetStringPlatformChars(JNIEnv*, jstring, jboolean*) { assert(false); return NULL; }
static void fixture_java() {}
static void fixture_jimage() {}
static void fixture_method() {}
static void fixture_map() {}
static const Ps4jvmBuiltinSymbol table[] = {
  {"JNI_OnLoad_java", fixture_java}, {"JNI_OnLoad_jimage", fixture_jimage},
  {"Java_A", fixture_method}, {"Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap", fixture_map}
};
static const Ps4jvmBuiltinSymbol alternate[] = {
  {"JNI_OnLoad_java", fixture_java}, {"JNI_OnLoad_jimage", fixture_jimage},
  {"Java_A", fixture_method}, {"Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap", fixture_map}
};
static const Ps4jvmBuiltinSymbol zip_table[] = {
  {"JNI_OnLoad_java", fixture_java}, {"JNI_OnLoad_jimage", fixture_jimage},
  {"JNI_OnLoad_zip", reinterpret_cast<Ps4jvmBuiltinFunction>(&JNI_OnLoad_zip)},
  {"Java_A", fixture_method}, {"Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap", fixture_map}
};
int main(int argc, char** argv) {
  assert(argc == 2 && ps4jvm_builtin_java_handle() == NULL);
  void* address = (void*)1;
  assert(ps4jvm_builtin_java_lookup(NULL, "JNI_OnLoad_jimage", &address) == EINVAL && address == NULL);
  Ps4jvmBuiltinSymbol invalid[4]; memcpy(invalid, table, sizeof(table));
  const char* name = argv[1];
  int code = 0, expected = EINVAL;
  if (!strcmp(name, "null")) code = ps4jvm_register_builtin_java(NULL, 4);
  else if (!strcmp(name, "empty")) code = ps4jvm_register_builtin_java(table, 0);
  else if (!strcmp(name, "oversized")) code = ps4jvm_register_builtin_java(table, 4097);
  else if (!strcmp(name, "missing_java")) {
    code = ps4jvm_register_builtin_java(table + 1, 3); expected = ENOENT;
  } else if (!strcmp(name, "missing_jimage")) {
    invalid[1] = table[2]; invalid[2] = table[3];
    code = ps4jvm_register_builtin_java(invalid, 3); expected = ENOENT;
  } else if (!strcmp(name, "unknown_onload")) {
    invalid[1].name = "JNI_OnLoad_unsupported"; code = ps4jvm_register_builtin_java(invalid, 4);
  } else if (!strcmp(name, "null_name")) {
    invalid[1].name = NULL; code = ps4jvm_register_builtin_java(invalid, 4);
  } else if (!strcmp(name, "null_address")) {
    invalid[1].function = NULL; code = ps4jvm_register_builtin_java(invalid, 4);
  } else if (!strcmp(name, "unsorted")) {
    invalid[0] = table[1]; invalid[1] = table[0]; code = ps4jvm_register_builtin_java(invalid, 4);
  } else if (!strcmp(name, "duplicate")) {
    invalid[3] = table[2]; code = ps4jvm_register_builtin_java(invalid, 4);
  } else if (!strcmp(name, "zip_suffix")) {
    invalid[1].name = "JNI_OnLoad_zipSuffix"; code = ps4jvm_register_builtin_java(invalid, 4);
  } else if (!strcmp(name, "zip_case")) {
    invalid[1].name = "JNI_OnLoad_Zip"; code = ps4jvm_register_builtin_java(invalid, 4);
  } else if (!strcmp(name, "zip_null_address")) {
    Ps4jvmBuiltinSymbol bad[5]; memcpy(bad, zip_table, sizeof(bad)); bad[2].function = NULL;
    code = ps4jvm_register_builtin_java(bad, 5);
  } else if (!strcmp(name, "zip_missing_java")) {
    code = ps4jvm_register_builtin_java(zip_table + 1, 4); expected = ENOENT;
  } else if (!strcmp(name, "zip_missing_jimage")) {
    Ps4jvmBuiltinSymbol bad[4] = {zip_table[0], zip_table[2], zip_table[3], zip_table[4]};
    code = ps4jvm_register_builtin_java(bad, 4); expected = ENOENT;
  } else if (!strcmp(name, "zip_valid")) {
    assert(ps4jvm_register_builtin_java(zip_table, 5) == 0);
    void* handle = ps4jvm_builtin_java_handle(); assert(handle != NULL);
    for (const auto& entry : zip_table) {
      assert(ps4jvm_builtin_java_lookup(handle, entry.name, &address) == 0 &&
             address == reinterpret_cast<void*>(entry.function));
    }
    assert(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_zip", &address) == 0);
    assert(address == reinterpret_cast<void*>(&JNI_OnLoad_zip));
    assert(reinterpret_cast<decltype(&JNI_OnLoad_zip)>(address)(NULL, NULL) == JNI_VERSION_1_8);
    assert(ps4jvm_builtin_java_lookup((void*)1, "JNI_OnLoad_zip", &address) == EINVAL && address == NULL);
    assert(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_zip", NULL) == EINVAL);
    for (const char* wrong : {"JNI_OnLoad_Zip", "JNI_OnLoad_zipSuffix", "JNI_OnLoad_unsupported"})
      assert(ps4jvm_builtin_java_lookup(handle, wrong, &address) == ENOENT && address == NULL);
    assert(ps4jvm_register_builtin_java(zip_table, 5) == 0);
    assert(ps4jvm_register_builtin_java(table, 4) == EBUSY);
    puts("passed"); return 0;
  } else if (!strcmp(name, "zip_upgrade_after_publication")) {
    assert(ps4jvm_register_builtin_java(table, 4) == 0);
    void* handle = ps4jvm_builtin_java_handle(); assert(handle != NULL);
    assert(ps4jvm_register_builtin_java(zip_table, 5) == EBUSY);
    assert(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_zip", &address) == ENOENT && address == NULL);
    assert(ps4jvm_builtin_java_handle() == handle);
    puts("passed"); return 0;
  } else if (!strcmp(name, "valid")) {
    assert(ps4jvm_register_builtin_java(table, 4) == 0);
    void* handle = ps4jvm_builtin_java_handle(); assert(handle != NULL);
    for (unsigned i = 0; i < 4; ++i) {
      assert(ps4jvm_builtin_java_lookup(handle, table[i].name, &address) == 0);
      assert(address == reinterpret_cast<void*>(table[i].function));
    }
    assert(ps4jvm_builtin_java_lookup(handle, "JNI_OnLoad_zip", &address) == ENOENT && address == NULL);
    assert(ps4jvm_builtin_java_lookup((void*)1, table[1].name, &address) == EINVAL && address == NULL);
    assert(ps4jvm_register_builtin_java(table, 4) == 0);
    assert(ps4jvm_register_builtin_java(alternate, 4) == EBUSY);
    puts("passed"); return 0;
  } else return 2;
  assert(code == expected && ps4jvm_builtin_java_handle() == NULL);
  assert(ps4jvm_register_builtin_java(table, 4) == 0);
  assert(ps4jvm_builtin_java_lookup(ps4jvm_builtin_java_handle(), "JNI_OnLoad_jimage", &address) == 0);
  puts("passed"); return 0;
}
'''


def main():
    spec = importlib.util.spec_from_file_location('zero_receipts', ROOT / 'native/openjdk/build-zero-runtime.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    report_path = ROOT / 'artifacts/openjdk-zero-runtime-build.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    assert report['status'] == 'compiled_and_strict_linked' and report['sourceCommit'] == builder.PIN
    assert report['strictLink']['exitCode'] == 0 and report['jniVmCreated'] is False and report['javaExecuted'] is False
    builder.verify(report['candidate']['path'], report['candidate']['sha256'])
    table = report['builtinTable']
    registry = report['builtinRegistry']
    for item in (table, table['baselineTable'], registry, registry['baselineRegistry']):
        for prefix in ('source', 'object'):
            builder.verify(item[prefix], item[prefix + 'Sha256'])
    jimage_report = json.loads(Path(report['jimageBuildReport']['path']).read_text(encoding='utf-8'))
    jni = jimage_report['nativeJni']
    for prefix in ('source', 'object', 'generatedHeader', 'markerHeader'):
        builder.verify(jni[prefix], jni[prefix + 'Sha256'])
    baseline = json.loads((ROOT / 'artifacts/openjdk-embedded-components.json').read_text(encoding='utf-8'))['builtinTable']
    zip_reference = report['zipBuildReport']
    builder.verify(zip_reference['path'], zip_reference['sha256'])
    zip_report = json.loads(Path(zip_reference['path']).read_text(encoding='utf-8'))
    assert zip_report['status'] == 'compiled_and_strict_linked' and zip_report['sourceCommit'] == builder.PIN
    assert zip_report['staticNative'] is True and zip_report['upstreamBodiesPreserved'] is True
    assert zip_report['jniExports'] == ZIP_JNI and 'JNI_OnLoad_zip' in zip_report['nativeExports']
    for row in [*zip_report['inputs'], *zip_report['generatedHeaders'], zip_report['archive'],
                *[unit['object'] for unit in zip_report['units']]]:
        builder.verify(row['path'], row['sha256'])
    zip_symbols = sorted([*ZIP_JNI, 'JNI_OnLoad_zip'])
    assert baseline['symbolCount'] == len(baseline['symbols']) == 216
    assert sorted(jni['symbols']) == ['JNI_OnLoad_jimage', 'Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap']
    assert table['symbolCount'] == 246 and table['symbols'] == sorted(set(table['symbols']))
    assert set(table['symbols']) == set(baseline['symbols']) | set(jni['symbols']) | set(zip_symbols)
    assert set(table['zipSymbols']) == set(zip_symbols) and len(table['addedSymbols']) == 30
    assert zip_report['archive'] == report['zipArchive'] and report['zipArchive']['path'] in report['strictLink']['command']
    assert table['object'] in report['strictLink']['command'] and baseline['object'] not in report['strictLink']['command']
    assert registry['object'] in [item['object'] for item in report['objects']]
    out = Path('D:/PS4-Java-Builds/zero-runtime/builtin-reference-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True, exist_ok=False)
    commands = []

    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, text=True)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)})
        if result.returncode:
            raise RuntimeError(name + ' failed: ' + str(log))
        return result.stdout

    candidate_symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', '--extern-only', report['candidate']['path']],
                            'audit-production-candidate-jni-definitions')
    for name in table['symbols']:
        assert any(line.split()[-2:] == ['T', name] for line in candidate_symbols.splitlines())
    source = out / 'registry-reference.cpp'
    source.write_text(REFERENCE, encoding='utf-8')
    exe = out / 'registry-reference.exe'
    includes = [ROOT / '.deps/openjdk17-bsd' / relative for relative in
                ('src/java.base/share/native/include', 'src/java.base/unix/native/include',
                 'src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava')]
    registry_command = [LLVM / 'clang++.exe', '-std=c++17', '-O2', '-DSTATIC_BUILD=1', '-DLIBRARY_NAME=zip',
                        '-I', ROOT / 'native/openjdk']
    for include in includes:
        registry_command += ['-I', include]
    run(registry_command + [source, registry['source'], '-o', exe], 'compile-production-zero-registry-reference')
    cases = ['null', 'empty', 'oversized', 'missing_java', 'missing_jimage', 'unknown_onload',
             'null_name', 'null_address', 'unsorted', 'duplicate', 'valid', 'zip_suffix', 'zip_case',
             'zip_null_address', 'zip_missing_java', 'zip_missing_jimage', 'zip_valid', 'zip_upgrade_after_publication']
    for case in cases:
        assert run([exe, case], 'registry-' + case).strip() == 'passed'
    marker_source = out / 'onload-reference.cpp'
    marker_source.write_text('#include "' + Path(jni['markerHeader']).as_posix() + '"\n'
                             '#include <assert.h>\n#include <stdio.h>\n'
                             'int main() { assert(JNI_OnLoad_jimage(NULL, NULL) == JNI_VERSION_1_8); puts("passed"); }\n',
                             encoding='utf-8')
    marker_exe = out / 'onload-reference.exe'
    includes = [ROOT / '.deps/openjdk17-bsd' / relative for relative in
                ('src/java.base/share/native/include', 'src/java.base/unix/native/include',
                 'src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava')]
    command = [LLVM / 'clang++.exe', '-std=c++17', '-O2', '-DSTATIC_BUILD=1', '-DLIBRARY_NAME=jimage']
    for include in includes:
        command += ['-I', include]
    run(command + [marker_source, '-o', marker_exe], 'compile-upstream-static-onload-reference')
    assert run([marker_exe], 'upstream-static-onload-reference').strip() == 'passed'
    evidence = {'schema': 1, 'status': 'passed', 'sourceCommit': builder.PIN,
                'buildReport': {'path': str(report_path), 'sha256': builder.sha(report_path)},
                'tableSymbolsVerified': table['symbolCount'], 'registryBoundaryCasesPassed': len(cases),
                'baselineJavaBindingsPreserved': 216, 'jimageBindingsPreserved': 2, 'zipBindingsAdded': 28,
                'zipBuildReport': zip_reference, 'zipSymbols': zip_symbols,
                'productionCandidate': report['candidate'], 'actualCandidateDefinesAll246Bindings': True,
                'legacyFourEntryRegistryStillValid': True, 'optionalExactZipMarkerVerified': True,
                'zipOnLoadFixtureReturn': 'JNI_VERSION_1_8',
                'onLoadReferenceReturn': 'JNI_VERSION_1_8', 'commands': commands,
                'registryReference': {'path': str(source), 'sha256': builder.sha(source)},
                'onLoadReference': {'path': str(marker_source), 'sha256': builder.sha(marker_source)},
                'scope': 'Windows production-registry boundary tests use fixture addresses; upstream static marker executes without a VM; all target table bindings strictly link to actual JNI implementations',
                'targetJniExecuted': False, 'consoleTested': False, 'jniVmCreated': False, 'javaExecuted': False}
    (ROOT / 'artifacts/openjdk-zero-builtin-reference.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'tableSymbolsVerified': table['symbolCount'],
                      'registryBoundaryCasesPassed': len(cases), 'onLoadReferenceReturn': evidence['onLoadReferenceReturn']}))


if __name__ == '__main__':
    main()
