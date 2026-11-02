"""Test Orbis descriptor translation plus exact upstream availability/length bodies."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
native = root / 'native/libjava'
out = root / 'build/libjava-ps4/io-reference'; out.mkdir(exist_ok=True)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
build = json.loads((root / 'artifacts/libjava-native-build.json').read_text())
overlay = next(item for item in build['ioAdapter']['overlays'] if Path(item['original']).name == 'io_util_md.c')
generated = Path(overlay['generated'])
if sha(generated) != overlay['generatedSha256']:
    raise ValueError('Test the compiled I/O overlay, not an unbound copy')
source = generated.read_text()
available = source[source.index('jint\nhandleAvailable('):source.index('jint\nhandleSetLength(')]
length = source[source.index('jlong\nhandleGetLength('):]
filesystem_overlay = next(item for item in build['ioAdapter']['overlays'] if Path(item['original']).name == 'UnixFileSystem_md.c')
filesystem_source = Path(filesystem_overlay['generated'])
if sha(filesystem_source) != filesystem_overlay['generatedSha256']:
    raise ValueError('Filesystem overlay changed after compilation')
filesystem = filesystem_source.read_text()
attributes = filesystem[filesystem.index('static jboolean\nstatMode('):filesystem.index('JNIEXPORT jboolean JNICALL\nJava_java_io_UnixFileSystem_checkAccess')]
times = filesystem[filesystem.index('JNIEXPORT jlong JNICALL\nJava_java_io_UnixFileSystem_getLastModifiedTime'):filesystem.index('/* -- File operations -- */')]
set_time = filesystem[filesystem.index('JNIEXPORT jboolean JNICALL\nJava_java_io_UnixFileSystem_setLastModifiedTime'):filesystem.index('JNIEXPORT jboolean JNICALL\nJava_java_io_UnixFileSystem_setReadOnly')]
# A C parameter named 'this' is valid upstream; rename only that unused
# identifier when compiling the unchanged function bodies as C++ in this test.
attributes, times, set_time = (part.replace('jobject this,', 'jobject receiver,')
                             for part in (attributes, times, set_time))
fixture = out / 'io_reference.cpp'
fixture.write_text(r'''
#include "orbis_io.h"
#include "../openjdk/orbis_file_stat.h"
#include <assert.h>
#include <errno.h>
#include <stdarg.h>
#include <string.h>
#include <stdio.h>
typedef int FD; typedef int jint; typedef int64_t jlong;
#define RESTARTABLE(cmd, result) do { result=cmd; } while (result == -1 && errno == EINTR)
#define S_ISREG(m) (((m)&0170000)==0100000)
#define S_ISCHR(m) (((m)&0170000)==0020000)
#define S_ISFIFO(m) (((m)&0170000)==0010000)
#define S_ISSOCK(m) (((m)&0170000)==0140000)
#define SEEK_CUR 1
#define SEEK_END 2
#define SEEK_SET 0
static int stat_mode, ioctl_mode, seek_mode, retry_stat, retry_ioctl, requests;
static int path_mode, compare_mode, utimes_called, utimes_error;
struct NativeTimeval { int64_t seconds, micros; };
extern "C" int sceKernelUtimes(const char* path, const NativeTimeval* tv) {
    if (utimes_error==1) return static_cast<int>(0x8002000dU);
    if (utimes_error==2) return -42;
    assert(!strcmp(path,"file") && tv[0].seconds==123 && tv[0].micros==987654 &&
        tv[1].seconds==456 && tv[1].micros==789000);
    ++utimes_called; return 0;
}
extern "C" int sceKernelFstat(int fd, Ps4jvmNativeStat* output) {
    assert(fd == 7);
    if (retry_stat) { --retry_stat; return static_cast<int>(0x80020004U); }
    if (stat_mode == 3) return static_cast<int>(0x80020002U);
    output->mode = stat_mode == 1 ? 0040755 : stat_mode == 2 ? 0010600 : 0100644;
    output->bytes = INT64_C(8589934592);
    if (stat_mode == 4) output->bytes=-1;
    if (stat_mode == 5) memset(output, 0, sizeof(*output));
    if (stat_mode == 6) reinterpret_cast<uint64_t*>(output)[15]=0;
    return 0;
}
extern "C" int sceKernelStat(const char* path, Ps4jvmNativeStat* output) {
    assert(path && path[0]);
    if (!strcmp(path,"missing") || path_mode==1) return static_cast<int>(0x80020002U);
    output->mode = path_mode==2 ? 0040755 : 0100644;
    output->bytes = INT64_C(8589934592);
    output->access = {123, 987654321};
    output->modified = {1700000000, 123456789};
    if (path_mode==3) output->mode=0;
    if (path_mode==4) output->bytes=-1;
    if (path_mode==5) output->access.nanoseconds=-1;
    if (path_mode==6) output->modified.nanoseconds=1000000000;
    if (path_mode==7) output->modified.seconds=INT64_MAX;
    if (path_mode==8) output->access.seconds=INT64_MIN;
    if (path_mode==9) reinterpret_cast<uint64_t*>(output)[-1]=0;
    if (path_mode==10) reinterpret_cast<uint64_t*>(output)[15]=0;
    if (path_mode==11) { memset(output,0,sizeof(*output)); return 0; }
    if (path_mode==12) { output->modified.seconds=-1; output->modified.nanoseconds=999000000; }
    if (!strcmp(path,"right")) {
        if (compare_mode==1) ++output->modified.seconds;
        if (compare_mode==2) ++output->modified.nanoseconds;
    }
    return 0;
}
extern "C" int ioctl(int fd, unsigned long request, ...) {
    assert(fd == 7 && request == 0x4004667fUL); ++requests;
    va_list args; va_start(args, request); int* output=va_arg(args, int*); va_end(args);
    if (retry_ioctl) { --retry_ioctl; errno=EINTR; return -1; }
    if (ioctl_mode == 1) { errno=EACCES; return -1; }
    if (ioctl_mode == 2) return 0;
    *output=ioctl_mode == 3 ? -8 : 37;
    if (ioctl_mode == 4) reinterpret_cast<uint32_t*>(output)[1]=0;
    if (ioctl_mode == 5) reinterpret_cast<uint64_t*>(output)[1]=0;
    return 0;
}
int64_t lseek64(int fd, int64_t offset, int where) {
    assert(fd == 7);
    if (seek_mode) { errno=EBADF; return -1; }
    return where == SEEK_CUR ? 3 : where == SEEK_END ? INT64_C(8589934592) : offset;
}
''' + available + length + r'''
// Execute the actual generated OpenJDK attribute/length/time bodies. JNI string
// conversion is substituted at this desktop boundary, not on console.
typedef unsigned char jboolean; typedef const char* jobject; typedef void JNIEnv;
#define JNIEXPORT
#define JNICALL
#define JNI_TRUE 1
#define JNI_FALSE 0
#define S_IFMT 0170000
#define S_IFREG 0100000
#define S_IFDIR 0040000
#define java_io_FileSystem_BA_EXISTS 1
#define java_io_FileSystem_BA_REGULAR 2
#define java_io_FileSystem_BA_DIRECTORY 4
#define WITH_FIELD_PLATFORM_STRING(env, file, field, path) { const char* path=file;
#define END_PLATFORM_STRING(env, path) }
struct timeval { int64_t tv_sec, tv_usec; };
''' + attributes + times + set_time + r'''
int main() {
    unsigned cases=0;
    assert(ps4jvm_io_fstat(7, NULL)==-1 && errno==EINVAL); ++cases;
    assert(ps4jvm_io_pending(7, NULL)==-1 && errno==EINVAL); ++cases;
    for (stat_mode=0; stat_mode<=6; ++stat_mode) {
        Ps4jvmIoStat output={0xdead, -5}; errno=0;
        int result=ps4jvm_io_fstat(7, &output);
        if (stat_mode <= 2) assert(result==0 && output.st_size==INT64_C(8589934592) && output.st_mode);
        else assert(result==-1 && errno && !output.st_mode && !output.st_size);
        if (stat_mode==3) assert(errno==2);
        if (stat_mode==6) assert(errno==EFAULT);
        ++cases;
    }
    for (ioctl_mode=0; ioctl_mode<=5; ++ioctl_mode) {
        int output=-1; errno=0;
        int result=ps4jvm_io_pending(7, &output);
        if (!ioctl_mode) assert(result==0 && output==37);
        else assert(result==-1 && errno && output==0);
        if (ioctl_mode==1) assert(errno==EACCES);
        if (ioctl_mode>=4) assert(errno==EFAULT);
        ++cases;
    }
    stat_mode=ioctl_mode=0; jlong bytes=-1;
    assert(handleAvailable(7, &bytes)==1 && bytes==INT64_C(8589934589)); ++cases;
    assert(handleGetLength(7)==INT64_C(8589934592)); ++cases;
    stat_mode=3; seek_mode=1;
    assert(handleGetLength(7)==-1 && errno==2); ++cases;
    assert(handleAvailable(7, &bytes)==0 && errno==EBADF); ++cases;
    stat_mode=2; seek_mode=0;
    assert(handleAvailable(7, &bytes)==1 && bytes==37); ++cases;
    ioctl_mode=2; seek_mode=1;
    assert(handleAvailable(7, &bytes)==0); ++cases;
    stat_mode=0; seek_mode=0; retry_stat=1;
    assert(handleGetLength(7)==INT64_C(8589934592) && !retry_stat); ++cases;
    stat_mode=2; ioctl_mode=0; requests=0; retry_ioctl=1;
    assert(handleAvailable(7, &bytes)==1 && bytes==37 && requests==2 && !retry_ioctl); ++cases;
    assert(cases==23);
    Ps4jvmIoStat metadata={};
    assert(ps4jvm_io_stat("file",NULL)==-1 && errno==EINVAL); ++cases;
    assert(ps4jvm_io_stat(NULL,&metadata)==-1 && errno==EINVAL); ++cases;
    assert(ps4jvm_io_stat("",&metadata)==-1 && errno==EINVAL); ++cases;
    for (path_mode=0;path_mode<=12;++path_mode) {
        memset(&metadata,0xa5,sizeof(metadata)); errno=0;
        int code=ps4jvm_io_stat("file",&metadata);
        if (path_mode==0 || path_mode==2 || path_mode==12) {
            assert(code==0 && metadata.st_size==INT64_C(8589934592) && metadata.st_mode);
            assert(metadata.st_atim.tv_sec==123 && metadata.st_atim.tv_nsec==987654321);
        } else {
            Ps4jvmIoStat empty={};
            assert(code==-1 && errno && !memcmp(&metadata,&empty,sizeof(empty)));
            if (path_mode==1) assert(errno==ENOENT);
            else if (path_mode==9 || path_mode==10) assert(errno==EFAULT);
            else assert(errno==EPROTO);
        }
        ++cases;
    }
    path_mode=0;
    assert(Java_java_io_UnixFileSystem_getBooleanAttributes0(NULL,NULL,"file")==3); ++cases;
    path_mode=2;
    assert(Java_java_io_UnixFileSystem_getBooleanAttributes0(NULL,NULL,"file")==5); ++cases;
    path_mode=1;
    assert(Java_java_io_UnixFileSystem_getBooleanAttributes0(NULL,NULL,"file")==0); ++cases;
    path_mode=0;
    assert(Java_java_io_UnixFileSystem_getLength(NULL,NULL,"file")==INT64_C(8589934592)); ++cases;
    assert(Java_java_io_UnixFileSystem_getLastModifiedTime(NULL,NULL,"file")==INT64_C(1700000000123)); ++cases;
    assert(Java_java_io_UnixFileSystem_setLastModifiedTime(NULL,NULL,"file",456789)==1 && utimes_called==1); ++cases;
    path_mode=12;
    assert(Java_java_io_UnixFileSystem_getLastModifiedTime(NULL,NULL,"file")==-1); ++cases;
    path_mode=0; compare_mode=0;
    assert(ps4jvm_io_compare_modified("left","right")==0); ++cases;
    compare_mode=1;
    assert(ps4jvm_io_compare_modified("left","right")==-1 && ps4jvm_io_compare_modified("right","left")==1); ++cases;
    compare_mode=2;
    assert(ps4jvm_io_compare_modified("left","right")==-1 && ps4jvm_io_compare_modified("right","left")==1); ++cases;
    assert(ps4jvm_io_compare_modified("missing","right")==0); ++cases;
    assert(ps4jvm_io_set_times(NULL,0,0,0,0)==-1 && errno==EINVAL); ++cases;
    assert(ps4jvm_io_set_times("file",0,-1,0,0)==-1 && errno==EINVAL); ++cases;
    assert(ps4jvm_io_set_times("file",0,0,0,1000000)==-1 && errno==EINVAL); ++cases;
    utimes_error=1;
    assert(ps4jvm_io_set_times("file",0,0,0,0)==-1 && errno==EACCES); ++cases;
    utimes_error=2;
    assert(ps4jvm_io_set_times("file",0,0,0,0)==-1 && errno==EIO); ++cases;
    printf("%u\n",cases);
}
''')
exe = out / 'io-reference.exe'
command = list(map(str, [root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe', '-std=c++17',
    '-O2', '-static', '-DPS4JVM_IO_REFERENCE=1', '-I', native, native / 'orbis_io.cpp', fixture, '-o', exe]))
compile_result = subprocess.run(command, capture_output=True, text=True)
(out / 'compile.log').write_text(compile_result.stdout + compile_result.stderr)
compile_result.check_returncode()
result = subprocess.run([str(exe)], capture_output=True)
(out / 'run.log').write_bytes(result.stdout + result.stderr)
cases = int(result.stdout.decode().strip()) if not result.returncode else 0
report = {'schema': 2, 'status': 'passed' if not result.returncode else 'failed', 'cases': cases,
    'evidence': 'desktop-injected-boundary-tests', 'consoleTested': False, 'jniExecuted': False,
    'adapterSourceSha256': sha(native / 'orbis_io.cpp'), 'generatedSourceSha256': sha(generated),
    'adapterHeaderSha256': sha(native / 'orbis_io.h'), 'filesystemGeneratedSha256': sha(filesystem_source),
    'fixtureSha256': sha(fixture), 'command': command, 'exitCode': result.returncode,
    'scope': 'Native descriptor/path stat translation, actual OpenJDK File attribute/length/timestamp bodies, timestamp overflow checks, comparison precision, ioctl canaries and EINTR retries; no JVM execution'}
(root / 'artifacts/libjava-io-reference.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report))
result.check_returncode()
