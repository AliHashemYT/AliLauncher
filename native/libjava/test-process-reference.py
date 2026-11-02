"""Execute compiled process adapter and exact Info/isAlive bodies with labelled JNI fixtures."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
source = root / 'native/libjava/orbis_process.c'
build = json.loads((root / 'artifacts/libjava-native-build.json').read_text())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
adapter = build['processAdapter']
if sha(source) != adapter['sourceSha256']:
    raise ValueError('Process adapter changed after target compilation')
overlay = next(item for item in adapter['overlays'] if 'generated' in item)
generated = Path(overlay['generated'])
if sha(generated) != overlay['generatedSha256']:
    raise ValueError('Process wrapper overlay changed after target compilation')
text = generated.read_text()
info = text[text.index('JNIEXPORT void JNICALL\nJava_java_lang_ProcessHandleImpl_00024Info_info0'):
            text.index('/*\n * Check if a process is alive.')]
alive = text[text.index('JNIEXPORT jlong JNICALL\nJava_java_lang_ProcessHandleImpl_isAlive0'):
             text.index('/*\n * Returns the parent pid of the requested pid.')]
destroy = text[text.index('JNIEXPORT jboolean JNICALL\nJava_java_lang_ProcessHandleImpl_destroy0'):
               text.index('/*\n * Returns the children of the requested pid')]
parent = text[text.index('JNIEXPORT jlong JNICALL\nJava_java_lang_ProcessHandleImpl_parent0'):
              text.index('/**\n * Construct the argument array')]
out = root / 'build/libjava-process-ps4/process-reference'
out.mkdir(parents=True, exist_ok=True)
# Substitute only the OS calls at the include boundary; compile the complete
# production adapter, not a reimplementation of its return/error behavior.
(out / 'unistd.h').write_text('#include <sys/types.h>\npid_t getpid(void);\npid_t getppid(void);\nint kill(pid_t, int);\n')
(out / 'host-types.h').write_text('/* Inject the target PID width, not MinGW\'s 64-bit pid_t. */\n'
    '#define _PID_T_ 1\ntypedef int _pid_t;\ntypedef int pid_t;\ntypedef unsigned int uid_t;\n')
fixture = out / 'fixture.c'
fixture.write_text(r'''
#include "jni_util.h"
#include "ProcessHandleImpl_unix.h"
#include "java_lang_ProcessHandleImpl.h"
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#define SIGKILL 9
#define SIGTERM 15
static int self_pid=71, parent_pid=22, parent_reads, exceptions, stores;
static const char *exception_name;
static int kills;
static jlong fields[2];
pid_t getpid(void) { return self_pid; }
pid_t getppid(void) { ++parent_reads; return parent_pid; }
int kill(pid_t pid, int sig) { (void)pid; (void)sig; ++kills; return 0; }
JNIEXPORT void JNICALL JNU_ThrowByName(JNIEnv *env, const char *name, const char *message) {
    (void)env; assert(message && message[0]); exception_name=name; ++exceptions;
}
static jboolean JNICALL exception_check(JNIEnv *env) { (void)env; return exceptions != 0; }
jfieldID ProcessHandleImpl_Info_totalTimeID=(jfieldID)(uintptr_t)1;
jfieldID ProcessHandleImpl_Info_startTimeID=(jfieldID)(uintptr_t)2;
static void JNICALL store_long(JNIEnv *env, jobject info, jfieldID field, jlong value) {
    (void)env; assert(info==(jobject)(uintptr_t)5);
    assert(field==ProcessHandleImpl_Info_totalTimeID || field==ProcessHandleImpl_Info_startTimeID);
    fields[(uintptr_t)field-1]=value; ++stores;
}
static void reset(void) {
    exceptions=stores=parent_reads=kills=0; exception_name=NULL; fields[0]=fields[1]=99; errno=0;
}
''' + info + alive + destroy + parent + r'''
int main(void) {
    struct JNINativeInterface_ table={0}; table.ExceptionCheck=exception_check; table.SetLongField=store_long;
    JNIEnv env=&table; jlong total=99,start=99;
    reset(); os_initNative(&env,NULL); assert(!exceptions);
    reset(); assert(os_getParentPidAndTimings(&env,71,&total,&start)==22);
    assert(total==-1 && start==0 && parent_reads==1 && !exceptions);
    reset(); assert(Java_java_lang_ProcessHandleImpl_isAlive0(&env,NULL,71)==0 && !exceptions);
    reset(); Java_java_lang_ProcessHandleImpl_00024Info_info0(&env,(jobject)(uintptr_t)5,71);
    assert(stores==2 && fields[0]==-1 && fields[1]==-1 && !exceptions);
    reset(); assert(os_getChildren(&env,0,NULL,NULL,NULL)==-1);
    assert(exceptions==1 && !strcmp(exception_name,"java/lang/UnsupportedOperationException") && !parent_reads);
    reset(); assert(os_getParentPidAndTimings(&env,72,&total,&start)==-1 && total==-1 && start==0);
    assert(exceptions==1 && !strcmp(exception_name,"java/lang/UnsupportedOperationException") && !parent_reads);
    reset(); assert(os_getParentPidAndTimings(&env,0,&total,&start)==-1 && errno==ESRCH && !exceptions);
    reset(); assert(os_getParentPidAndTimings(&env,-2,&total,&start)==-1 && errno==ESRCH && !exceptions);
    reset(); parent_pid=0; assert(os_getParentPidAndTimings(&env,71,&total,&start)==0 && !exceptions);
    reset(); parent_pid=-1; assert(os_getParentPidAndTimings(&env,71,&total,&start)==-1 && errno==EIO);
    assert(exceptions==1 && !strcmp(exception_name,"java/lang/IllegalStateException")); parent_pid=22;
    reset(); assert(os_getParentPidAndTimings(&env,71,NULL,&start)==-1 && errno==EINVAL && exceptions==1);
    reset(); assert(os_getParentPidAndTimings(&env,71,&total,NULL)==-1 && errno==EINVAL && exceptions==1);
    reset(); self_pid=0; os_initNative(&env,NULL);
    assert(exceptions==1 && !strcmp(exception_name,"java/lang/IllegalStateException"));
    reset(); assert(os_getParentPidAndTimings(&env,71,&total,&start)==-1 && errno==EIO && exceptions==1);
    reset(); self_pid=71; os_getCmdlineAndUserInfo(&env,(jobject)(uintptr_t)5,71);
    assert(!stores && !exceptions && !parent_reads);
    reset(); assert(Java_java_lang_ProcessHandleImpl_isAlive0(&env,NULL,INT64_C(4294967367))==-1);
    assert(!parent_reads && !exceptions);
    reset(); Java_java_lang_ProcessHandleImpl_00024Info_info0(&env,(jobject)(uintptr_t)5,INT64_C(4294967367));
    assert(!parent_reads && !stores && !exceptions);
    reset(); assert(Java_java_lang_ProcessHandleImpl_isAlive0(&env,NULL,-1)==-1 && !exceptions && !parent_reads);
    reset(); assert(Java_java_lang_ProcessHandleImpl_isAlive0(&env,NULL,0)==-1 && !exceptions && !parent_reads);
    reset(); Java_java_lang_ProcessHandleImpl_00024Info_info0(&env,(jobject)(uintptr_t)5,72);
    assert(exceptions==1 && !stores && !parent_reads);
    reset(); assert(Java_java_lang_ProcessHandleImpl_destroy0(&env,NULL,72,0,JNI_TRUE)==JNI_FALSE);
    assert(exceptions==1 && !kills && !parent_reads);
    reset(); assert(Java_java_lang_ProcessHandleImpl_destroy0(&env,NULL,INT64_C(4294967367),0,JNI_TRUE)==JNI_FALSE);
    assert(!exceptions && !kills && !parent_reads);
    reset(); assert(Java_java_lang_ProcessHandleImpl_parent0(&env,NULL,INT64_C(4294967367),0)==-1);
    assert(!exceptions && !parent_reads);
    reset(); assert(Java_java_lang_ProcessHandleImpl_parent0(&env,NULL,71,0)==22 && !exceptions && parent_reads==1);
    return 0;
}
''')
jdk = root / '.deps/jdk-17.0.16+8'
upstream = root / '.deps/openjdk17-bsd'
includes = [out, jdk / 'include', jdk / 'include/win32',
            upstream / 'src/java.base/share/native/libjava',
            upstream / 'src/java.base/share/native/include',
            upstream / 'src/java.base/unix/native/libjava', Path(build['generatedHeaders'][0]['path']).parent]
command = [str(root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang.exe'), '-std=c11', '-O2', '-static',
           '-include', str(out / 'host-types.h')]
for directory in includes:
    command += ['-I', str(directory)]
exe = out / 'reference.exe'
command += [str(source), str(fixture), '-o', str(exe)]
compiled = subprocess.run(command, capture_output=True, text=True)
(out / 'compile.log').write_text(compiled.stdout + compiled.stderr)
compiled.check_returncode()
result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
(out / 'run.log').write_text(result.stdout + result.stderr)
report = {'schema': 1, 'evidence': 'desktop-fixture-boundary-tests',
          'status': 'passed' if result.returncode == 0 else 'failed', 'caseCount': 24,
          'sourceSha256': sha(source), 'wrapperSha256': sha(generated),
          'fixtureSha256': sha(fixture), 'compileCommand': command, 'exitCode': result.returncode,
          'consoleTested': False, 'jniExecuted': False, 'javaExecuted': False,
          'scope': 'Native return/exception contracts using injected OS calls and JNI table; no JVM or real process inspection'}
(root / 'artifacts/libjava-process-reference.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'cases': report['caseCount'], 'jniExecuted': False}))
result.check_returncode()
