#!/usr/bin/env python3
"""Execute unchanged pinned libzip C bodies with actual desktop Java17 JNI."""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile
import zlib

spec = importlib.util.spec_from_file_location('libzip_builder', Path(__file__).with_name('build.py'))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
ROOT, SOURCE, LLVM, JDK = builder.ROOT, builder.SOURCE, builder.LLVM, builder.JDK

PRELUDE = r'''
#include <jni.h>
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <vector>
extern "C" {
#include "jvm.h"
// The pinned C-only Windows I/O header names a jobject parameter `this`.
#define this this_object
#include "io_util_md.h"
#undef this
#include "zip_util.h"
#include "java_util_zip_Adler32.h"
#include "java_util_zip_CRC32.h"
#include "java_util_zip_Deflater.h"
#include "java_util_zip_Inflater.h"
jint JNICALL JNI_OnLoad_zip(JavaVM*,void*);
jint ZIP_CRC32(jint,const jbyte*,jint);
}
static HMODULE desktop_jvm;
static int diagnostic_print_calls;
// Desktop FILE* belongs to this executable's CRT. Never pass it into jvm.dll's
// different CRT. This fixture sink affects diagnostics only, not ZIP results.
extern "C" JNIEXPORT int jio_fprintf(FILE* stream,const char* format,...) {
 ++diagnostic_print_calls;va_list args;va_start(args,format);int count=vfprintf(stream,format,args);va_end(args);return count;
}
template<class T> T imported(const char* name) {
 T function=reinterpret_cast<T>(GetProcAddress(desktop_jvm,name));
 if(!function){fprintf(stderr,"Real desktop JVM export missing: %s\n",name);exit(21);}return function;
}
template<class T> T imported_java(const char* name) {
 HMODULE library=GetModuleHandleA("java.dll");
 T function=library?reinterpret_cast<T>(GetProcAddress(library,name)):nullptr;
 if(!function){fprintf(stderr,"Real desktop libjava export missing: %s\n",name);exit(24);}return function;
}
extern "C" JNIEXPORT WCHAR* getPrefixed(const WCHAR* path,int length) {
 return imported_java<decltype(&getPrefixed)>("getPrefixed")(path,length);
}
extern "C" JNIEXPORT jint handleRead(jlong fd,void* buf,jint length) {
 return imported_java<decltype(&handleRead)>("handleRead")(fd,buf,length);
}
extern "C" JNIEXPORT jlong JNICALL handleLseek(jlong fd,jlong offset,jint whence) {
 return imported_java<decltype(&handleLseek)>("handleLseek")(fd,offset,whence);
}
extern "C" JNIEXPORT void* JNICALL JVM_RawMonitorCreate() {
 return imported<decltype(&JVM_RawMonitorCreate)>("JVM_RawMonitorCreate")();
}
extern "C" JNIEXPORT void JNICALL JVM_RawMonitorDestroy(void* monitor) {
 imported<decltype(&JVM_RawMonitorDestroy)>("JVM_RawMonitorDestroy")(monitor);
}
extern "C" JNIEXPORT jint JNICALL JVM_RawMonitorEnter(void* monitor) {
 return imported<decltype(&JVM_RawMonitorEnter)>("JVM_RawMonitorEnter")(monitor);
}
extern "C" JNIEXPORT void JNICALL JVM_RawMonitorExit(void* monitor) {
 imported<decltype(&JVM_RawMonitorExit)>("JVM_RawMonitorExit")(monitor);
}
extern "C" JNIEXPORT char* JNICALL JVM_NativePath(char* path) {
 return imported<decltype(&JVM_NativePath)>("JVM_NativePath")(path);
}
static void require(bool condition,const char* message) {
 if(!condition){fprintf(stderr,"libzip fixture failure: %s\n",message);exit(22);}
}
static void no_exception(JNIEnv* env,const char* stage) {
 if(env->ExceptionCheck()){env->ExceptionDescribe();fprintf(stderr,"JNI stage: %s\n",stage);exit(23);}
}
'''

