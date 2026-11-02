#!/usr/bin/env python3
"""Execute exact approved probe bytecode and production JNI stages on desktop17.

The desktop JVM is a labelled fixture. JNI callback bodies, post-create stage
control flow, and JSON formatter come from the actual production source.
Mutated Java classes test rejection/cleanup; none is a console deliverable.
"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
JDK = ROOT / '.deps/jdk-17.0.16+8'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def binding(path, expected=None):
    path = Path(path).resolve()
    actual = sha(path)
    if expected is not None and expected != actual:
        raise ValueError('Bound input changed: ' + str(path))
    return {'path': str(path), 'sha256': actual}


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PRELUDE = r'''
#include "zero_bootstrap_probe.h"
#include <jni.h>
#include <windows.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static Ps4jvmZeroBootstrapReport* active_report;
static int live_workers = -1;
static int non_daemon_stress_workers;
static int stalled_callback_interrupted;
static const char* file_directory;
static void mark(const char*) {}
struct Ps4jvmZeroRuntimeReport {
 unsigned stage,vm_phase;
 unsigned long long vm_page_bytes,polling_allocation_bytes,polling_reserved_address;
 int polling_bad_protect_code,polling_good_protect_code;
 int mapping_code,signal_code,jump_code,posix_signals_code,minimum_stack_code,image_map_code,image_unmap_code;
 unsigned long long image_mapped_bytes;
 int canonicalizer_resolve_code,canonicalizer_native_errno,canonicalizer_module_id,canonicalizer_adapter_code;
 unsigned canonicalizer_native_calls,canonicalizer_native_returned,canonicalizer_native_succeeded;
 unsigned long long canonicalizer_backend_address;
};
static void ps4jvm_get_zero_runtime_report(Ps4jvmZeroRuntimeReport* report) { *report={}; }
static int live_stress_workers(JNIEnv* env) {
 jclass threads=env->FindClass("java/lang/Thread");
 jmethodID all=env->GetStaticMethodID(threads,"getAllStackTraces","()Ljava/util/Map;");
 jobject map=env->CallStaticObjectMethod(threads,all);
 jclass maps=env->FindClass("java/util/Map");
 jobject keys=env->CallObjectMethod(map,env->GetMethodID(maps,"keySet","()Ljava/util/Set;"));
 jclass sets=env->FindClass("java/util/Set");
 jobject iterator=env->CallObjectMethod(keys,env->GetMethodID(sets,"iterator","()Ljava/util/Iterator;"));
 jclass iterators=env->FindClass("java/util/Iterator");
 jmethodID has_next=env->GetMethodID(iterators,"hasNext","()Z");
 jmethodID next=env->GetMethodID(iterators,"next","()Ljava/lang/Object;");
 jmethodID name=env->GetMethodID(threads,"getName","()Ljava/lang/String;");
 jmethodID daemon=env->GetMethodID(threads,"isDaemon","()Z");
 int count=0;
 while(env->CallBooleanMethod(iterator,has_next)) {
   jobject thread=env->CallObjectMethod(iterator,next);
   jstring thread_name=static_cast<jstring>(env->CallObjectMethod(thread,name));
   const char* chars=env->GetStringUTFChars(thread_name,nullptr);
   if(chars&&!strncmp(chars,"ps4-java-stress-",16)) {
     ++count;if(!env->CallBooleanMethod(thread,daemon))++non_daemon_stress_workers;
   }
   if(chars)env->ReleaseStringUTFChars(thread_name,chars);
   env->DeleteLocalRef(thread_name);env->DeleteLocalRef(thread);
 }
 if(env->ExceptionCheck()){env->ExceptionClear();return -2;}
 env->DeleteLocalRef(iterator);env->DeleteLocalRef(keys);env->DeleteLocalRef(map);
 env->DeleteLocalRef(threads);env->DeleteLocalRef(maps);env->DeleteLocalRef(sets);env->DeleteLocalRef(iterators);
 return count;
}
'''

STALLED_CALLBACK = r'''
// Injected desktop stall: keep executing native code until Java timeout cleanup
// interrupts this worker, or until a bounded 800ms fixture deadline expires.
// A Java monitor held across this call prevents the coordinator interrupt.
static jlong JNICALL stalled_stress_round_trip(JNIEnv* env,jclass cls,jint worker,jint iteration,jlong value,jbyteArray payload) {
 jclass threads=env->FindClass("java/lang/Thread");
 jobject self=env->CallStaticObjectMethod(threads,env->GetStaticMethodID(threads,"currentThread","()Ljava/lang/Thread;"));
 jmethodID interrupted=env->GetMethodID(threads,"isInterrupted","()Z");
 for(unsigned attempt=0;attempt<400;++attempt) {
   if(env->CallBooleanMethod(self,interrupted)){stalled_callback_interrupted=1;break;}
   Sleep(2);
 }
 env->DeleteLocalRef(self);env->DeleteLocalRef(threads);
 return native_stress_round_trip(env,cls,worker,iteration,value,payload);
}
'''


MAIN = r'''
int main(int argc,char** argv) {
 if(argc!=5)return 2;
 FILE* input=fopen(argv[1],"rb");if(!input)return 3;
 if(fseek(input,0,SEEK_END))return 4;long class_length=ftell(input);rewind(input);
 unsigned char class_bytes[32768];
 if(class_length<=0||class_length>static_cast<long>(sizeof(class_bytes))||
    fread(class_bytes,1,class_length,input)!=static_cast<size_t>(class_length))return 5;
 fclose(input);file_directory=argv[3];
 HMODULE library=LoadLibraryA(argv[2]);if(!library)return 6;
 using CreateVm=jint (JNICALL *)(JavaVM**,void**,void*);
 auto create=reinterpret_cast<CreateVm>(GetProcAddress(library,"JNI_CreateJavaVM"));
 if(!create)return 7;
 JavaVMOption options[]={{const_cast<char*>("-Xms8m"),nullptr},{const_cast<char*>("-Xmx32m"),nullptr},
                       {const_cast<char*>("-XX:+UseSerialGC"),nullptr}};
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=3;args.options=options;
 JavaVM* vm=nullptr;JNIEnv* env=nullptr;
 Ps4jvmZeroBootstrapReport report={};Ps4jvmZeroBootstrapReport* r=&report;
 r->code=r->arithmetic_code=r->callback_code=r->thread_code=r->file_code=r->gc_code=r->stress_code=r->destroy_code=ENOSYS;
 r->attempted=1;r->create_code=create(&vm,reinterpret_cast<void**>(&env),&args);r->create_returned=1;
 r->vm_present=vm!=nullptr;r->env_present=env!=nullptr;
 if(r->create_code!=JNI_OK||!vm||!env)return 8;
 active_report=r;
 @STAGES@
 active_report=nullptr;
 fputs("{\"desktopFixture\":true",stdout);ps4jvm_zero_bootstrap_json(stdout,r);
 printf(",\"liveStressWorkersBeforeDestroy\":%d,\"nonDaemonStressWorkersBeforeDestroy\":%d,\"stalledCallbackCoordinatorInterruptObserved\":%s}\n",
        live_workers,non_daemon_stress_workers,stalled_callback_interrupted?"true":"false");
 return 0;
}
'''


def main():
    report_path = ROOT / 'artifacts/openjdk-runtime-image-bootstrap-probe.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    if report['status'] != 'compiled' or report['expectedGcProofReturn'] != 7 or report['expectedSynchronizationStressReturn'] != 1108823318528:
        raise ValueError('Missing the approved 1.27 probe compile receipt')
    if len(report['classFiles']) != 1:
        raise ValueError('Direct probe must remain exactly one classfile')
    inputs = [binding(report_path), binding(report['source']['path'], report['source']['sha256']),
              binding(report['builder']['path'], report['builder']['sha256']), binding(__file__),
              binding(report['archive']['path'], report['archive']['sha256']),
              binding(report['classFiles'][0]['path'], report['classFiles'][0]['sha256']),
              binding(JDK / 'bin/server/jvm.dll'), binding(JDK / 'bin/javac.exe')]
    native = ROOT / 'native/openjdk/zero_bootstrap_probe.cpp'
    header = ROOT / 'native/openjdk/zero_bootstrap_probe.h'
    inputs += [binding(native), binding(header)]
    text = native.read_text(encoding='utf-8')
    java = Path(report['source']['path']).read_text(encoding='utf-8')
    builder = load_module('probe_bytecode_builder', Path(report['builder']['path']))
    builder.validate_gc_proof_source(java)
    fake_gc = java.replace('WeakReference<byte[]> target = createWeakTarget(queue);',
                           'WeakReference<byte[]> target = createWeakTarget(queue); target.clear(); target.enqueue();')
    try:
        builder.validate_gc_proof_source(fake_gc)
        raise AssertionError('Manual clear/enqueue fake proof was accepted')
    except RuntimeError:
        manual_fake_rejected = True
    overlay = load_module('stress_extract', ROOT / 'native/openjdk/prepare-source.py')
    callbacks = '\n'.join(overlay.extract_function(text, signature) for signature in (
        'bool exception(', 'jlong JNICALL native_round_trip(', 'jlong JNICALL native_stress_round_trip('))
    stages = text[text.index('    mark("Zero define verified Java probe");'):text.index('    active_report=nullptr;active_stage=nullptr;return r->code;')]
    if stages.count('sizeof(class_bytes)') != 1 or stages.count('"/data/ps4java"') != 1:
        raise ValueError('Actual post-create stage extraction anchors changed')
    stages = stages.replace('sizeof(class_bytes)', 'class_length').replace('"/data/ps4java"', 'file_directory')
    stages = stages.replace('    r->destroy_attempted=1;', '    live_workers=live_stress_workers(env);\n    r->destroy_attempted=1;', 1)
    formatter = text[text.index('extern "C" void ps4jvm_zero_bootstrap_json'):]
    out = ROOT / 'build/openjdk-java-stress-reference' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    commands = []
    env = dict(os.environ)
    env['PATH'] = str(JDK / 'bin') + os.pathsep + str(LLVM) + os.pathsep + env.get('PATH', '')
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)

    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=30)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)})
        if result.returncode:
            raise RuntimeError(name + ' failed with exit ' + str(result.returncode) + ': ' + str(log))
        return result.stdout

    def harness(name, stage_text):
        cpp = out / (name + '.cpp')
        cpp.write_text(PRELUDE + callbacks + '\n' + STALLED_CALLBACK + '\n' + formatter + '\n' + MAIN.replace('@STAGES@', stage_text), encoding='utf-8')
        exe = out / (name + '.exe')
        run([LLVM / 'clang++.exe', '-std=c++17', '-O1', '-static', '-Wformat', '-Werror=format',
             '-I', header.parent, '-I', JDK / 'include', '-I', JDK / 'include/win32', cpp, '-o', exe], 'compile-' + name)
        return exe

    executable = harness('production-jni-stages', stages)
    wrong_signature = stages.replace('const_cast<char*>("(IIJ[B)J")', 'const_cast<char*>("(I[B)J")')
    if wrong_signature == stages:
        raise ValueError('Stress registration signature anchor changed')
    invalid_registration = harness('rejected-stress-jni-signature', wrong_signature)
    stalled_stages = stages.replace('reinterpret_cast<void*>(&native_stress_round_trip)',
                                    'reinterpret_cast<void*>(&stalled_stress_round_trip)')
    if stalled_stages == stages:
        raise ValueError('Stress callback registration function anchor changed')
    stalled_callback = harness('injected-stalled-native-callback', stalled_stages)
    classes = {'success': Path(report['classFiles'][0]['path'])}
    variants = {
        'zip_bad_result': [('return 127;', 'return 63;')],
        'zip_bad_crc': [('2168770884L', '2168770885L')],
        'gc_bad_result': [('return 7;', 'return 3;')],
        'gc_target_retained': [('private static volatile int threadResult;',
                               'private static volatile int threadResult; private static volatile Object retainedForFailure;'),
                              ('target[0] = 91;', 'target[0] = 91; retainedForFailure = target;')],
        'stress_bad_result': [('return total[0];', 'return total[0] + 1;')],
        'stress_timeout': [('STRESS_TIMEOUT_MILLIS = 8000', 'STRESS_TIMEOUT_MILLIS = 100'),
                           ('state[0] = true;', 'state[0] = false;')],
        'native_callback_stall': [('STRESS_TIMEOUT_MILLIS = 8000', 'STRESS_TIMEOUT_MILLIS = 100')],
        'held_monitor_regression': [('STRESS_TIMEOUT_MILLIS = 8000', 'STRESS_TIMEOUT_MILLIS = 100'),
                                    ('long actual = nativeStressRoundTrip(id, iteration, value, payload);',
                                     'long actual; synchronized (monitor) { actual = nativeStressRoundTrip(id, iteration, value, payload); }')],
        'partial_callback_coverage': [('STRESS_WORKERS = 4', 'STRESS_WORKERS = 3'),
                                     (' || total[0] != 1108823318528L', ''),
                                     ('return total[0];', 'return 1108823318528L;')],
    }
    for name, replacements in variants.items():
        mutated = java
        for before, after in replacements:
            if mutated.count(before) != (2 if name == 'zip_bad_crc' else 1):
                raise ValueError('Java failure mutation anchor changed: ' + before)
            mutated = mutated.replace(before, after) if name == 'zip_bad_crc' else mutated.replace(before, after, 1)
        directory = out / name
        directory.mkdir()
        source = directory / 'image-bootstrap.java'
        source.write_text(mutated, encoding='utf-8')
        command = list(report['compileCommand'])
        command[command.index('-d') + 1] = str(directory / 'classes')
        command[-1] = str(source)
        run(command, 'compile-' + name + '-java17')
        classes[name] = directory / 'classes/Ps4JavaBootstrapProbe.class'
    results = {}
    writable = out / 'files'
    writable.mkdir()
    cases = list(classes) + ['file_failure', 'rejected_jni_signature']
    for name in cases:
        classfile = classes.get(name, classes['success'])
        exe = invalid_registration if name == 'rejected_jni_signature' else (
            stalled_callback if name in ('native_callback_stall', 'held_monitor_regression') else executable)
        directory = out / 'nonexistent/child' if name == 'file_failure' else writable
        raw = run([exe, classfile, JDK / 'bin/server/jvm.dll', directory, name], 'execute-' + name)
        result = json.loads(raw)
        r = result['jvmZeroBootstrap']
        if not r['jniVmCreated'] or not r['destroyReturned'] or r['destroyCode'] != 0 or result['liveStressWorkersBeforeDestroy'] != 0 or result['nonDaemonStressWorkersBeforeDestroy'] != 0:
            raise ValueError('Desktop failure/success did not clean up actual VM/workers: ' + name)
        if r['arithmeticResult'] != 229509137 or r['callbackResult'] != 81985529216487020 or r['callbackCalls'] != 1 or r['allocatedBytes'] != 524288:
            raise ValueError('Baseline arithmetic/callback/thread results changed: ' + name)
        if name == 'success':
            if r['code'] != 0 or not r['gcCollectionProven'] or r['gcResult'] != 7 or not r['stressSynchronizationProven'] or r['stressResult'] != 1108823318528 or r['stressCallbackCalls'] != 256 or r['stressCallbackThreadMask'] != 15 or r['stressCallbackErrors'] != 0 or r['fileBytes'] != 8 or not r['zipCompressionProven'] or r['zipResult'] != 127:
                raise ValueError('Actual desktop GC/JNI synchronization proof failed')
        elif not r['code'] or (r['stressSynchronizationProven'] and name not in ('zip_bad_result', 'zip_bad_crc')):
            raise ValueError('Failure mutant was promoted to stress success: ' + name)
        if name in ('zip_bad_result', 'zip_bad_crc') and (r['zipCompressionProven'] or not r['zipAttempted'] or not r['zipReturned'] or r['exceptionStage'] != (19 if name == 'zip_bad_crc' else 0)):
            raise ValueError('ZIP failure was promoted or skipped: ' + name)
        if name in ('gc_bad_result', 'gc_target_retained') and (r['gcCollectionProven'] or r['stressAttempted'] or r['stressCallbackCalls'] != 0):
            raise ValueError('GC failure did not stop subsequent stress: ' + name)
        if name == 'file_failure' and (r['gcAttempted'] or r['stressAttempted']):
            raise ValueError('Baseline file failure did not stop new stages')
        if name == 'rejected_jni_signature' and (r['stressAttempted'] or r['exceptionStage'] != 14):
            raise ValueError('Wrong JNI signature was not rejected at registration')
        if name == 'stress_timeout' and (r['exceptionStage'] != 16 or r['stressCallbackCalls'] != 0):
            raise ValueError('Bounded monitor timeout was not observed')
        if name in ('native_callback_stall', 'held_monitor_regression'):
            if r['exceptionStage'] != 16 or r['stressCallbackCalls'] != 1 or r['stressCallbackThreadMask'] != 1:
                raise ValueError('Injected native stall did not follow the bounded failure path: ' + name)
            if result['stalledCallbackCoordinatorInterruptObserved'] != (name == 'native_callback_stall'):
                raise ValueError('Callback monitor regression did not distinguish coordinator cancellation: ' + name)
        if name == 'partial_callback_coverage' and (r['stressResult'] != 1108823318528 or r['stressCallbackCalls'] != 192 or r['stressCallbackThreadMask'] != 7 or r['exceptionStage'] != 17):
            raise ValueError('Native coverage check accepted a fake complete Java result')
        results[name] = result
    for item in inputs:
        binding(item['path'], item['sha256'])
    evidence = {
        'schema': 1, 'status': 'passed', 'inputs': inputs, 'commands': commands, 'cases': results,
        'executedProbeBuildReport': binding(report_path), 'executedProbeArchive': binding(report['archive']['path']),
        'executedProbeClass': binding(report['classFiles'][0]['path']), 'nativeProbeSource': binding(native),
        'nativeProbeHeader': binding(header), 'desktopJvm': binding(JDK / 'bin/server/jvm.dll'),
        'expectedZipRoundTripReturn': 127, 'actualJavaZipChecksOnDesktop': True, 'zipFailureRejectedAndVmDestroyed': True,
        'expectedGcProofReturn': 7, 'expectedStressReturn': 1108823318528,
        'expectedStressCallbackCalls': 256, 'expectedStressCallbackThreadMask': 15,
        'baselineFourMethodResultsPreserved': True, 'manualFakeGcRejected': manual_fake_rejected,
        'actualGcCollectionObservedOnDesktop': True, 'actualJniCallbacksFromFourJavaWorkersOnDesktop': True,
        'actualProductionCallbackBodiesExecutedOnDesktop': True, 'actualPostCreateControlFlowExecutedOnDesktop': True,
        'failureStopsLaterStagesAndDestroysVm': True, 'allStressWorkersJoinedOnSuccessAndFailure': True,
        'rejectedStressJniSignatureVerified': True, 'partialNativeCallbackCoverageRejected': True,
        'coordinatorCancellationDuringNativeCallbackVerified': True,
        'heldMonitorRegressionReproduced': True, 'noNonDaemonStressWorkersOnFailure': True,
        'failureCasesPassed': len(cases) - 1, 'sourceBuiltProbeBytecodeExecutedOnDesktop': True,
        'nativeStressCountersAtomic': True, 'allBoundInputsUnchangedAfterTests': True,
        'scope': 'Desktop Java17 JNI fixture only; original source-built-api probe class bytes are executed, '
                 'production callback/stage/formatter bodies execute on the desktop JVM; mutated classes are rejection fixtures',
        'consoleTested': False, 'orbisRuntimeCompatible': False, 'targetJniExecuted': False,
    }
    path = ROOT / 'artifacts/openjdk-zero-java-stress-reference.json'
    path.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'cases': len(cases), 'gcReturn': 7,
                      'stressReturn': 1108823318528, 'stressCallbacks': 256, 'consoleTested': False}))
    print('Receipt: ' + str(path))


if __name__ == '__main__':
    main()
