"""Run the actual selected upstream C bodies through real desktop JNI."""
from datetime import datetime,timezone
import importlib.util,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('nio_stream_builder',Path(__file__).with_name('build.py'));b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

def main():
    target=ROOT/'artifacts/nio-stream-reference-v1.json';assert not target.exists()
    path=ROOT/'artifacts/nio-stream-build-v1.json';build=json.loads(path.read_text());assert build['bindingCount']==14
    out=Path('D:/PS4-Java-Builds/nio-stream-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,expected=None):
        value=b.binding(p)
        if expected:assert value==expected,str(p)
        inputs[value['path']]=value;return value
    bind(__file__);bind(Path(__file__).with_name('build.py'));bind(path)
    for value in build['inputs']:bind(value['path'],value)
    env=dict(os.environ);env['PATH']=str(b.JDK/'bin')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log);return p.stdout
    helper=ROOT/'native/openjdk/prepare-source.py';bind(helper)
    spec=importlib.util.spec_from_file_location('nio_stream_test_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
    header=Path(build['generatedHeaders'][0]['path']).parent
    # The same target-generated function bodies are tested. Only platform
    # includes/calls are redirected; source methods are not replaced by mocks.
    channel_text=Path(build['units'][0]['source']['path']).read_text()
    prefix='''#include "reference_api.h"
#include "jni_util.h"
#include "jlong.h"
#include "nio.h"
#include "sun_nio_ch_FileDispatcherImpl.h"
#include "sun_nio_ch_IOUtil.h"
#include <errno.h>
#define PF_UNIX 1
#define SOCK_STREAM 1
#define SEEK_SET 0
#define SEEK_CUR 1
#define off64_t int64_t
#define read ref_read
#define pread64 ref_pread
#define write ref_write
#define close ref_close
#define lseek64 ref_lseek
#define dup2 ref_dup2
#define socketpair ref_socketpair
static int preCloseFD=-1;
jint convertReturnVal(JNIEnv*,jint,jboolean);
'''
    channel=out/'file_dispatcher_reference.c';text=channel_text.split('*/',1)[0]+'*/\n'+prefix
    for signature in ('jint fdval(', 'static jlong\nhandle(', 'static void closeFileDescriptor(', 'jint\nconvertReturnVal('):
        text+=extract.extract_function(channel_text,signature)+'\n'
    for row in build['jniMethods']:
        if row['clazz']=='FileDispatcherImpl':text+='JNIEXPORT '+row['returnType']+' JNICALL\n'+extract.extract_function(channel_text,row['symbol']+'(')+'\n'
    channel.write_text(text,encoding='utf-8');bind(channel)
    original=Path(build['units'][1]['source']['path']).read_text()
    text=original[original.index('/*'):].split('*/',1)[0]+'*/\n'+'''#include "reference_api.h"
#include "jni_util.h"
#include "sun_nio_ch_NativeThread.h"
#include <errno.h>
#define SIGIO 23
#define pthread_t uint64_t
#define sigset_t ReferenceSignalMask
#define sigaction ReferenceAction
#define sa_handler handler
#define sa_flags flags
#define sa_mask mask
int ReferenceAction(int,const struct ReferenceAction*,struct ReferenceAction*);
#define sigemptyset ref_sigemptyset
#define pthread_self ref_pthread_self
#define pthread_kill ref_pthread_kill
'''
    text+=extract.extract_function(original,'static void\nnullHandler(')+'\n'
    for row in build['jniMethods']:
        if row['clazz']=='NativeThread':text+='JNIEXPORT '+row['returnType']+' JNICALL\n'+extract.extract_function(original,row['symbol']+'(')+'\n'
    # struct tag and function share a name in C; retain the struct alias while
    # giving the injected function its explicit reference entrypoint.
    text=text.replace('int ReferenceAction(int,const struct ReferenceAction*,struct ReferenceAction*);','')
    text=text.replace('if (sigaction(INTERRUPT_SIGNAL, &sa, &osa) < 0)','if (ref_sigaction(INTERRUPT_SIGNAL, &sa, &osa) < 0)')
    text=text.replace('INTERRUPT_SIGNAL','SIGIO')
    thread=out/'native_thread_reference.c';thread.write_text(text,encoding='utf-8');bind(thread)
    includes=[b.JDK/'include',b.JDK/'include/win32',ROOT/'native/nio-stream-v1',ROOT/'native/libjava',header,
              b.SOURCE/'src/java.base/share/native/libjava',b.SOURCE/'src/java.base/windows/native/libjava',
              b.SOURCE/'src/java.base/share/native/libnio/ch',b.SOURCE/'src/hotspot/share/include',b.SOURCE/'src/hotspot/os/windows/include']
    flags=['-O2','-g']
    for p in includes:flags+=['-I',p]
    fixture=ROOT/'native/nio-stream-v1/reference_fixture.cpp';bind(fixture);bind(ROOT/'native/nio-stream-v1/reference_api.h')
    objects=[]
    for src in (channel,thread,fixture):
        obj=out/(src.stem+'.o');cxx=src.suffix=='.cpp'
        run([b.LLVM/('clang++.exe' if cxx else 'clang.exe'),'-std='+('c++17' if cxx else 'c11'),*flags,'-c',src,'-o',obj],'compile-'+src.stem)
        bind(obj);objects.append(obj)
    exe=out/'reference.exe';run([b.LLVM/'clang++.exe',*objects,'-o',exe],'link');bind(exe);bind(b.JDK/'bin/server/jvm.dll')
    execution=run([exe,b.JDK/'bin/server/jvm.dll'],'execute');match=re.search(r'NIO_STREAM_REFERENCE_PASS checks=(\d+) create=0 destroy=0',execution);assert match
    for value in list(inputs.values()):assert b.binding(value['path'])==value
    result=dict(schema=1,status='passed_actual_upstream_channel_thread_bodies_with_desktop_jni',buildReport=binding(path),
                inputs=list(inputs.values()),commands=commands,outputDirectory=str(out),execution=execution.strip(),checks=int(match[1]),
                actualDesktopJniExecuted=True,platformCallsInjected=True,exceptionMessageHelperInjected=True,
                sourceBuiltOrbisVmExecuted=False,consoleTested=False,nativePlayEnabled=False,
                scope='Actual target-generated upstream C bodies and real desktop JNI/FileDescriptor/IOException. Injected syscalls, translated fstat and errno message helper. No real SIGIO delivery, POSIX socketpair, target I/O or default Unix provider execution.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'reference-report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=result['status'],checks=result['checks'],report=str(target))))
binding=b.binding
if __name__=='__main__':main()