MAIN = r'''
int main(int argc,char** argv) {
 if(argc!=6)return 2;
 desktop_jvm=LoadLibraryA(argv[1]);require(desktop_jvm!=nullptr,"Load real desktop JVM");
 auto create=imported<jint (JNICALL *)(JavaVM**,void**,void*)>("JNI_CreateJavaVM");
 char classpath[4096];snprintf(classpath,sizeof(classpath),"-Djava.class.path=%s",argv[3]);
 JavaVMOption options[]={{const_cast<char*>("-Xint"),nullptr},{const_cast<char*>("-XX:+UnlockDiagnosticVMOptions"),nullptr},
 {const_cast<char*>("-XX:-UseCRC32Intrinsics"),nullptr},{const_cast<char*>("-XX:-UseAdler32Intrinsics"),nullptr},
 {classpath,nullptr},{const_cast<char*>("-Xmx48m"),nullptr}};
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=6;args.options=options;
 JavaVM* vm=nullptr;JNIEnv* env=nullptr;int create_code=create(&vm,reinterpret_cast<void**>(&env),&args);
 require(create_code==0&&vm&&env,"Actual JNI_CreateJavaVM");
 require(JNI_OnLoad_zip(vm,nullptr)==JNI_VERSION_1_8,"Actual static JNI_OnLoad_zip version");
 bool reject=!strcmp(argv[5],"rejected_signature");
 @BINDINGS@
 FILE* file=fopen(argv[2],"rb");require(file!=nullptr,"Open approved desktop test class");
 fseek(file,0,SEEK_END);long length=ftell(file);rewind(file);std::vector<jbyte> bytes(length);
 require(fread(bytes.data(),1,length,file)==static_cast<size_t>(length),"Read desktop class");fclose(file);
 jclass probe=env->DefineClass("LibzipDesktopProbe",nullptr,bytes.data(),length);no_exception(env,"Define desktop fixture");
 jmethodID run=env->GetStaticMethodID(probe,"run","(Ljava/lang/String;)I");no_exception(env,"Find run");
 jstring jar=env->NewStringUTF(argv[3]);int result=env->CallStaticIntMethod(probe,run,jar);no_exception(env,"Execute actual Java ZIP calls");
 @NATIVE_ZIP_TESTS@
 int initialized=0,ended=0;@CLEANUP_COUNTERS@
 require(initialized==ended,"Every allocated compression/decompression stream ended exactly once");
 int destroy=vm->DestroyJavaVM();require(destroy==0,"Actual DestroyJavaVM");
 printf("{\"status\":\"passed\",\"createCode\":%d,\"destroyCode\":%d,\"javaResult\":%d,\"streamsInitialized\":%d,\"streamsEnded\":%d,\"nativeZipCases\":7,\"desktopDiagnosticPrintCalls\":%d,\"nativeCalls\":{",create_code,destroy,result,initialized,ended,diagnostic_print_calls);
 @COUNTER_OUTPUT@
 puts("}}");return 0;
}
'''

