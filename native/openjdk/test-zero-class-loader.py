#!/usr/bin/env python3
"""Reproduce the original raw-export lookup failure and exercise its real binding."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


FIXTURE = r'''
#include "orbis_builtin_java.h"
#include "jdk_util.h"
#include "jni_util.h"
#include <assert.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <vector>
#undef assert
#define assert(condition, ...) do { if (!(condition)) { fprintf(stderr, "assertion %u: %s\n", __LINE__, #condition); abort(); } } while (0)
#define CAST_TO_FN_PTR(type, value) reinterpret_cast<type>(value)
#define JVM_MAXPATHLEN 4097
static unsigned lookups, native_path_calls, realpath_calls, realpath_mode;
static int last_lookup_code;
static std::string failure;
static std::vector<unsigned> phases;
static std::vector<char*> allocations;
struct Thread {};
struct ResourceMark { explicit ResourceMark(Thread*) {} };
static char* reference_resource(size_t bytes) {
    char* value = static_cast<char*>(malloc(bytes + 1));
    assert(value); memset(value, 0, bytes); value[bytes] = 0x5a;
    allocations.push_back(value); return value;
}
#define NEW_RESOURCE_ARRAY_IN_THREAD(thread, type, bytes) reference_resource(bytes)
static void ps4jvm_zero_record_vm_phase(unsigned phase) { phases.push_back(phase); }
static int jio_snprintf(char* out, size_t len, const char* format, ...) {
    va_list args; va_start(args, format); int result = vsnprintf(out, len, format, args); va_end(args); return result;
}
static void vm_exit_during_initialization(const char* message, const char*) {
    failure = message; throw 1;
}
struct os {
    static void* native_java_library() { return ps4jvm_builtin_java_handle(); }
    static void* dll_lookup(void* handle, const char* name) {
        ++lookups; void* address = NULL;
        last_lookup_code = ps4jvm_builtin_java_lookup(handle, name, &address); return address;
    }
    static char* native_path(char* path) { ++native_path_calls; return path; }
};
@TYPEDEF@
static canonicalize_fn_t CanonicalizeEntry = NULL;
struct ClassLoader {
    static void* dll_lookup(void*, const char*, const char*);
    static void old_load_java_library();
    static void load_java_library();
    static char* get_canonical_path(const char*, Thread*);
};
@FUNCTIONS@
extern "C" char* reference_realpath(const char* path, char* out) {
    ++realpath_calls;
    if (realpath_mode == 0) { strcpy(out, "/app0/runtime/lib/./modules"); return out; }
    if (realpath_mode == 1 && !strcmp(path, "/app0/runtime")) { strcpy(out, path); return out; }
    errno = realpath_mode == 3 ? EIO : realpath_mode == 4 ? ENOSYS : ENOENT; return NULL;
}
static void marker() {}
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv*, const char*) { assert(false); return NULL; }
extern "C" JNIEXPORT const char* GetStringPlatformChars(JNIEnv*, jstring, jboolean*) { assert(false); return NULL; }
static const Ps4jvmBuiltinSymbol table[] = {{"JNI_OnLoad_java", marker}, {"JNI_OnLoad_jimage", marker}};
int main() {
    unsigned checks = 0;
    assert(ps4jvm_register_builtin_java(table, 2) == 0); ++checks;
    try { ClassLoader::old_load_java_library(); assert(false); } catch (int) {}
    assert(lookups == 1 && last_lookup_code == ENOENT && !CanonicalizeEntry &&
           failure == "Could not resolve \"JDK_Canonicalize\""); ++checks;
    ClassLoader::load_java_library();
    assert(CanonicalizeEntry == &JDK_Canonicalize && lookups == 1 &&
           phases == std::vector<unsigned>({604,605})); ++checks;
    Thread thread;
    char* path = ClassLoader::get_canonical_path("/app0/runtime/lib/modules", &thread);
    assert(path && !strcmp(path, "/app0/runtime/lib/modules") && native_path_calls == 1 &&
           realpath_calls == 1 && path[JVM_MAXPATHLEN] == 0x5a && phases.back() == 622); ++checks;
    char out[JVM_MAXPATHLEN + 1]; memset(out, 0x5a, sizeof(out));
    unsigned previous = realpath_calls;
    assert(JDK_Canonicalize("/app0/runtime/lib/modules", out, 4095) == -1 && errno == EINVAL &&
           realpath_calls == previous && out[0] == 0x5a); ++checks;
    std::string long_path(4097, 'x');
    assert(JDK_Canonicalize(long_path.c_str(), out, JVM_MAXPATHLEN) == -1 && errno == ENAMETOOLONG &&
           realpath_calls == previous); ++checks;
    realpath_mode = 1;
    assert(JDK_Canonicalize("/app0/runtime/lib/../modules", out, JVM_MAXPATHLEN) == 0 &&
           !strcmp(out, "/app0/runtime/modules") && out[JVM_MAXPATHLEN] == 0x5a); ++checks;
    realpath_mode = 2;
    assert(JDK_Canonicalize("/app0/missing/../modules", out, JVM_MAXPATHLEN) == 0 &&
           !strcmp(out, "/app0/modules") && out[JVM_MAXPATHLEN] == 0x5a); ++checks;
    realpath_mode = 3;
    assert(ClassLoader::get_canonical_path("/app0/runtime/lib/modules", &thread) == NULL && errno == EIO); ++checks;
    realpath_mode = 4;
    assert(ClassLoader::get_canonical_path("/app0/runtime/lib/modules", &thread) == NULL && errno == ENOSYS); ++checks;
    assert(lookups == 1 && CanonicalizeEntry == &JDK_Canonicalize); ++checks;
    for (char* allocation : allocations) free(allocation);
    printf("{\"passed\":%u,\"originalLookupCode\":%d,\"originalFatal\":\"Could not resolve JDK_Canonicalize\"}\n", checks, last_lookup_code);
}
'''


def main():
    builder = module('zero_builder', ROOT / 'native/openjdk/build-zero-runtime.py')
    overlay = module('zero_overlay', ROOT / 'native/openjdk/prepare-source.py')
    report_path = ROOT / 'artifacts/openjdk-zero-runtime-build.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    builder.verify(report['builder']['path'], report['builder']['sha256'])
    loader = report['classLoaderBootstrap']
    for prefix in ('source', 'object', 'baselineSource', 'upstreamSource', 'canonicalizerSource', 'canonicalizerObject',
                   'canonicalizerCompiledSource', 'canonicalizerBaselineObject'):
        builder.verify(loader[prefix], loader[prefix + 'Sha256'])
    for header in loader['canonicalizerHeaders']:
        builder.verify(header['path'], header['sha256'])
    builder.verify(report['builtinRegistry']['source'], report['builtinRegistry']['sourceSha256'])
    assert loader['jniRegistryExpanded'] is False and loader['vmExitGuardRelaxed'] is False
    assert report['builtinTable']['symbolCount'] == 246 and 'JDK_Canonicalize' not in report['builtinTable']['symbols']
    hotspot = builder.archive_member_hashes(report['hotspotArchive']['path'])
    java = builder.archive_member_hashes(report['libjavaArchive']['path'])
    assert hotspot[Path(loader['object']).name] == loader['objectSha256']
    assert java[Path(loader['canonicalizerObject']).name] == loader['canonicalizerObjectSha256']
    assert Path(loader['canonicalizerBaselineObject']).name not in java
    assert Path(loader['canonicalizerCompiledSource']).read_text(encoding='utf-8').removeprefix(
        '#define realpath ps4jvm_zero_native_realpath\n') == Path(loader['canonicalizerSource']).read_text(encoding='utf-8')
    original = Path(loader['baselineSource']).read_text(encoding='utf-8')
    generated = Path(loader['source']).read_text(encoding='utf-8')
    fixed_load = overlay.extract_function(generated, 'void ClassLoader::load_java_library()')
    assert 'CanonicalizeEntry = &JDK_Canonicalize;' in fixed_load
    assert 'dll_lookup(' not in fixed_load and 'vm_exit_during_initialization' not in fixed_load
    original_get = overlay.extract_function(original, 'char* ClassLoader::get_canonical_path(')
    fixed_get = overlay.extract_function(generated, 'char* ClassLoader::get_canonical_path(')
    stripped_get = re.sub(r'ps4jvm_zero_record_vm_phase\(\d+\);', '', fixed_get)
    assert re.sub(r'\s+', '', original_get) == re.sub(r'\s+', '', stripped_get)
    stripped = generated.removeprefix('#include "zero_runtime_config.h"\n#include "jdk_util.h"\n')
    stripped = re.sub(r'ps4jvm_zero_record_vm_phase\(\d+\);', '', stripped)
    old_load = overlay.extract_function(original, 'void ClassLoader::load_java_library()')
    stripped = overlay.replace_function(stripped, 'void ClassLoader::load_java_library()',
                                        old_load[old_load.index('{') + 1:old_load.rindex('}')])
    assert re.sub(r'\s+', '', original) == re.sub(r'\s+', '', stripped)
    functions = [overlay.extract_function(original, 'void* ClassLoader::dll_lookup('),
                 overlay.extract_function(original, 'void ClassLoader::load_java_library()').replace(
                     'ClassLoader::load_java_library()', 'ClassLoader::old_load_java_library()'),
                 fixed_load, fixed_get]
    typedef = next(line for line in original.splitlines() if line.startswith('typedef int (*canonicalize_fn_t)'))
    out = Path('D:/PS4-Java-Builds/zero-runtime/class-loader-reference-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True, exist_ok=False)
    fixture = out / 'class-loader-reference.cpp'
    fixture.write_text(FIXTURE.replace('@TYPEDEF@', typedef).replace('@FUNCTIONS@', '\n'.join(functions)), encoding='utf-8')
    injected = out / 'host-realpath.h'
    injected.write_text('#include <limits.h>\n#include <stdlib.h>\n#undef PATH_MAX\n#define PATH_MAX 4096\n'
                        '#undef alloca\n#define alloca __builtin_alloca\nchar* reference_realpath(const char*, char*);\n'
                        '#define realpath reference_realpath\n', encoding='utf-8')
    obj = out / 'canonicalize-reference.o'
    exe = out / 'class-loader-reference.exe'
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

    includes = [ROOT / 'native/openjdk'] + [builder.SOURCE / value for value in
                ('src/java.base/share/native/include', 'src/java.base/unix/native/include',
                 'src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava',
                 'src/hotspot/share/include', 'src/hotspot/os/posix/include')]
    include_args = [part for path in includes for part in ('-I', path)]
    # jdk_util.h's genuine declaration remains included; its unrelated JVM
    # declarations need unavailable POSIX socket headers on the Windows host.
    run([builder.LLVM / 'clang.exe', '-std=c11', '-O2', '-D_ALLBSD_SOURCE', '-D_JAVASOFT_JVM_H_', '-include', injected,
         *include_args, '-c', loader['canonicalizerSource'], '-o', obj], 'compile-exact-pinned-canonicalizer')
    run([builder.LLVM / 'clang++.exe', '-std=c++17', '-O2', '-static', '-D_JAVASOFT_JVM_H_', *include_args, fixture,
         report['builtinRegistry']['source'], obj, '-o', exe], 'link-real-binding-production-registry')
    passed = json.loads(run([exe], 'run-class-loader-reference'))
    linked = run([builder.LLVM / 'llvm-nm.exe', '--defined-only', '--extern-only', report['candidate']['path']], 'audit-target-exports')
    assert re.search(r'^\S+ T JDK_Canonicalize$', linked, re.MULTILINE)
    undefined = run([builder.LLVM / 'llvm-nm.exe', '--undefined-only', loader['object']], 'audit-loader-canonicalizer-reference')
    assert re.search(r'\bU JDK_Canonicalize$', undefined, re.MULTILINE)
    evidence = {'schema': 1, 'status': 'passed', 'sourceCommit': builder.PIN,
                'buildReport': {'path': str(report_path), 'sha256': builder.sha(report_path)},
                'builder': report['builder'], 'classLoaderBootstrap': loader,
                'originalFailureReproduced': True, 'originalMissingExport': 'JDK_Canonicalize',
                'originalLookupCode': passed['originalLookupCode'], 'originalLookupError': 'ENOENT',
                'originalFailurePath': 'ClassLoader.load_java_library -> ClassLoader.dll_lookup -> vm_exit_during_initialization',
                'actualCanonicalizerObjectInArchive': True, 'targetExportPresent': True,
                'loaderRelocationToActualExportVerified': True, 'canonicalizerEnosysFailureVerified': True,
                'boundaryChecksPassed': passed['passed'], 'commands': commands,
                'scope': 'Exact original/generated ClassLoader functions, actual immutable registry and unchanged pinned canonicalizer on Windows; injected filesystem resolver/resource allocator',
                'nativeSyscallsExecuted': False, 'jniVmCreated': False, 'javaExecuted': False, 'consoleTested': False}
    (ROOT / 'artifacts/openjdk-zero-class-loader-reference.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'originalFailureReproduced': True, 'boundaryChecksPassed': passed['passed']}))


if __name__ == '__main__':
    main()
