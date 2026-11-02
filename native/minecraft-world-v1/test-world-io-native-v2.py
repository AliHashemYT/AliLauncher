from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
target=ROOT/'artifacts/minecraft-world-io-native-reference-v2.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-world-io-native-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);buildpath=ROOT/'artifacts/minecraft-world-io-native-v1.json';build=json.loads(buildpath.read_text());include=out/'include'
headers={'sys/types.h':'#include <stdint.h>\n#include <stddef.h>\ntypedef int64_t off_t;\ntypedef int64_t ssize_t;\n','sys/uio.h':'#include <sys/types.h>\nstruct iovec{void* iov_base;size_t iov_len;};\nssize_t readv(int,const struct iovec*,int);\n','unistd.h':'#include <sys/types.h>\nssize_t pwrite(int,const void*,size_t,off_t);\n','jni_util.h':'#include <jni.h>\nvoid JNU_ThrowIOExceptionWithLastError(JNIEnv*,const char*);\n#define jlong_to_ptr(a) ((void*)(uintptr_t)(a))\n','nio.h':'#define IOS_EOF -1\n#define IOS_UNAVAILABLE -2\n#define IOS_INTERRUPTED -3\n#define IOS_THROWN -5\n','nio_util.h':'#include <jni.h>\njint fdval(JNIEnv*,jobject);\njint convertReturnVal(JNIEnv*,jint,jboolean);\njlong convertLongReturnVal(JNIEnv*,jlong,jboolean);\n'}
for name,text in headers.items():p=include/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
(include/'sun_nio_ch_FileDispatcherImpl.h').write_bytes(Path(build['generatedHeader']['path']).read_bytes())
helper=ROOT/'native/openjdk/prepare-source.py';spec=importlib.util.spec_from_file_location('io_return_extract',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);p=ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/libnio/ch/IOUtil.c';text=p.read_text()
returns=out/'returns.c';returns.write_text('#include <stdint.h>\n#include <errno.h>\n#undef EAGAIN\n#undef EWOULDBLOCK\n#define EAGAIN 35\n#define EWOULDBLOCK 35\n#include "jni_util.h"\n#include "nio.h"\n'+m.extract_function(text,'jint\nconvertReturnVal(JNIEnv *env, jint n, jboolean reading)')+'\n'+m.extract_function(text,'jlong\nconvertLongReturnVal(JNIEnv *env, jlong n, jboolean reading)'))
env=dict(os.environ);env['PATH']=str(JDK/'bin')+os.pathsep+str(LLVM)+os.pathsep+env.get('PATH','')
for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
commands=[]
def run(c,n):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,timeout=90);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);return r.stdout
common=['-D_FILE_OFFSET_BITS=64','-I',include,'-I',JDK/'include','-I',JDK/'include/win32']
run([LLVM/'clang.exe','-std=c11','-O2',*common,'-Dpwrite=reference_pwrite','-Dreadv=reference_readv','-c',build['source']['path'],'-o',out/'io.o'],'compile-exact-generated-jni')
run([LLVM/'clang.exe','-std=c11','-O2',*common,'-c',returns,'-o',out/'returns.o'],'compile-pinned-return-status-helpers')
text=run([LLVM/'clang++.exe','-std=c++17','-O2','-static',*common,'-DJVM_PATH=L'+json.dumps(str(JDK/'bin/server/jvm.dll')),HERE/'world_io_reference.cpp',out/'io.o',out/'returns.o','-o',out/'reference.exe'],'link-real-jni-fixture')
text=run([out/'reference.exe'],'execute-real-jni-errors-and-abi');match=re.search(r'WORLD_IO_NATIVE_CHECKS (\d+)',text);assert match
result=dict(schema=1,status='actual_jni_positioned_write_scatter_read_status_and_abi_reference_passed',build=bind(buildpath),test=bind(__file__),source=build['source'],fixture=bind(HERE/'world_io_reference.cpp'),returnHelpers=bind(returns),checks=int(match[1]),syscallsInjected=True,actualDesktopJniExecuted=True,offsetBitsVerified=64,ioVecBytesVerified=16,upstreamErrorMappingsPreserved=True,consoleTested=False,commands=commands)
target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),checks=result['checks'])))
