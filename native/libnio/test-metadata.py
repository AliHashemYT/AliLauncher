"""Execute production metadata validation and JNI field writes on desktop, not PS4."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
from datetime import datetime, timezone

spec = importlib.util.spec_from_file_location('nio_builder', Path(__file__).with_name('build.py'))
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)

FIXTURE = r'''
#include <windows.h>
#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#include "orbis_metadata.h"
#include "console_probe.h"
#include "../openjdk/orbis_file_stat.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
extern "C" {
#include "jni_util.h"
jint JNICALL JNI_OnLoad_nio_reference(JavaVM*,void*);
}
static int fault, calls, tests;
static bool distinct_paths;
static void check(bool ok,const char* name) { if(!ok){fprintf(stderr,"FAIL %s\n",name);exit(30);} ++tests; }
extern "C" int ps4jvm_raw_stat(const char* path,Ps4jvmNativeStat* s) {
 ++calls;
 if(fault==1)return static_cast<int>(0x80020002U);
 if(fault==2)return -17;
 if(fault==3 && calls<4)return static_cast<int>(0x80020004U);
 if(fault==4)return static_cast<int>(0x80020004U);
 *s={}; s->device=0x89abcdefU;s->inode=0xf1234567U;s->mode=0100640;s->links=3;
 s->uid=0xdeadbeefU;s->gid=0x81234567U;s->rdevice=41;s->bytes=8193;
 s->access={1700000010,111};s->modified={1700000020,222};s->changed={1700000030,333};
 if(fault==5)reinterpret_cast<unsigned char*>(s)[sizeof(*s)]^=1;
 if(fault==6)s->bytes=-1;
 if(fault==7)s->mode=0;
 if(fault==8)s->changed.nanoseconds=1000000000;
 if(fault==9)s->modified.seconds=INT64_MAX;
 if(fault==10)s->access.nanoseconds=-1;
 if(fault==11)++s->inode;
 if(distinct_paths && !strcmp(path,"/b"))++s->inode;
 return 0;
}
extern "C" char* getcwd(char*,size_t) { return nullptr; } // audited SDK stub fixture
static HMODULE java_dll;
template<class T> T java_import(const char* name) {
 auto fn=reinterpret_cast<T>(GetProcAddress(java_dll,name));check(fn!=nullptr,name);return fn;
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowByName(JNIEnv* e,const char* c,const char* m) {
 java_import<decltype(&JNU_ThrowByName)>("JNU_ThrowByName")(e,c,m);
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowNullPointerException(JNIEnv* e,const char* m) {
 java_import<decltype(&JNU_ThrowNullPointerException)>("JNU_ThrowNullPointerException")(e,m);
}
extern "C" JNIEXPORT jobject JNICALL JNU_NewObjectByName(JNIEnv* e,const char* c,const char* signature,...) {
 check(!strcmp(signature,"(I)V"),"only actual UnixException(int) forwarding");
 va_list args;va_start(args,signature);int error=va_arg(args,int);va_end(args);
 return java_import<decltype(&JNU_NewObjectByName)>("JNU_NewObjectByName")(e,c,signature,error);
}
static void exception(JNIEnv* env,const char* name,int error=-1) {
 auto value=env->ExceptionOccurred();check(value!=nullptr,"exception present");env->ExceptionClear();
 auto clazz=env->FindClass(name);check(clazz && env->IsInstanceOf(value,clazz),"actual exception type");
 if(error>=0){auto field=env->GetFieldID(clazz,"errno","I");check(field && env->GetIntField(value,field)==error,"exception errno");}
 env->DeleteLocalRef(value);env->DeleteLocalRef(clazz);
}
int main(int argc,char** argv) {
 check(argc==3,"arguments");Ps4jvmNioMetadata m={};
 check(ps4jvm_nio_read_metadata(nullptr,&m)==EINVAL,"null path");
 check(ps4jvm_nio_read_metadata("",&m)==EINVAL,"empty path");
 check(ps4jvm_nio_read_metadata("/a",nullptr)==EINVAL,"null output");
 char longpath[4096];memset(longpath,'x',sizeof(longpath));
 check(ps4jvm_nio_read_metadata(longpath,&m)==ENAMETOOLONG,"bounded path");
 fault=0;calls=0;check(ps4jvm_nio_read_metadata("/a",&m)==0 && calls==1,"metadata success");
 check(m.device==0x89abcdefU && m.inode==0xf1234567U && m.rdevice==41 && m.links==3 &&
  m.uid==0xdeadbeefU && m.gid==0x81234567U && m.bytes==8193 && m.changed_nanoseconds==333,"identity and changed time");
 for(int i=1;i<=10;++i){fault=i;calls=0;
  int expected=i==1?ENOENT:i==2?EIO:i==3?0:i==4?EINTR:i==5?EFAULT:EPROTO;
  check(ps4jvm_nio_read_metadata("/a",&m)==expected,"fault rejected or bounded retry");
  if(i==3 || i==4)check(calls==4,"exact bounded interruptions");
  if(expected)check(m.bytes==0 && m.inode==0 && m.changed_seconds==0,"failed result unpublished");
 }
 char cwd[4096];size_t bytes=99;
 check(ps4jvm_nio_current_directory(cwd,sizeof(cwd),&bytes)==ENOSYS && bytes==0 && cwd[0]==0,"cwd unsupported without invention");
 check(ps4jvm_nio_current_directory(cwd,0,&bytes)==EINVAL,"invalid cwd capacity");
 check(!strcmp(ps4jvm_nio_error_message(ENOENT),"No such file or directory") &&
  !strcmp(ps4jvm_nio_error_message(123456),"Unknown error"),"error argument selected");
 Ps4NioMetadataReport console={};char json[2048];distinct_paths=true;fault=0;calls=0;
 check(ps4jvm_nio_metadata_probe("/a",8193,"/b",8193,&console)==0 && console.completed_cases==4,"native console fixture all four cases");
 check(ps4jvm_nio_metadata_format(&console,0,json,sizeof(json))==0 && strstr(json,"\"identityStableAndDistinct\":true") &&
  strstr(json,"\"javaNioMetadataVerified\":false") && strstr(json,"\"jniExecuted\":false"),"native proof never promotes JNI");
 console.completed_cases=3;check(ps4jvm_nio_metadata_format(&console,0,json,sizeof(json))==0 &&
  strstr(json,"\"identityStableAndDistinct\":false"),"partial native proof rejected");
 check(ps4jvm_nio_metadata_format(&console,0,json,8)==ERANGE && json[0]==0,"bounded JSON output");
 check(ps4jvm_nio_metadata_probe("/a",8192,"/b",8193,&console)==EPROTO && console.completed_cases==0,"incorrect packaged length rejected");
 check(ps4jvm_nio_metadata_probe("/a",8193,"/a",8193,&console)==EPROTO && console.completed_cases==3,"duplicate identity rejected");
 fault=1;check(ps4jvm_nio_metadata_probe("/a",8193,"/b",8193,&console)==ENOENT && console.completed_cases==0,"native missing file rejected");
 distinct_paths=false;fault=0;
 const int native_checks=tests;
 HMODULE jvm=LoadLibraryA(argv[1]);check(jvm!=nullptr,"real desktop JVM");
 auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(jvm,"JNI_CreateJavaVM"));
 check(create!=nullptr,"real JVM invocation");
 char patch[4096];snprintf(patch,sizeof(patch),"--patch-module=java.base=%s",argv[2]);
 JavaVMOption options[]={{patch,nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr}};
 JavaVMInitArgs args={JNI_VERSION_1_8,2,options,JNI_FALSE};JavaVM* vm=nullptr;JNIEnv* env=nullptr;
 check(create(&vm,reinterpret_cast<void**>(&env),&args)==0 && vm && env,"actual VM creation");
 java_dll=GetModuleHandleA("java.dll");check(java_dll!=nullptr,"real desktop JNU library");
 check(JNI_OnLoad_nio_reference(vm,nullptr)==JNI_VERSION_1_8,"unchanged static nio hook body with isolated desktop library name");
 auto clazz=env->FindClass("sun/nio/fs/UnixFileAttributes");check(clazz && !env->ExceptionCheck(),"source-built Unix attributes class");
 auto ctor=env->GetMethodID(clazz,"<init>","()V");check(ctor!=nullptr,"pinned private attribute constructor");
 auto attrs=env->NewObject(clazz,ctor);check(attrs!=nullptr,"real attribute object");
 Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,0,attrs);
 exception(env,"java/lang/IllegalStateException");
 check(Java_sun_nio_fs_UnixNativeDispatcher_init(env,nullptr)==0 && !env->ExceptionCheck(),"14 actual field IDs, zero capabilities");
 fault=0;calls=0;Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/a"),attrs);
 check(!env->ExceptionCheck(),"real JNI stat writes returned");
 const char* names[]={"st_mode","st_ino","st_dev","st_rdev","st_nlink","st_uid","st_gid","st_size",
  "st_atime_sec","st_atime_nsec","st_mtime_sec","st_mtime_nsec","st_ctime_sec","st_ctime_nsec"};
 const bool ints[]={true,false,false,false,true,true,true,false,false,false,false,false,false,false};
 const jlong expected[]={0100640,0xf1234567LL,0x89abcdefLL,41,3,static_cast<jint>(0xdeadbeefU),
  static_cast<jint>(0x81234567U),8193,1700000010,111,1700000020,222,1700000030,333};
 for(int i=0;i<14;++i){auto id=env->GetFieldID(clazz,names[i],ints[i]?"I":"J");
  check(id && !env->ExceptionCheck(),"actual pinned field descriptor");
  jlong value=ints[i]?env->GetIntField(attrs,id):env->GetLongField(attrs,id);
  check(value==expected[i] && !env->ExceptionCheck(),names[i]);}
 auto file_key=env->GetMethodID(clazz,"fileKey","()Ljava/lang/Object;");
 check(file_key && !env->ExceptionCheck(),"real Java fileKey method");
 auto first_key=env->CallObjectMethod(attrs,file_key);check(first_key && !env->ExceptionCheck(),"real Java first file key");
 auto other=env->NewObject(clazz,ctor);check(other && !env->ExceptionCheck(),"second actual attributes object");
 Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/a"),other);
 check(!env->ExceptionCheck(),"same injected identity read");
 auto same_key=env->CallObjectMethod(other,file_key);check(same_key && !env->ExceptionCheck(),"second Java file key");
 auto key_class=env->GetObjectClass(first_key);auto equals=env->GetMethodID(key_class,"equals","(Ljava/lang/Object;)Z");
 check(equals && !env->ExceptionCheck(),"pinned file key equality");
 check(env->CallBooleanMethod(first_key,equals,same_key)==JNI_TRUE && !env->ExceptionCheck(),"same metadata yields equal keys");
 auto different=env->NewObject(clazz,ctor);check(different && !env->ExceptionCheck(),"different actual attributes object");
 fault=11;Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/b"),different);
 check(!env->ExceptionCheck(),"different injected identity read");
 auto other_key=env->CallObjectMethod(different,file_key);check(other_key && !env->ExceptionCheck(),"different Java file key");
 check(env->CallBooleanMethod(first_key,equals,other_key)==JNI_FALSE && !env->ExceptionCheck(),"different inode yields unequal keys");
 env->DeleteLocalRef(first_key);env->DeleteLocalRef(same_key);env->DeleteLocalRef(other_key);
 env->DeleteLocalRef(key_class);env->DeleteLocalRef(other);env->DeleteLocalRef(different);
 Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/a"),nullptr);
 exception(env,"java/lang/NullPointerException");
 fault=1;Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/a"),attrs);
 exception(env,"sun/nio/fs/UnixException",ENOENT);
 check(Java_sun_nio_fs_UnixNativeDispatcher_getcwd(env,nullptr)==nullptr,"JNI cwd refused");
 exception(env,"sun/nio/fs/UnixException",ENOSYS);
 auto text=Java_sun_nio_fs_UnixNativeDispatcher_strerror(env,nullptr,ENOENT);
 check(text && !env->ExceptionCheck(),"actual JNI error byte array");
 char buffer[128]={};auto length=env->GetArrayLength(text);env->GetByteArrayRegion(text,0,length,reinterpret_cast<jbyte*>(buffer));
 check(!env->ExceptionCheck() && !strcmp(buffer,"No such file or directory"),"JNI supplied error value");
 env->DeleteLocalRef(text);env->DeleteLocalRef(attrs);env->DeleteLocalRef(clazz);
 check(vm->DestroyJavaVM()==0,"real VM cleanup");
 printf("NIO_REFERENCE_PASS native=%d total=%d fields=14 create=0 destroy=0\n",native_checks,tests);
}
'''

def main():
    report_path = b.ROOT / 'artifacts/libnio-metadata-build.json'
    build = json.loads(report_path.read_text())
    inputs = {}
    def record(path, expected=None):
        row = b.binding(path, expected); inputs[row['path']] = row; return row
    record(__file__); record(report_path)
    for row in build['inputs']: record(row['path'], row['sha256'])
    record(build['archive']['path'], build['archive']['sha256'])
    out = Path('D:/PS4-Java-Builds/libnio-metadata-reference') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); commands=[]
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'): env.pop(key,None)
    env['PATH']=str(b.JDK/'bin')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    def run(args,name):
        args=list(map(str,args)); r=subprocess.run(args,capture_output=True,text=True,env=env,timeout=90)
        log=out/(name+'.log');log.write_text(r.stdout+r.stderr)
        commands.append({'command':args,'exitCode':r.returncode,'log':str(log)})
        if r.returncode: raise RuntimeError(name+' failed: '+str(log))
        return r.stdout
    patch=out/'patch-java-base';image=json.loads((b.ROOT/'artifacts/openjdk-runtime-image.json').read_text())
    classes=Path(image['directory'])/'classes/java.base/sun/nio/fs'
    # Patch only source-built Unix classes into the desktop VM. Its normal
    # Windows filesystem provider remains intact; this is not a Unix NIO test.
    for name in ('UnixFileAttributes','UnixFileKey','UnixException'):
        src=classes/(name+'.class');record(src)
        dst=patch/'sun/nio/fs'/src.name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);record(dst)
    generated=Path(build['generatedHeader']['path']).parent
    fixture=out/'fixture.cpp';fixture.write_text(FIXTURE);record(fixture)
    include=[b.JDK/'include',b.JDK/'include/win32',generated,b.ROOT/'native/libnio',
        b.SOURCE/'src/java.base/share/native/libjava',b.SOURCE/'src/java.base/windows/native/libjava',
        b.SOURCE/'src/hotspot/share/include', b.SOURCE/'src/hotspot/os/windows/include']
    # Isolate the test's static hook name: exporting JNI_OnLoad_nio here would
    # intercept the real Windows VM's normal nio.dll during boot-layer setup.
    flags=['-O2','-DPS4JVM_NIO_REFERENCE=1','-DSTATIC_BUILD=1','-DLIBRARY_NAME=nio_reference']
    for path in include: flags+=['-I',path]
    sources=[b.ROOT/'native/libnio/orbis_metadata.cpp',b.ROOT/'native/libnio/orbis_metadata_jni.cpp',
        b.ROOT/'native/libnio/console_probe.cpp',
        b.SOURCE/'src/java.base/share/native/libnio/nio_util.c',fixture]
    objects=[]
    for src in sources:
        record(src);obj=out/(src.stem+'.o');cxx=src.suffix=='.cpp'
        compiler=b.LLVM/('clang++.exe' if cxx else 'clang.exe');record(compiler)
        run([compiler,'-std='+('c++17' if cxx else 'c11'),*flags,'-c',src,'-o',obj],'compile-'+src.stem)
        record(obj);objects.append(obj)
    exe=out/'fixture.exe';run([b.LLVM/'clang++.exe',*objects,'-o',exe],'link');record(exe)
    record(b.JDK/'bin/server/jvm.dll');record(b.JDK/'bin/java.dll')
    execution=run([exe,b.JDK/'bin/server/jvm.dll',patch],'execute')
    if 'NIO_REFERENCE_PASS' not in execution: raise ValueError('No actual production/JNI test completion')
    for row in list(inputs.values()): b.binding(row['path'],row['sha256'])
    result={'schema':1,'status':'passed','sourceCommit':build['sourceCommit'],'buildReport':b.binding(report_path),
        'inputs':list(inputs.values()),'commands':commands,'execution':execution.strip(),
        'actualDesktopJniExecuted':True,'pinnedAttributeFieldsVerified':14,'actualCreateCode':0,'actualDestroyCode':0,
        'consoleProbeSource':b.binding(b.ROOT/'native/libnio/console_probe.cpp'),
        'consoleProbeHeader':b.binding(b.ROOT/'native/libnio/console_probe.h'),
        'nativeIdentityProbeAndFormatterVerified':True,
        'injectedKernelStat':True,'sdkCwdStubExplicitlyRejected':True,'sourceBuiltAttributeBytecodeUsed':True,
        'desktopStaticHookName':'JNI_OnLoad_nio_reference', 'targetStaticHookName':'JNI_OnLoad_nio',
        'javaFileKeyEqualityVerifiedWithInjectedStat':True,
        'consoleTested':False,'targetJniExecuted':False,'javaNioMetadataVerifiedOnPs4':False,
        'fileKeyIdentityHardwareVerified':False,'fullNioCompatibilityEstablished':False,
        'scope':'Production validation and actual desktop JNI writes to source-built UnixFileAttributes; kernel stat is injected and SDK cwd remains unsupported. No console filesystem or default Unix provider execution.'}
    path=b.ROOT/'artifacts/libnio-metadata-reference.json';path.write_text(json.dumps(result,indent=2)+'\n')
    (out/'reference-report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'status':'passed','execution':execution.strip(),'report':str(path)}))

if __name__=='__main__':main()
