#!/usr/bin/env python3
"""Test exact libjava handle/name helpers with an injected JVM symbol bridge."""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SOURCE = ROOT / '.deps/openjdk17-bsd'

FIXTURE = r'''
#include "orbis_builtin_java.h"
#include "jni_util.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
extern "C" void* getProcessHandle();
extern "C" void* reference_find_jni(void*, const char*, unsigned char);
extern "C" void* JVM_FindLibraryEntry(void* handle, const char* name) {
    void* address = NULL;
    return ps4jvm_builtin_java_lookup(handle, name, &address) == 0 ? address : NULL;
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowOutOfMemoryError(JNIEnv*, const char*) { assert(false); }
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv*, const char*) { assert(false); return NULL; }
extern "C" JNIEXPORT const char* GetStringPlatformChars(JNIEnv*, jstring, jboolean*) { assert(false); return NULL; }
static void java_marker() {}
static void jimage_marker() {}
static void native_map() {}
static const Ps4jvmBuiltinSymbol table[] = {
    {"JNI_OnLoad_java", java_marker}, {"JNI_OnLoad_jimage", jimage_marker},
    {"Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap", native_map}
};
int main() {
    unsigned checks = 0;
    assert(getProcessHandle() == NULL && errno == ENOENT); ++checks;
    assert(ps4jvm_register_builtin_java(table, 3) == 0); ++checks;
    void* handle = getProcessHandle();
    assert(handle && handle == ps4jvm_builtin_java_handle()); ++checks;
    assert(getProcessHandle() == handle); ++checks;
    assert(reference_find_jni(handle, "java", 1) == reinterpret_cast<void*>(&java_marker)); ++checks;
    assert(reference_find_jni(handle, "jimage", 1) == reinterpret_cast<void*>(&jimage_marker)); ++checks;
    assert(reference_find_jni(handle, "zip", 1) == NULL); ++checks;
    assert(reference_find_jni(handle, NULL, 1) == NULL); ++checks;
    assert(reference_find_jni(handle, "jimage", 0) == NULL); ++checks;
    assert(reference_find_jni((void*)1, "jimage", 1) == NULL); ++checks;
    printf("{\"passed\":%u}\n", checks); return 0;
}
'''


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--current-builder', action='store_true', help='Exercise current generator before its final target rebuild')
    args = parser.parse_args()
    builder = module('zero_builder', ROOT / 'native/openjdk/build-zero-runtime.py')
    overlay = module('zero_overlay', ROOT / 'native/openjdk/prepare-source.py')
    native_source = SOURCE / 'src/java.base/share/native/libjava/NativeLibraries.c'
    original = SOURCE / 'src/java.base/unix/native/libjava/jni_util_md.c'
    report_path = ROOT / 'artifacts/openjdk-zero-runtime-build.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    if args.current_builder:
        adapter_text = overlay.replace_function(original.read_text(encoding='utf-8'),
                                                'void* getProcessHandle()', builder.JNI_GET_PROCESS_HANDLE)
        adapter_input = {'path': str(original), 'sha256': builder.sha(original), 'generatedFromCurrentBuilder': True}
    else:
        adapter = report['builtinHandleAdapter']
        builder.verify(adapter['source'], adapter['sourceSha256'])
        adapter_text = Path(adapter['source']).read_text(encoding='utf-8')
        adapter_input = {'path': adapter['source'], 'sha256': adapter['sourceSha256']}
    functions = [overlay.extract_function(adapter_text, 'void* getProcessHandle()'),
                 overlay.extract_function(adapter_text, 'void buildJniFunctionName('),
                 overlay.extract_function(native_source.read_text(encoding='utf-8'), 'static void *findJniFunction(')]
    assert 'dlopen(' not in functions[0].replace('// The SDK dlopen(NULL) path cannot resolve this static registry.', '')
    assert 'JVM_FindLibraryEntry(handle, jniFunctionName)' in functions[2]
    out = Path('D:/PS4-Java-Builds/zero-runtime/process-handle-reference-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True, exist_ok=False)
    symbol_macros = '\n'.join(line for line in (SOURCE / 'src/hotspot/os/posix/include/jvm_md.h').read_text(encoding='utf-8').splitlines()
                              if line.startswith('#define JNI_ONLOAD_SYMBOLS') or line.startswith('#define JNI_ONUNLOAD_SYMBOLS'))
    assert len(symbol_macros.splitlines()) == 2
    c_source = out / 'libjava-helpers-reference.c'
    c_source.write_text('#include <errno.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n'
                        '#include "jni.h"\n#include "jni_util.h"\n#include "orbis_builtin_java.h"\n'
                        'JNIEXPORT void * JNICALL JVM_FindLibraryEntry(void *handle, const char *name);\n'
                        + symbol_macros + '\n'
                        + '\n'.join(functions) + '\nvoid* reference_find_jni(void* handle, const char* name, jboolean load) {\n'
                        '    return findJniFunction(NULL, handle, name, load);\n}\n', encoding='utf-8')
    fixture = out / 'process-handle-reference.cpp'
    fixture.write_text(FIXTURE, encoding='utf-8')
    obj = out / 'libjava-helpers-reference.o'
    exe = out / 'process-handle-reference.exe'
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

    includes = [ROOT / 'native/openjdk'] + [SOURCE / value for value in
                ('src/java.base/share/native/include', 'src/java.base/unix/native/include',
                 'src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava',
                 'src/hotspot/share/include', 'src/hotspot/os/posix/include')]
    command = [LLVM / 'clang.exe', '-std=c11', '-O2']
    for include in includes:
        command += ['-I', include]
    run(command + ['-c', c_source, '-o', obj], 'compile-exact-libjava-helper-reference')
    cpp_command = [LLVM / 'clang++.exe', '-std=c++17', '-O2']
    for include in includes:
        cpp_command += ['-I', include]
    run(cpp_command + [fixture, ROOT / 'native/openjdk/orbis_zero_builtin_java.cpp', obj, '-o', exe],
        'link-production-registry-reference')
    passed = json.loads(run([exe], 'run-process-handle-reference').strip())['passed']
    evidence = {'schema': 1, 'status': 'passed', 'sourceCommit': builder.PIN,
                'builder': {'path': str(ROOT / 'native/openjdk/build-zero-runtime.py'), 'sha256': builder.sha(ROOT / 'native/openjdk/build-zero-runtime.py')},
                'adapter': adapter_input, 'nativeLibraries': {'path': str(native_source), 'sha256': builder.sha(native_source)},
                'source': {'path': str(c_source), 'sha256': builder.sha(c_source)}, 'commands': commands,
                'boundaryChecksPassed': passed, 'currentBuilderMode': args.current_builder,
                'scope': 'Windows exact libjava handle/name helpers and production registry with injected JVM lookup; fixture addresses are never called',
                'nativeSyscallsExecuted': False, 'targetJniExecuted': False, 'consoleTested': False, 'javaExecuted': False}
    if not args.current_builder:
        evidence['buildReport'] = {'path': str(report_path), 'sha256': builder.sha(report_path)}
    (ROOT / 'artifacts/openjdk-zero-process-handle-reference.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'boundaryChecksPassed': passed, 'currentBuilderMode': args.current_builder}))


if __name__ == '__main__':
    main()