NATIVE_ZIP = r'''
 char* message=nullptr;jzfile* zip=ZIP_Open(argv[3],&message);require(zip!=nullptr,"Actual ZIP_Open");
 jint size=0,name_length=0;jzentry* entry=ZIP_FindEntry(zip,"payload.bin",&size,&name_length);
 require(entry&&size==4096&&name_length==11,"Actual ZIP_FindEntry compressed payload");
 std::vector<unsigned char> decoded(size);std::vector<char> entry_name(name_length+1);
 require(ZIP_ReadEntry(zip,entry,decoded.data(),entry_name.data())==JNI_TRUE,"Actual ZIP_ReadEntry decompression");
 for(int n=0;n<size;++n)require(decoded[n]==static_cast<unsigned char>((n*19)^(n>>3)),"Native ZIP payload bytes");
 require(!strcmp(entry_name.data(),"payload.bin"),"Native ZIP entry name");
 require(ZIP_FindEntry(zip,"missing.bin",&size,&name_length)==nullptr,"Native missing ZIP entry");
 entry=ZIP_GetNextEntry(zip,0);require(entry!=nullptr,"Actual ZIP_GetNextEntry");ZIP_FreeEntry(zip,entry);ZIP_Close(zip);
 // Pinned findEND may reject a missing END record without an error string.
 zip=ZIP_Open(argv[4],&message);require(zip==nullptr,"Malformed native ZIP rejected");
 std::vector<unsigned char> output(4096);unsigned char invalid[]={255,255,255,0,17};message=nullptr;
 require(ZIP_InflateFully(invalid,sizeof(invalid),output.data(),output.size(),&message)==JNI_FALSE,"Malformed zlib-wrapped DEFLATE rejected");
 @RAW_PAYLOAD@
 message=nullptr;require(ZIP_InflateFully(raw_payload,sizeof(raw_payload),output.data(),output.size(),&message)==JNI_TRUE,"Actual ZIP_InflateFully");
 require(!memcmp(output.data(),decoded.data(),output.size()),"Zlib-wrapped inflate bytes");
 require(static_cast<unsigned>(ZIP_CRC32(0,reinterpret_cast<const jbyte*>(decoded.data()),decoded.size()))==@CRC@u,"Actual ZIP_CRC32");
'''


