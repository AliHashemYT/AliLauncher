#include <windows.h>
#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include "mutation.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
namespace {
int checks, calls, last_op, native_result, stat_result, stat_errno, stat_shape, interruptions;
uint32_t last_mode;
thread_local int kernel_errno = 781;
bool no_errno, real_io;
std::string first_path, second_path;
void check(bool yes, const char* name) {
    if (!yes) { fprintf(stderr,"FAIL %s (%d)\n",name,checks); exit(31); }
    ++checks;
}
int encoded(int error) { return static_cast<int>(0x80020000U | static_cast<unsigned>(error)); }
int win_error() {
    const DWORD error=GetLastError();
    return error==ERROR_ALREADY_EXISTS || error==ERROR_FILE_EXISTS ? EEXIST :
        error==ERROR_FILE_NOT_FOUND || error==ERROR_PATH_NOT_FOUND ? ENOENT :
        error==ERROR_DIR_NOT_EMPTY ? ENOTEMPTY : error==ERROR_ACCESS_DENIED ? EACCES : EIO;
}
int operation(int op, const char* a, const char* b=nullptr, uint32_t mode=0) {
    ++calls;last_op=op;first_path=a;second_path=b?b:"";last_mode=mode;
    if (interruptions>0) { --interruptions;return encoded(EINTR); }
    if (!real_io) return native_result;
    bool ok=false;
    switch(op) {
        case 1:ok=CreateDirectoryA(a,nullptr)!=0;break;
        case 2:ok=RemoveDirectoryA(a)!=0;break;
        case 3:ok=DeleteFileA(a)!=0;break;
        case 4:ok=MoveFileExA(a,b,MOVEFILE_REPLACE_EXISTING)!=0;break;
        default:return encoded(ENOSYS); // No invented Windows POSIX permissions.
    }
    return ok?0:encoded(win_error());
}
void reset() {
    calls=last_op=native_result=stat_result=stat_errno=stat_shape=interruptions=0;
    no_errno=real_io=false;kernel_errno=781;first_path.clear();second_path.clear();
}
void expect_exception(JNIEnv* env, const char* type, int error=-1) {
    jthrowable value=env->ExceptionOccurred();check(value!=nullptr,"exception exists");env->ExceptionClear();
    jclass clazz=env->FindClass(type);check(clazz && env->IsInstanceOf(value,clazz),"real exception class");
    if(error>=0) { jfieldID id=env->GetFieldID(clazz,"errno","I");check(id && env->GetIntField(value,id)==error,"UnixException errno"); }
    env->DeleteLocalRef(value);env->DeleteLocalRef(clazz);
}
void jni_mutation(JNIEnv* env,int op,const char* source,const char* target="/target") {
    const jlong a=reinterpret_cast<jlong>(source), b=reinterpret_cast<jlong>(target);
    switch(op) {
        case 1:Java_sun_nio_fs_UnixNativeDispatcher_mkdir0(env,nullptr,a,0750);break;
        case 2:Java_sun_nio_fs_UnixNativeDispatcher_rmdir0(env,nullptr,a);break;
        case 3:Java_sun_nio_fs_UnixNativeDispatcher_unlink0(env,nullptr,a);break;
        case 4:Java_sun_nio_fs_UnixNativeDispatcher_rename0(env,nullptr,a,b);break;
        case 5:Java_sun_nio_fs_UnixNativeDispatcher_chmod0(env,nullptr,a,0640);break;
    }
}
}
extern "C" int sceKernelMkdir(const char* p,uint32_t m) { return operation(1,p,nullptr,m); }
extern "C" int sceKernelRmdir(const char* p) { return operation(2,p); }
extern "C" int sceKernelUnlink(const char* p) { return operation(3,p); }
extern "C" int sceKernelRename(const char* a,const char* b) { return operation(4,a,b); }
extern "C" int sceKernelChmod(const char* p,uint32_t m) { return operation(5,p,nullptr,m); }
extern "C" int* ps4jvm_mut_errno() { return no_errno?nullptr:&kernel_errno; }
extern "C" int ps4jvm_mut_raw_lstat(const char* p,Ps4jvmNativeStat* value) {
    ++calls;last_op=6;first_path=p;
    if (interruptions>0) { --interruptions;kernel_errno=EINTR;return -1; }
    kernel_errno=stat_errno;
    if (stat_result) return stat_result;
    if(stat_shape!=2) {
        *value={};value->device=0x89abcdef;value->inode=0xf1234567;value->mode=0100640;value->links=3;
        value->uid=0xdeadbeef;value->gid=0x81234567;value->rdevice=41;value->bytes=8193;
        value->access={1700000010,111};value->modified={1700000020,222};value->changed={1700000030,333};
    }
    if(stat_shape==1) reinterpret_cast<unsigned char*>(value)[sizeof(*value)]^=1;
    if(stat_shape==3)value->bytes=-1;
    if(stat_shape==4)value->access.nanoseconds=1000000000;
    if(stat_shape==5)value->changed.nanoseconds=-1;
    if(stat_shape==6)value->mode=0120777; // Native link, never following its target.
    if(stat_shape==7)value->mode=0;
    if(stat_shape==8)value->modified.seconds=INT64_MAX;
    return 0;
}
int main(int argc,char** argv) {
    check(argc==4,"arguments");reset();Ps4jvmNioMetadata metadata{};
    check(ps4jvm_mut_mkdir(nullptr,0755)==EINVAL && !calls,"null path without syscall");
    check(ps4jvm_mut_unlink("")==EINVAL && !calls,"empty path without syscall");
    check(ps4jvm_mut_rename("/old",nullptr)==EINVAL && !calls,"both rename paths validated");
    char long_path[4096];memset(long_path,'x',sizeof(long_path));
    check(ps4jvm_mut_rmdir(long_path)==ENAMETOOLONG && !calls,"bounded unterminated path");
    long_path[4095]=0;check(ps4jvm_mut_mkdir(long_path,01777)==0 && calls==1 && last_mode==01777,"maximum accepted path and exact mode");
    using Single=int(*)(const char*);
    for(Single fn:{ps4jvm_mut_rmdir,ps4jvm_mut_unlink}) {
        reset();native_result=encoded(ENOENT);check(fn("/a")==ENOENT && calls==1,"native encoded errno");
        reset();native_result=17;check(fn("/a")==EIO && calls==1,"positive malformed native result");
        reset();native_result=-1;check(fn("/a")==EIO && calls==1,"POSIX error never decoded as native");
        reset();interruptions=6;check(fn("/a")==EINTR && calls==1,"mutation not repeated on EINTR");
    }
    reset();interruptions=6;check(ps4jvm_mut_mkdir("/a",0700)==EINTR && calls==1,"mkdir at most once");
    reset();interruptions=6;check(ps4jvm_mut_rename("/a","/b")==EINTR && calls==1,"rename at most once");
    reset();interruptions=3;check(ps4jvm_mut_chmod("/a",0640)==0 && calls==4 && last_mode==0640,"chmod successful retry");
    reset();interruptions=6;check(ps4jvm_mut_chmod("/a",0640)==EINTR && calls==4,"chmod retry bounded");
    reset();check(ps4jvm_mut_lstat("/a",nullptr)==EINVAL && !calls,"null metadata");
    check(ps4jvm_mut_lstat(nullptr,&metadata)==EINVAL && !calls,"null metadata path");
    check(ps4jvm_mut_lstat("/a",&metadata)==0 && metadata.bytes==8193 && kernel_errno==781,"POSIX success and errno restoration");
    check(metadata.inode==0xf1234567 && metadata.device==0x89abcdef && metadata.uid==0xdeadbeef && metadata.gid==0x81234567,"unsigned identities preserved");
    for(int error:{ENOENT,EACCES,ELOOP,ENOTDIR,ENAMETOOLONG}) {
        reset();stat_result=-1;stat_errno=error;
        check(ps4jvm_mut_lstat("/a",&metadata)==error && calls==1 && kernel_errno==781,"POSIX supplied errno translated and restored");
        check(!metadata.mode && !metadata.inode && !metadata.bytes,"failed metadata unpublished");
    }
    for(int result:{-7,17}) { reset();stat_result=result;stat_errno=ENOENT;check(ps4jvm_mut_lstat("/a",&metadata)==EIO && kernel_errno==781,"malformed POSIX result"); }
    reset();stat_result=-1;stat_errno=0;check(ps4jvm_mut_lstat("/a",&metadata)==EIO,"missing POSIX error");
    reset();stat_result=-1;stat_errno=99999;check(ps4jvm_mut_lstat("/a",&metadata)==EIO,"out of range POSIX error");
    reset();no_errno=true;check(ps4jvm_mut_lstat("/a",&metadata)==EIO && !calls,"missing kernel TLS stops call");
    reset();interruptions=3;check(ps4jvm_mut_lstat("/a",&metadata)==0 && calls==4 && kernel_errno==781,"lstat retry success");
    reset();interruptions=6;check(ps4jvm_mut_lstat("/a",&metadata)==EINTR && calls==4 && kernel_errno==781,"lstat retry bounded");
    for(int shape=1;shape<=8;++shape) {
        reset();stat_shape=shape;const int expected=shape==1?EFAULT:shape==6?0:EPROTO;
        check(ps4jvm_mut_lstat("/a",&metadata)==expected,"stat malformed output or link");
        if(expected)check(!metadata.mode && !metadata.bytes,"stat rejected before publication");
        else check((metadata.mode&0170000)==0120000,"link identity not target identity");
    }
    const int native_checks=checks;
    HMODULE library=LoadLibraryA(argv[1]);check(library!=nullptr,"real host JVM library");
    auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(library,"JNI_CreateJavaVM"));check(create!=nullptr,"JVM export");
    std::string patch="--patch-module=java.base="+std::string(argv[2]);
    JavaVMOption options[]={{const_cast<char*>(patch.c_str()),nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr}};
    JavaVMInitArgs args{JNI_VERSION_1_8,2,options,JNI_FALSE};JavaVM* vm=nullptr;JNIEnv* env=nullptr;
    check(create(&vm,reinterpret_cast<void**>(&env),&args)==0 && vm && env,"real host VM creation");
    reset();
    for(int op=1;op<=5;++op) {
        jni_mutation(env,op,"/source");check(!env->ExceptionCheck() && last_op==op && first_path=="/source","all five actual JNI dispatch paths");
        if(op==1||op==5)check(last_mode==(op==1?0750U:0640U),"exact mode through JNI");
        if(op==4)check(second_path=="/target","both rename arguments through JNI");
        for(int error:{ENOENT,EACCES,EEXIST,ENOTEMPTY,EXDEV}) {
            native_result=encoded(error);jni_mutation(env,op,"/source");expect_exception(env,"sun/nio/fs/UnixException",error);
        }
        native_result=0;jni_mutation(env,op,nullptr);expect_exception(env,"sun/nio/fs/UnixException",EINVAL);
    }
    auto clazz=env->FindClass("sun/nio/fs/UnixFileAttributes");check(clazz && !env->ExceptionCheck(),"source attributes class");
    auto ctor=env->GetMethodID(clazz,"<init>","()V");check(ctor!=nullptr,"source attributes private constructor");
    auto attrs=env->NewObject(clazz,ctor);check(attrs && !env->ExceptionCheck(),"source attribute object");
    reset();Java_sun_nio_fs_UnixNativeDispatcher_lstat0(env,nullptr,reinterpret_cast<jlong>("/link"),attrs);check(!env->ExceptionCheck(),"lstat actual JNI field write");
    const char* names[]={"st_mode","st_ino","st_dev","st_rdev","st_nlink","st_uid","st_gid","st_size","st_atime_sec","st_atime_nsec","st_mtime_sec","st_mtime_nsec","st_ctime_sec","st_ctime_nsec"};
    const bool ints[]={true,false,false,false,true,true,true,false,false,false,false,false,false,false};
    const jlong values[]={0100640,0xf1234567LL,0x89abcdefLL,41,3,static_cast<jint>(0xdeadbeefU),static_cast<jint>(0x81234567U),8193,1700000010,111,1700000020,222,1700000030,333};
    for(int i=0;i<14;++i) { auto id=env->GetFieldID(clazz,names[i],ints[i]?"I":"J");check(id && !env->ExceptionCheck(),"real field descriptor");jlong actual=ints[i]?env->GetIntField(attrs,id):env->GetLongField(attrs,id);check(actual==values[i] && !env->ExceptionCheck(),names[i]); }
    stat_shape=6;Java_sun_nio_fs_UnixNativeDispatcher_lstat0(env,nullptr,reinterpret_cast<jlong>("/link"),attrs);check(!env->ExceptionCheck(),"native link JNI");
    auto mode=env->GetFieldID(clazz,"st_mode","I");check((env->GetIntField(attrs,mode)&0170000)==0120000,"JNI preserves link type");
    stat_shape=0;stat_result=-1;stat_errno=ENOENT;Java_sun_nio_fs_UnixNativeDispatcher_lstat0(env,nullptr,reinterpret_cast<jlong>("/missing"),attrs);expect_exception(env,"sun/nio/fs/UnixException",ENOENT);
    Java_sun_nio_fs_UnixNativeDispatcher_lstat0(env,nullptr,0,nullptr);expect_exception(env,"java/lang/NullPointerException");
    reset();auto object_class=env->FindClass("java/lang/Object");auto object_ctor=env->GetMethodID(object_class,"<init>","()V");auto object=env->NewObject(object_class,object_ctor);check(object && !env->ExceptionCheck(),"wrong attributes object fixture");
    Java_sun_nio_fs_UnixNativeDispatcher_lstat0(env,nullptr,reinterpret_cast<jlong>("/a"),object);expect_exception(env,"java/lang/NoSuchFieldError");env->DeleteLocalRef(object);env->DeleteLocalRef(object_class);
    jclass pending=env->FindClass("java/lang/IllegalStateException");env->ThrowNew(pending,"retained");const int before=calls;
    for(int op=1;op<=5;++op)jni_mutation(env,op,"/blocked");Java_sun_nio_fs_UnixNativeDispatcher_lstat0(env,nullptr,0,attrs);
    check(calls==before,"pending exception prevents filesystem changes");expect_exception(env,"java/lang/IllegalStateException");env->DeleteLocalRef(pending);
    // Windows is only the injected kernel boundary. Production validation,
    // decoding and all JNI bodies above remain unchanged.
    reset();real_io=true;std::string root=std::string(argv[3])+"/jni-created", a=root+"/a", b=root+"/b";
    jni_mutation(env,1,root.c_str());check(!env->ExceptionCheck() && GetFileAttributesA(root.c_str())!=INVALID_FILE_ATTRIBUTES,"JNI creates real host directory");
    FILE* file=fopen(a.c_str(),"wb");check(file!=nullptr,"host file fixture");check(fwrite("zip-content",1,11,file)==11 && !fclose(file),"host fixture closed");
    jni_mutation(env,4,a.c_str(),b.c_str());check(!env->ExceptionCheck() && GetFileAttributesA(a.c_str())==INVALID_FILE_ATTRIBUTES && GetFileAttributesA(b.c_str())!=INVALID_FILE_ATTRIBUTES,"JNI rename actual host file");
    jni_mutation(env,2,root.c_str());expect_exception(env,"sun/nio/fs/UnixException",ENOTEMPTY);
    jni_mutation(env,3,b.c_str());check(!env->ExceptionCheck() && GetFileAttributesA(b.c_str())==INVALID_FILE_ATTRIBUTES,"JNI unlinks actual host file");
    jni_mutation(env,2,root.c_str());check(!env->ExceptionCheck() && GetFileAttributesA(root.c_str())==INVALID_FILE_ATTRIBUTES,"JNI removes empty host directory");
    env->DeleteLocalRef(attrs);env->DeleteLocalRef(clazz);check(vm->DestroyJavaVM()==0,"real VM destruction");
    printf("NIO_MUTATION_REFERENCE_PASS native=%d total=%d fields=14 create=0 destroy=0\n",native_checks,checks);
}
