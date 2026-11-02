"""Execute actual initializer C bodies against a real host JVM and injected OS.

Only socket/sysconf/page queries are injected. JNI class/field access and the
pinned native bodies execute unchanged. This never claims host/Orbis networking.
"""
from datetime import datetime, timezone
import json, os, subprocess
from pathlib import Path
from build import ROOT, HERE, SOURCE, LLVM, JDK, binding


def main():
    target = ROOT / 'artifacts/nio-initializers-reference-v1.json'; assert not target.exists()
    build_path = ROOT / 'artifacts/nio-initializers-build-v1.json'
    build = json.loads(build_path.read_text()); assert build['bindingCount'] == 7
    out = Path('D:/PS4-Java-Builds/nio-initializers-reference-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); inputs, commands = {}, []
    def bind(p, row=None):
        value = binding(p)
        if row: assert value == row, str(p)
        inputs[value['path']] = value; return value
    for path in (__file__, build_path): bind(path)
    for row in build['inputs']: bind(row['path'], row)
    env = dict(os.environ); env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'): env.pop(key,None)
    def run(command, name):
        command = list(map(str,command)); bind(command[0])
        result = subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=60)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr,encoding='utf-8')
        commands.append(dict(command=command,exitCode=result.returncode,log=bind(log)))
        assert result.returncode==0,str(log)
        return result.stdout
    shim=out/'shim';shim.mkdir()
    (shim/'unistd.h').write_text('''#ifndef PS4JAVA_NIO_REF_UNISTD
#define PS4JAVA_NIO_REF_UNISTD
#define _SC_PAGESIZE 30
#define _SC_IOV_MAX 60
long sysconf(int);
int close(int);
#endif
''')
    (shim/'net_util.h').write_text('''#include "jni.h"
#include "jni_util.h"
#include <stddef.h>
#define AF_INET 2
#define PF_INET 2
#define SOCK_STREAM 1
#define SOL_SOCKET 65535
#define SO_REUSEPORT 512
int ps4java_ref_socket(int,int,int);
int ps4java_ref_close(int);
int ps4java_ref_setsockopt(int,int,int,const void*,unsigned);
#define socket ps4java_ref_socket
#define close ps4java_ref_close
#define setsockopt ps4java_ref_setsockopt
void platformInit(void);
''')
    for path in shim.glob('*.h'):bind(path)
    source_dir=Path(build['outputDirectory']);headers=source_dir/'headers'
    include=[shim,JDK/'include',JDK/'include/win32',headers,ROOT/'native/ps4',
             SOURCE/'src/java.base/share/native/libjava',SOURCE/'src/java.base/windows/native/libjava',SOURCE/'src/hotspot/share/include',
             SOURCE/'src/hotspot/os/posix/include']
    flags=['-std=c11','-O1','-g','-DSTATIC_BUILD=1','-DLIBRARY_NAME=net','-DDONT_ENABLE_IPV6=1']
    for directory in include:flags+=['-I',directory]
    objects=[]
    for unit in build['units']:
        source=Path(unit['source']['path']);bind(source,unit['source']);obj=out/(source.stem+'.o')
        if source.name=='net_initializers.c':
            # Windows jni_md uses long for jint; the BSD header uses int.
            # Adapt only the three forward declarations, never their bodies.
            text=source.read_text();declarations='int IPv4_supported(void); int IPv6_supported(void); int reuseport_supported(void);'
            assert text.count(declarations)==1
            copied=out/'net_initializers.c'
            copied.write_text(text.replace(declarations,declarations.replace('int ','jint ')),encoding='utf-8')
            assert copied.read_text().replace(declarations.replace('int ','jint '),declarations)==text
            source=copied;bind(source)
        extra=['-Dsysconf=ps4java_ref_sysconf'] if source.name=='nio_initializers.c' else []
        run([LLVM/'clang.exe',*flags,*extra,'-c',source,'-o',obj],'host-compile-'+source.stem)
        objects.append(bind(obj)['path'])
    wrapper=out/'driver.cpp'
    wrapper.write_text(r'''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <stdint.h>
static int which,opened,closed,options,bad_args;
extern "C" int ps4java_ref_socket(int family,int type,int protocol) {
 if(family!=2||type!=1||protocol!=0)bad_args++;
 return which==1?-1:100+opened++;
}
extern "C" int ps4java_ref_close(int fd) {if(fd<100||fd>101)bad_args++;closed++;return 0;}
extern "C" int ps4java_ref_setsockopt(int fd,int level,int option,const void* value,unsigned length) {
 if(fd!=101||level!=65535||option!=512||length!=4||!value||*(const int*)value!=1)bad_args++;
 options++;return which==2?-1:0;
}
extern "C" size_t ps4j_page_size(void) {return which==3?0:which==2?4096:16384;}
extern "C" long ps4java_ref_sysconf(int name) {if(name!=60)bad_args++;return which==1?-1:which==2?64:1024;}
extern "C" long sysconf(int) {bad_args++;return -1;}
extern "C" jint JNICALL JNI_OnLoad_net(JavaVM*,void*);
extern "C" jint JNICALL JNI_OnLoad_dynamic_net(JavaVM*,void*);
extern "C" jint ipv4_available();
extern "C" jint ipv6_available();
extern "C" jint reuseport_available();
extern "C" void JNICALL Java_sun_nio_ch_IOUtil_initIDs(JNIEnv*,jclass);
extern "C" jint JNICALL Java_sun_nio_ch_IOUtil_iovMax(JNIEnv*,jclass);
extern "C" jint JNICALL Java_sun_nio_ch_IOUtil_fdVal(JNIEnv*,jclass,jobject);
extern "C" void JNICALL Java_sun_nio_ch_IOUtil_setfdVal(JNIEnv*,jclass,jobject,jint);
extern "C" jlong JNICALL Java_sun_nio_ch_FileChannelImpl_initIDs(JNIEnv*,jclass);
extern "C" jint JNICALL Java_sun_nio_ch_FileChannelImpl_maxDirectTransferSize0(JNIEnv*,jclass);
static jint JNICALL reject_env(JavaVM*,void**,jint){return JNI_EVERSION;}
extern "C" JNIEXPORT jstring JNICALL Java_NioInitReference_run(JNIEnv* env,jclass,jint mode) {
 which=mode;opened=closed=options=bad_args=0;
 JavaVM* vm=nullptr;if(env->GetJavaVM(&vm))abort();
 jint version;
 if(mode==4){JNIInvokeInterface_ table=*vm->functions;table.GetEnv=reject_env;JavaVM_ rejected={&table};version=JNI_OnLoad_dynamic_net(&rejected,nullptr);}
 else version=JNI_OnLoad_net(vm,nullptr);
 int calls_opened=opened,calls_closed=closed,calls_options=options;
 jclass io=env->FindClass("sun/nio/ch/IOUtil");
 jclass channel=env->FindClass("sun/nio/ch/FileChannelImpl");
 jclass fdclass=env->FindClass("java/io/FileDescriptor");
 if(!io||!channel||!fdclass||env->ExceptionCheck())return nullptr;
 Java_sun_nio_ch_IOUtil_initIDs(env,io);
 jobject fd=env->NewObject(fdclass,env->GetMethodID(fdclass,"<init>","()V"));
 Java_sun_nio_ch_IOUtil_setfdVal(env,io,fd,37);
 int value=Java_sun_nio_ch_IOUtil_fdVal(env,io,fd);
 int iov=Java_sun_nio_ch_IOUtil_iovMax(env,io);
 errno=0;jlong page=Java_sun_nio_ch_FileChannelImpl_initIDs(env,channel);int page_errno=errno;
 int transfer=Java_sun_nio_ch_FileChannelImpl_maxDirectTransferSize0(env,channel);
 if(env->ExceptionCheck())return nullptr;
 char text[768];snprintf(text,sizeof(text),"{\"version\":%d,\"ipv4\":%d,\"ipv6\":%d,\"reuseport\":%d,\"opened\":%d,\"closed\":%d,\"options\":%d,\"badArgs\":%d,\"fd\":%d,\"iov\":%d,\"page\":%lld,\"pageErrno\":%d,\"transfer\":%d}",version,ipv4_available(),ipv6_available(),reuseport_available(),calls_opened,calls_closed,calls_options,bad_args,value,iov,(long long)page,page_errno,transfer);
 return env->NewStringUTF(text);
}
''',encoding='utf-8');bind(wrapper)
    dll=out/'nio-initializers-reference.dll'
    run([LLVM/'clang++.exe','-std=c++17','-O1','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32',
         wrapper,*objects,'-o',dll],'link-reference');bind(dll)
    java=out/'NioInitReference.java';java.write_text('class NioInitReference { static native String run(int mode); public static void main(String[] args) { System.load(args[0]); System.out.println(run(Integer.parseInt(args[1]))); } }\n');bind(java)
    run([JDK/'bin/javac.exe','-d',out/'classes',java],'compile-reference-driver')
    cases=[]
    for mode,name in enumerate(('supported','unsupported-sockets','unsupported-reuseport','invalid-page','rejected-jni-version')):
        value=json.loads(run([JDK/'bin/java.exe','--limit-modules','java.base,jdk.unsupported,java.management',
                              '-cp',out/'classes','NioInitReference',dll,str(mode)],'case-'+name))
        assert value['badArgs']==0 and value['fd']==37 and value['transfer']==2147483647
        assert value['ipv6']==0 and value['version']==(-3 if mode==4 else 65544)
        assert value['opened']==value['closed']==(0 if mode in (1,4) else 2)
        assert value['options']==(0 if mode in (1,4) else 1)
        assert value['ipv4']==(0 if mode in (1,4) else 1)
        assert value['reuseport']==(1 if mode in (0,3) else 0)
        assert value['iov']==(16 if mode==1 else 64 if mode==2 else 1024)
        assert value['page']==(-1 if mode==3 else 4096 if mode==2 else 16384)
        assert (value['pageErrno']==22) if mode==3 else (value['pageErrno']==0)
        cases.append(dict(name=name,result=value))
    report=dict(schema=1,status='passed_actual_initializer_bodies_with_real_host_jni',build=binding(build_path),
                cases=cases,registeredTargetBindings=7,actualTargetCodeExecuted=False,
                descriptorFieldRoundTrip=True,invalidPageRejected=True,upstreamIovFallbackVerified=True,
                ipv6DisabledExplicitly=True,realHostJniFieldAccess=True,hostSocketSysconfAndPageOperationsInjected=True,
                windowsJintForwardDeclarationsOnlyAdapted=True,
                hostOrConsoleNetworkingClaimed=False,commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
                scope='Actual extracted upstream net/NIO initializer C bodies and target page adapter execute with real host JNI and explicit injected OS operations. No host/console socket, channel I/O, mapping, DNS or TLS claim.')
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],cases=len(cases),report=str(target))))


if __name__=='__main__':main()