def main():
    report_path = ROOT / 'artifacts/libzip-native-build.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    if report['status'] != 'compiled_and_strict_linked' or not report['upstreamBodiesPreserved']:
        raise ValueError('Require compiled unchanged target libzip')
    inputs = {row['path']: builder.binding(row['path'], row['sha256']) for row in report['inputs']}

    def record(path, expected=None):
        item = builder.binding(path, expected)
        inputs[item['path']] = item
        return item

    build_binding = record(report_path)
    record(__file__)
    java_path = Path(__file__).with_name('LibzipDesktopProbe.java')
    record(java_path)
    for row in report['units']:
        record(row['object']['path'], row['object']['sha256'])
    record(report['archive']['path'], report['archive']['sha256'])
    record(report['candidate']['path'], report['candidate']['sha256'])
    for row in report['generatedHeaders']:
        record(row['path'], row['sha256'])
    record(report['generatedConstantHeader']['path'], report['generatedConstantHeader']['sha256'])
    record(JDK / 'bin/server/jvm.dll')
    record(JDK / 'bin/java.dll')
    for name in ('jni.h', 'win32/jni_md.h'):
        record(JDK / 'include' / name)
    out = Path('D:/PS4-Java-Builds/libzip-desktop') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    commands = []
    env = dict(os.environ)
    env['PATH'] = str(LLVM) + os.pathsep + str(JDK / 'bin') + os.pathsep + env.get('PATH', '')
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)

    def run(command, name):
        command = list(map(str, command))
        process = subprocess.run(command, env=env, capture_output=True, text=True, errors='replace', timeout=60)
        log = out / (name + '.log')
        log.write_text(process.stdout + process.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': process.returncode, 'log': str(log)})
        if process.returncode:
            raise RuntimeError(name + ' failed: ' + str(log))
        return process.stdout

    def pinned_record(path):
        path = Path(path)
        relative = path.relative_to(SOURCE).as_posix()
        data = path.read_bytes().replace(b'\r\n', b'\n')
        actual = builder.hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        expected = run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', SOURCE,
                        'rev-parse', builder.PIN + ':' + relative], 'verify-pinned-' + path.name).strip()
        if expected != actual:
            raise ValueError('Desktop support body/header differs from pinned source: ' + relative)
        return {**record(path), 'gitBlob': actual}

    record(LLVM / 'clang.exe')
    record(LLVM / 'clang++.exe')
    record(ROOT / 'native/openjdk/prepare-source.py')

    generated = Path(report['generatedHeaders'][0]['path']).parent
    includes = [JDK / 'include', JDK / 'include/win32', generated, ROOT / '.deps/zlib-1.3.2',
                *[SOURCE / path for path in ('src/java.base/share/native/libjava', 'src/java.base/windows/native/libjava',
                 'src/java.base/share/native/libzip', 'src/hotspot/share/include', 'src/hotspot/os/windows/include')]]
    pinned_record(SOURCE / 'src/hotspot/os/windows/include/jvm_md.h')
    pinned_record(SOURCE / 'src/java.base/windows/native/libjava/io_util_md.h')
    pinned_record(SOURCE / 'src/java.base/windows/native/libjava/jlong_md.h')
    flags = ['-std=c11', '-O1', '-g', '-DSTATIC_BUILD=1', '-DLIBRARY_NAME=zip']
    for directory in includes:
        flags += ['-I', directory]
    objects = []
    for unit in report['units']:
        source = Path(unit['source']['path'])
        obj = out / (source.stem + '.o')
        run([LLVM / 'clang.exe', *flags, '-c', source, '-o', obj], 'desktop-compile-' + source.stem)
        objects.append(obj)
    # Complete upstream JNU exception bodies, with real JNI exception creation.
    # The production target instead links these same full helpers from libjava.
    overlay_spec = importlib.util.spec_from_file_location('libzip_extract', ROOT / 'native/openjdk/prepare-source.py')
    overlay = importlib.util.module_from_spec(overlay_spec)
    overlay_spec.loader.exec_module(overlay)
    helper_path = SOURCE / 'src/java.base/share/native/libjava/jni_util.c'
    helper_binding = pinned_record(helper_path)
    text = helper_path.read_text(encoding='utf-8')
    helpers = []
    for name in ('JNU_ThrowByName', 'JNU_ThrowOutOfMemoryError', 'JNU_ThrowIllegalArgumentException', 'JNU_ThrowInternalError'):
        function = overlay.extract_function(text, '\n' + name + '(JNIEnv *env,')
        helpers.append('JNIEXPORT void JNICALL\n' + function)
    error_path = SOURCE / 'src/java.base/windows/native/libjava/jni_util_md.c'
    error_binding = pinned_record(error_path)
    error_text = error_path.read_text(encoding='utf-8')
    for name, returns, args in (('getLastErrorString', 'size_t', 'char *buf,'), ('getErrorString', 'int', 'int err,')):
        helpers.append('JNIEXPORT ' + returns + ' JNICALL\n' + overlay.extract_function(error_text, '\n' + name + '(' + args))
    helper_source = out / 'complete-pinned-exception-helpers.c'
    helper_source.write_text('#include <windows.h>\n#include <errno.h>\n#include <string.h>\n#include "jni.h"\n#include "jni_util.h"\n' + '\n'.join(helpers), encoding='utf-8')
    helper_obj = out / 'jni-exception-helpers.o'
    run([LLVM / 'clang.exe', *flags, '-c', helper_source, '-o', helper_obj], 'desktop-compile-pinned-exception-helpers')
    objects.append(helper_obj)
    zlib_sources = ('adler32', 'compress', 'crc32', 'deflate', 'infback', 'inffast', 'inflate', 'inftrees', 'trees', 'uncompr', 'zutil')
    for name in zlib_sources:
        source = ROOT / '.deps/zlib-1.3.2' / (name + '.c')
        record(source)
        obj = out / ('zlib-' + name + '.o')
        run([LLVM / 'clang.exe', '-O1', '-g', '-I', source.parent, '-c', source, '-o', obj], 'desktop-compile-zlib-' + name)
        objects.append(obj)
    class_source = out / 'LibzipClasspathPayload.java'
    class_source.write_text('public class LibzipClasspathPayload { public static int value() { return 1281729; } }\n', encoding='utf-8')
    classes = out / 'classes'
    run([JDK / 'bin/javac.exe', '-source', '17', '-target', '17', '-d', classes, java_path, class_source], 'compile-desktop-java-fixtures')
    payload = bytes(((i * 19) ^ (i >> 3)) & 255 for i in range(4096))
    jar = out / 'compressed-fixture.jar'
    with zipfile.ZipFile(jar, 'w', compression=zipfile.ZIP_DEFLATED) as fixture:
        fixture.writestr('payload.bin', payload)
        fixture.writestr('LibzipClasspathPayload.class', (classes / 'LibzipClasspathPayload.class').read_bytes())
    malformed = out / 'malformed.jar'
    malformed.write_bytes(b'not a ZIP: bounded malformed input\0')
    wrappers, tables, cleanup, output = [], [], [], []
    inventory = []
    for header in report['generatedHeaders']:
        header_text = Path(header['path']).read_text(encoding='utf-8')
        methods = re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);', header_text)
        if not methods:
            raise ValueError('Cannot parse exact generated JNI signatures')
        classname = Path(header['path']).stem.removeprefix('java_util_zip_')
        rows = []
        for method, signature, returns, symbol, arguments in methods:
            types = [part.strip() for part in arguments.split(',')]
            params = ','.join(kind + ' a' + str(n) for n, kind in enumerate(types))
            args = ','.join('a' + str(n) for n in range(len(types)))
            wrappers.append('static int calls_' + symbol + ';\nstatic ' + returns + ' JNICALL counted_' + symbol + '(' + params + ') { ++calls_' + symbol + '; ' + ('return ' if returns != 'void' else '') + symbol + '(' + args + '); }')
            rows.append('{const_cast<char*>("' + method + '"),const_cast<char*>("' + signature + '"),reinterpret_cast<void*>(&counted_' + symbol + ')}')
            output.append('printf("' + (',' if output else '') + '\\"' + symbol + '\\":%d",calls_' + symbol + ');')
            if classname in ('Deflater', 'Inflater') and method in ('init', 'end'):
                cleanup.append(('initialized' if method == 'init' else 'ended') + '+=calls_' + symbol + ';')
            inventory.append({'class': 'java/util/zip/' + classname, 'method': method, 'signature': signature, 'symbol': symbol})
        table = 'methods_' + classname
        tables.append('jclass class_' + classname + '=env->FindClass("java/util/zip/' + classname + '");no_exception(env,"Initialize bootstrap ZIP class");\nJNINativeMethod ' + table + '[]={' + ','.join(rows) + '};')
        if classname == 'Deflater':
            tables.append('if(reject){' + table + '[0].signature=const_cast<char*>("(I)J");int code=env->RegisterNatives(class_Deflater,' + table + ',sizeof(' + table + ')/sizeof(' + table + '[0]));require(code!=0&&env->ExceptionCheck(),"Actual bad JNI signature rejected");env->ExceptionClear();int destroy=vm->DestroyJavaVM();require(destroy==0,"Destroy after rejected signature");puts("{\\"status\\":\\"passed\\",\\"signatureRejected\\":true,\\"destroyCode\\":0}");return 0;}')
        tables.append('require(env->RegisterNatives(class_' + classname + ',' + table + ',sizeof(' + table + ')/sizeof(' + table + '[0]))==0,"Actual RegisterNatives");no_exception(env,"Register actual libzip natives");')
        if classname == 'Inflater':
            tables.append('counted_Java_java_util_zip_Inflater_initIDs(env,class_Inflater);no_exception(env,"Actual pinned Inflater field IDs");')
    if len(inventory) != 27 or sorted(row['symbol'] for row in inventory) != report['jniExports']:
        raise ValueError('Typed JNI fixture inventory differs from actual target exports')
    compressor = zlib.compressobj(wbits=15)
    raw = compressor.compress(payload) + compressor.flush()
    native_zip = NATIVE_ZIP.replace('@RAW_PAYLOAD@', 'unsigned char raw_payload[]={' + ','.join(map(str, raw)) + '};').replace('@CRC@', str(zlib.crc32(payload)))
    main_text = MAIN.replace('@BINDINGS@', '\n'.join(tables)).replace('@NATIVE_ZIP_TESTS@', native_zip).replace('@CLEANUP_COUNTERS@', ''.join(cleanup)).replace('@COUNTER_OUTPUT@', '\n'.join(output))
    cpp = out / 'actual-jni-libzip.cpp'
    cpp.write_text(PRELUDE + '\n'.join(wrappers) + main_text, encoding='utf-8')
    cpp_flags = ['-std=c++17', '-O1', '-g', '-static']
    for directory in includes:
        cpp_flags += ['-I', directory]
    exe = out / 'actual-jni-libzip.exe'
    run([LLVM / 'clang++.exe', *cpp_flags, cpp, *objects, '-o', exe], 'link-real-desktop-jni-libzip')
    def execution_result(command, name):
        lines = [line for line in run(command, name).splitlines() if line.startswith('{')]
        if len(lines) != 1:
            raise ValueError('Missing unique actual execution JSON: ' + name)
        return json.loads(lines[0])

    result = execution_result([exe, JDK / 'bin/server/jvm.dll', classes / 'LibzipDesktopProbe.class', jar, malformed, 'success'], 'execute-real-jni-libzip')
    if result['javaResult'] != 17 or result['streamsInitialized'] != result['streamsEnded'] or result['streamsInitialized'] < 25:
        raise ValueError('Compression result or native resource cleanup failure')
    if result['desktopDiagnosticPrintCalls'] != 0:
        raise ValueError('Desktop diagnostics shim unexpectedly entered the result proof')
    uncovered = [name for name, calls in result['nativeCalls'].items() if not calls]
    if uncovered:
        raise ValueError('Actual JNI wrappers not executed: ' + ','.join(uncovered))
    rejected = execution_result([exe, JDK / 'bin/server/jvm.dll', classes / 'LibzipDesktopProbe.class', jar, malformed, 'rejected_signature'], 'execute-rejected-signature')
    if not rejected.get('signatureRejected') or rejected['destroyCode'] != 0:
        raise ValueError('Wrong JNI signature/cleanup not rejected')
    for item in inputs.values():
        builder.binding(item['path'], item['sha256'])
    evidence = {'schema': 1, 'status': 'passed', 'sourceCommit': builder.PIN, 'inputs': list(inputs.values()),
                'buildReport': build_binding, 'targetArchive': report['archive'], 'targetCandidate': report['candidate'],
                'commands': commands, 'desktopJvm': record(JDK / 'bin/server/jvm.dll'), 'jniBindings': inventory,
                'actualExecution': result, 'rejectedSignature': rejected, 'desktopFixtureJar': builder.binding(jar),
                'pinnedExceptionHelpersSource': helper_binding, 'pinnedExceptionHelperBodiesPreserved': True,
                'pinnedDesktopErrorHelpersSource': error_binding, 'desktopDiagnosticSinkExecuted': False,
                'all27ActualJniWrappersExecuted': True, 'arrayAndDirectBufferCombinationsVerified': True,
                'wrappedAndRawDeflateVerified': True, 'dictionaryRoundTripAndWrongDictionaryVerified': True,
                'malformedAndTruncatedStreamsRejected': True, 'allInitializedNativeStreamsEnded': True,
                'explicitDoubleEndIdempotent': True, 'actualNativeZipReaderExecuted': True,
                'compressedClasspathClassExecutedOnDesktop': True, 'actualStaticOnLoadVersionVerified': True,
                'rejectedJniSignatureVerified': True, 'allBoundInputsUnchangedAfterTests': True,
                'consoleTested': False, 'targetJniExecuted': False,
                'scope': 'Actual desktop JVM JNI execution of unchanged pinned libzip units and zlib1.3.2; counted typed forwarding registrations, real JVM raw monitors; no target VM or Orbis execution'}
    path = ROOT / 'artifacts/libzip-native-reference.json'
    text = json.dumps(evidence, indent=2) + '\n'
    path.write_text(text, encoding='utf-8')
    (out / 'test-report.json').write_text(text, encoding='utf-8')
    print(json.dumps({'status': 'passed', 'executedJniExports': 27, 'javaCases': 17, 'nativeZipCases': 7,
                      'nativeStreamsEnded': result['streamsEnded'], 'consoleTested': False, 'report': str(path)}))


if __name__ == '__main__':
    main()
