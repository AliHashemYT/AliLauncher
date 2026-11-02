"""Exercise the unchanged management C bodies through real host JNI/JMM.

Typed counting thunks register the actual 66 generated native methods. Only
four JVM entrypoints forward to the host JVM; the Orbis OS backend is not run.
"""
from datetime import datetime, timezone
import importlib.util, json, os, re, subprocess
from pathlib import Path
from build import ROOT, HERE, SOURCE, LLVM, JDK, binding

def main():
    report_path = ROOT / 'artifacts/java-management-native-reference-v1.json'
    assert not report_path.exists()
    out = Path('D:/PS4-Java-Builds/java-management-native-reference-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); inputs, commands = {}, []
    def bind(path, expected=None):
        row = binding(path)
        if expected: assert row['sha256'] == expected['sha256'], str(path)
        inputs[row['path']] = row; return row
    def run(command, name):
        command = list(map(str, command)); bind(command[0]); env = dict(os.environ)
        env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')
        for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'): env.pop(key, None)
        result = subprocess.run(command, capture_output=True, text=True, errors='replace', env=env, timeout=60)
        log = out / (name + '.log'); log.write_text(result.stdout + result.stderr)
        commands.append(dict(command=command, name=name, exitCode=result.returncode, log=bind(log)))
        assert result.returncode == 0, str(log)
        if '-H' in command:
            for line in result.stderr.splitlines():
                match = re.fullmatch(r'\.+ (.+)', line)
                if match: bind(match[1])
        return result.stdout
    bind(__file__); build_path = ROOT / 'artifacts/java-management-build-v1.json'; bind(build_path)
    build = json.loads(build_path.read_text())
    for row in build['inputs']: bind(row['path'], row)
    integration_path = ROOT / 'artifacts/java-management-runtime-v1.json'; bind(integration_path)
    integration = json.loads(integration_path.read_text())
    assert integration['managementPrivateStateSymbol'] == 'ps4java_management_vm_state'
    directory = Path(build['outputDirectory']); headers = directory / 'headers'
    methods, header_names = [], []
    pattern = r'Class:\s*(\S+)\s*\* Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);'
    for header in sorted(headers.glob('sun_management_*.h')):
        bind(header); header_names.append(header.name)
        for cls, name, descriptor, result, symbol, args in re.findall(pattern, header.read_text()):
            methods.append(dict(cls=cls.replace('_', '/'), name=name, descriptor=descriptor, result=result, symbol=symbol,
                arguments=[arg.strip() for arg in args.split(',')]))
    assert len(methods) == 66 and {m['symbol'] for m in methods} == set(build['nativeBindings']) - {'JNI_OnLoad_management'}
    flags = ['-std=c11', '-O1', '-g', '-DSTATIC_BUILD=1', '-DLIBRARY_NAME=management']
    include_dirs = [JDK / 'include', JDK / 'include/win32', headers, SOURCE / 'src/java.base/share/native/libjava',
        SOURCE / 'src/java.base/windows/native/libjava', SOURCE / 'src/hotspot/share/include',
        SOURCE / 'src/hotspot/os/windows/include', SOURCE / 'src/java.management/share/native/libmanagement']
    for path in include_dirs: flags += ['-I', path]
    objects = []
    for unit in build['commands']:
        if not unit['name'].startswith('compile-native-'): continue
        source = Path(unit['command'][unit['command'].index('-c') + 1]); obj = out / (source.stem + '.o')
        extra = ['-Djvm=ps4java_management_vm_state'] if source.name == 'management.c' else []
        run([LLVM / 'clang.exe', *flags, *extra, '-H', '-c', source, '-o', obj], 'host-native-' + source.stem); objects.append(obj)
    helper = ROOT / 'native/openjdk/prepare-source.py'; bind(helper)
    spec = importlib.util.spec_from_file_location('management_extract', helper)
    extract = importlib.util.module_from_spec(spec); spec.loader.exec_module(extract)
    util = SOURCE / 'src/java.base/share/native/libjava/jni_util.c'; bind(util)
    bodies = [extract.extract_function(util.read_text(), '\n' + name + '(JNIEnv *env,') for name in ('JNU_ThrowByName', 'JNU_ThrowInternalError')]
    bridge = '''#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include "jni.h"
#include "jni_util.h"
#include "jvm.h"
static FARPROC resolve(const char *name) {
    HMODULE module = GetModuleHandleA("jvm.dll");
    FARPROC pointer = module ? GetProcAddress(module, name) : NULL;
    if (!pointer) { fprintf(stderr, "Missing host JVM entrypoint: %s\\n", name); abort(); }
    return pointer;
}
JNIEXPORT void* JNICALL JVM_GetManagement(jint version) {
    typedef void* (JNICALL *Call)(jint); return ((Call)resolve("JVM_GetManagement"))(version);
}
JNIEXPORT jobjectArray JNICALL JVM_GetVmArguments(JNIEnv *env) {
    typedef jobjectArray (JNICALL *Call)(JNIEnv*); return ((Call)resolve("JVM_GetVmArguments"))(env);
}
JNIEXPORT jint JNICALL JVM_ActiveProcessorCount(void) {
    typedef jint (JNICALL *Call)(void); return ((Call)resolve("JVM_ActiveProcessorCount"))();
}
JNIEXPORT jobjectArray JNICALL JVM_GetAllThreads(JNIEnv *env, jclass cls) {
    typedef jobjectArray (JNICALL *Call)(JNIEnv*,jclass); return ((Call)resolve("JVM_GetAllThreads"))(env,cls);
}
'''
    bridge += '\n'.join('JNIEXPORT void JNICALL\n' + body for body in bodies)
    bridge += '\n' + '\n'.join('#include "' + name + '"' for name in header_names)
    bridge += '\nextern jint JNICALL JNI_OnLoad_management(JavaVM*,void*);\nstatic LONG counts[66];\n'
    for index, method in enumerate(methods):
        args = ', '.join(kind + ' a' + str(i) for i, kind in enumerate(method['arguments']))
        values = ', '.join('a' + str(i) for i in range(len(method['arguments'])))
        bridge += 'static ' + method['result'] + ' JNICALL count_' + str(index) + '(' + args + ') { InterlockedIncrement(&counts[' + str(index) + ']); '
        bridge += ('' if method['result'] == 'void' else 'return ') + method['symbol'] + '(' + values + '); }\n'
    bridge += '''JNIEXPORT jint JNICALL Java_ManagementNativeRunner_install(JNIEnv *env,jclass ignored) {
    JavaVM *vm = NULL;
    if ((*env)->GetJavaVM(env,&vm) != JNI_OK || !vm) return -1;
    if (JNI_OnLoad_management(vm,NULL) != JNI_VERSION_1_8 || (*env)->ExceptionCheck(env)) return -2;
    jint registered = 0;
'''
    for index, method in enumerate(methods):
        bridge += '{ jclass cls = (*env)->FindClass(env,"' + method['cls'] + '"); if(!cls || (*env)->ExceptionCheck(env)) return -3;\n'
        bridge += 'JNINativeMethod method = {"' + method['name'] + '","' + method['descriptor'] + '",(void*)&count_' + str(index) + '};\n'
        bridge += 'if ((*env)->RegisterNatives(env,cls,&method,1) != JNI_OK || (*env)->ExceptionCheck(env)) return -4; (*env)->DeleteLocalRef(env,cls); registered++; }\n'
    bridge += '''return registered;
}
JNIEXPORT jintArray JNICALL Java_ManagementNativeRunner_counts(JNIEnv *env,jclass ignored) {
    jint values[2] = {0,0};
    for (int i=0;i<66;i++) { LONG n=InterlockedCompareExchange(&counts[i],0,0); values[0]+=n; if(n)values[1]++; }
    jintArray out=(*env)->NewIntArray(env,2); if(out)(*env)->SetIntArrayRegion(env,out,0,2,values); return out;
}
'''
    bridge_path = out / 'host-jmm-bridge.c'; bridge_path.write_text(bridge); bind(bridge_path)
    obj = out / 'host-jmm-bridge.o'; run([LLVM / 'clang.exe', *flags, '-H', '-c', bridge_path, '-o', obj], 'compile-host-jmm-bridge'); objects.append(obj)
    library = out / 'management-reference.dll'
    run([LLVM / 'clang.exe', '-shared', '-o', library, *objects], 'link-host-management-library'); bind(library)
    java = out / 'ManagementNativeRunner.java'
    java.write_text('''public final class ManagementNativeRunner {
    static native int install(); static native int[] counts();
    public static void main(String[] args) throws Exception {
        // Initialize host management before rebinding; target initialization
        // remains a separate console gate.
        ManagementProbe.run();
        System.load(args[0]);
        int registered=install(); if(registered!=66)throw new AssertionError("native registration");
        int checks=ManagementProbe.run();
        // RuntimeMXBean caches several values after warmup. Exercise four
        // explicitly uncached heap queries before requiring native call counts.
        for(int i=0;i<4;i++) if(java.lang.management.ManagementFactory.getMemoryMXBean().getHeapMemoryUsage().getUsed()<0)throw new AssertionError("native heap query");
        int[] counts=counts();
        if(checks!=19 || counts.length!=2 || counts[0]<15 || counts[1]<8)throw new AssertionError("native calls checks="+checks+" counts="+java.util.Arrays.toString(counts));
        System.out.println("{\\"status\\":\\"passed\\",\\"checks\\":"+checks+",\\"registered\\":"+registered+",\\"nativeCalls\\":"+counts[0]+",\\"distinctNativeMethods\\":"+counts[1]+"}");
    }
}
'''); bind(java)
    run([JDK / 'bin/javac.exe', '-cp', directory / 'probe', '-d', out / 'classes', java], 'compile-native-runner')
    result = json.loads(run([JDK / 'bin/java.exe', '--limit-modules', 'java.base,jdk.unsupported,java.management',
        '--patch-module', 'java.management=' + str(directory / 'classes/java.management'), '-cp', str(out / 'classes') + os.pathsep + str(directory / 'probe'),
        'ManagementNativeRunner', library], 'run-real-management-native-bodies').splitlines()[-1])
    assert result['status'] == 'passed' and result['registered'] == 66
    report = dict(schema=1, status='passed_actual_management_native_bodies_with_host_jmm', outputDirectory=str(out), result=result,
        moduleBuild=binding(build_path), runtimeCandidate=binding(integration_path), library=binding(library), methods=methods,
        inputs=list(inputs.values()), commands=commands, consoleTested=False, nativePlay=False,
        scope='Real source-built management classes and unchanged native C bodies, with exact generated JNI descriptors and counting thunks, executed against the host JVM JMM implementation. Host management initializes before rebinding. Does not verify Orbis initialization, OS counters, GC backend or console threading.')
    report_path.write_text(json.dumps(report, indent=2) + '\n'); (out / 'report.json').write_bytes(report_path.read_bytes())
    print(json.dumps({**result, 'status':report['status'], 'report':str(report_path)}))

if __name__ == '__main__': main()
