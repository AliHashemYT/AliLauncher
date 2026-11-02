#!/usr/bin/env python3
"""Bind exact pinned static-libzip loading contracts and remaining barriers."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess

spec = importlib.util.spec_from_file_location('libzip_build', Path(__file__).with_name('build.py'))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
ROOT, SOURCE, PIN = build.ROOT, build.SOURCE, build.PIN


def main():
    inputs = [build.binding(__file__)]

    def pinned(relative):
        path = SOURCE / relative
        data = path.read_bytes().replace(b'\r\n', b'\n')
        digest = build.hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        expected = subprocess.run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE),
                                   'rev-parse', PIN + ':' + relative], check=True, capture_output=True, text=True).stdout.strip()
        if digest != expected:
            raise ValueError('Pinned load contract changed: ' + relative)
        item = {**build.binding(path), 'gitBlob': digest}
        inputs.append(item)
        return path.read_text(encoding='utf-8'), item

    def report(name):
        path = ROOT / ('artifacts/' + name)
        item = build.binding(path)
        inputs.append(item)
        return json.loads(path.read_text(encoding='utf-8')), item

    target, target_binding = report('libzip-native-build.json')
    desktop, desktop_binding = report('libzip-native-reference.json')
    if target['status'] != 'compiled_and_strict_linked' or desktop['status'] != 'passed' or desktop['buildReport'] != target_binding:
        raise ValueError('Require matching target/desktop receipts')
    for row in [*target['inputs'], *desktop['inputs']]:
        build.binding(row['path'], row['sha256'])
    classloader, classloader_binding = pinned('src/hotspot/share/classfile/classLoader.cpp')
    begin = classloader.index('void ClassLoader::load_zip_library()')
    end = classloader.index('void ClassLoader::load_jimage_library()', begin)
    actual_raw = re.findall(r'dll_lookup\(handle, "([^"]+)"', classloader[begin:end])
    raw = {'ZIP_Open': 'jzfile* (const char*, char**)', 'ZIP_Close': 'void (jzfile*)',
           'ZIP_FindEntry': 'jzentry* (jzfile*, const char*, jint*, jint*)',
           'ZIP_ReadEntry': 'jboolean (jzfile*, jzentry*, unsigned char*, char*)',
           'ZIP_GetNextEntry': 'jzentry* (jzfile*, jint)', 'ZIP_CRC32': 'jint (jint, const jbyte*, jint)'}
    if actual_raw != list(raw):
        raise ValueError('Pinned HotSpot raw ZIP lookup inventory changed')
    zip_header, zip_header_binding = pinned('src/java.base/share/native/libzip/zip_util.h')
    zip_body, zip_body_binding = pinned('src/java.base/share/native/libzip/zip_util.c')
    crc_body, crc_body_binding = pinned('src/java.base/share/native/libzip/CRC32.c')
    jni_util, jni_util_binding = pinned('src/java.base/share/native/libjava/jni_util.h')
    if 'DEF_STATIC_JNI_OnLoad' not in zip_body or 'return JNI_VERSION_1_8;' not in jni_util:
        raise ValueError('Pinned static load hook differs')
    native_libraries, native_libraries_binding = pinned('src/java.base/share/native/libjava/NativeLibraries.c')
    java_libraries, java_libraries_binding = pinned('src/java.base/share/classes/jdk/internal/loader/NativeLibraries.java')
    zip_utils, zip_utils_binding = pinned('src/java.base/share/classes/java/util/zip/ZipUtils.java')
    zip_file, zip_file_binding = pinned('src/java.base/share/classes/java/util/zip/ZipFile.java')
    url_path, url_path_binding = pinned('src/java.base/share/classes/jdk/internal/loader/URLClassPath.java')
    if 'BootLoader.loadLibrary("zip")' not in zip_utils or 'Files.readAttributes(builtInFS.getPath(file.getPath())' not in zip_file:
        raise ValueError('Pinned Java ZIP dependency path changed')
    if re.search(r'\bnative\s+(?:void|int|long|boolean|byte|Object|String)\s+\w+\s*\(', zip_file):
        raise ValueError('Unexpected JNI native in pinned Java17 ZipFile')
    if 'String name = findBuiltinLib(file.getName());' not in java_libraries or '(isBuiltin && jniVersion < JNI_VERSION_1_8)' not in native_libraries:
        raise ValueError('Pinned builtin-native load contract changed')
    evidence = {'schema': 1, 'status': 'audited', 'sourceCommit': PIN, 'inputs': inputs,
        'targetBuildReport': target_binding, 'desktopReferenceReport': desktop_binding,
        'jniBindings': desktop['jniBindings'], 'jniBindingCount': 27,
        'staticOnLoad': {'symbol': 'JNI_OnLoad_zip', 'signature': 'jint JNICALL (JavaVM*, void*)',
            'returnedVersion': 'JNI_VERSION_1_8', 'registersNatives': False,
            'definition': zip_body_binding, 'macroDeclaration': jni_util_binding},
        'nextJniTableCount': 246, 'addedJniTableEntries': 28,
        'javaLoadPath': 'Adler32/CRC32/Inflater/Deflater -> ZipUtils.loadLibrary -> BootLoader.loadLibrary("zip") -> NativeLibraries.findBuiltinLib -> process JNI_OnLoad_zip',
        'builtinZipCanonicalizationRequired': False,
        'builtinZipCanonicalizationReason': 'findBuiltinLib success precedes and skips non-builtin File.getCanonicalPath',
        'rawHotSpotZipSymbols': raw, 'rawHotSpotZipCaller': classloader_binding,
        'rawZipHeader': zip_header_binding, 'rawCrcDefinition': crc_body_binding,
        'rawZipSymbolsAreJniTableEntries': False,
        'rawZipIntegrationDeferred': True,
        'futureImageInflateSymbol': {'symbol': 'ZIP_InflateFully', 'signature': 'jboolean (void*, jlong, void*, jlong, char**)',
            'inputFraming': 'zlib wrapped DEFLATE (MAX_WBITS), not a raw ZIP entry stream'},
        'javaZipFileHasNativeMethods': False, 'javaZipFileNioAttributesRequired': True,
        'javaZipFileFileAccess': 'Files.readAttributes -> BasicFileAttributes/fileKey -> RandomAccessFile',
        'javaZipFileDependencySource': zip_file_binding,
        'hotSpotJarPathCanonicalizationRequired': '(CanonicalizeEntry)(os::native_path(orig_copy), canonical_path, JVM_MAXPATHLEN)' in classloader,
        'directoryUrlCanonicalizationRequired': 'getCanonicalFile()' in url_path,
        'remainingBarriers': ['Orbis NIO BasicFileAttributes / UnixNativeDispatcher metadata ABI for Java ZipFile',
            'Real JDK_Canonicalize backend for native HotSpot classpath JAR paths and Java URL directory paths',
            'Separate raw ZIP library load/lookup routing and native file ABI validation before HotSpot ZIP classpath use'],
        'recommendedNextConsoleScope': '246-entry immutable JNI table, exact JNI_OnLoad_zip and 27 compression/checksum JNI exports; bounded Java compression, malformed data, dictionary/reset/cleanup only',
        'consoleTested': False, 'targetJniExecuted': False,
        'scope': 'Source and receipt audit only; archive/classpath target integration deferred'}
    for item in inputs:
        build.binding(item['path'], item['sha256'])
    path = ROOT / 'artifacts/libzip-native-integration.json'
    path.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'audited', 'jniEntriesToAdd': 28, 'rawHotSpotZipSymbols': len(raw), 'report': str(path)}))


if __name__ == '__main__':
    main()
