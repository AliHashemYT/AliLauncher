#include <windows.h>
#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "reference_api.h"
#include "sun_nio_ch_FileDispatcherImpl.h"
#include "sun_nio_ch_NativeThread.h"

namespace {
int checks, result_mode, last_fd, last_close, close_calls, dup_calls, signal_code, action_code;
int signal_calls, last_signal, pair_code, pair_calls, size_code;
int64_t last_offset;
uint64_t last_thread;
ReferenceAction action{};
void check(bool ok,const char* name){if(!ok){fprintf(stderr,"FAIL %s checks=%d\n",name,checks);exit(30);}++checks;}
void exception(JNIEnv* env,int error){auto ex=env->ExceptionOccurred();check(ex!=nullptr,"actual pending exception");env->ExceptionClear();
    auto clazz=env->FindClass("java/io/IOException");check(clazz && env->IsInstanceOf(ex,clazz),"real IOException type");
    auto message=env->GetMethodID(clazz,"getMessage","()Ljava/lang/String;");auto text=static_cast<jstring>(env->CallObjectMethod(ex,message));
    auto bytes=env->GetStringUTFChars(text,nullptr);char expected[50];snprintf(expected,sizeof(expected),"errno=%d",error);
    check(bytes && strstr(bytes,expected),"precise injected errno used for message");
    env->ReleaseStringUTFChars(text,bytes);env->DeleteLocalRef(text);env->DeleteLocalRef(clazz);env->DeleteLocalRef(ex);
}
int64_t transfer(void* data,size_t length){
    if(result_mode==1)return 0;
    if(result_mode>=2){errno=result_mode==2?EAGAIN:result_mode==3?EINTR:EIO;return -1;}
    size_t count=length<3?length:3;if(data && count)memcpy(data,"nio",count);return static_cast<int64_t>(count);
}
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowIOExceptionWithLastError(JNIEnv* env,const char* message){
    const int error=errno;char text[200];snprintf(text,sizeof(text),"%s errno=%d",message,error);
    auto clazz=env->FindClass("java/io/IOException");if(clazz){env->ThrowNew(clazz,text);env->DeleteLocalRef(clazz);}
}
extern "C" JNIEXPORT jint JNICALL Java_sun_nio_ch_IOUtil_fdVal(JNIEnv* env,jclass,jobject fd){
    auto clazz=env->GetObjectClass(fd);auto field=env->GetFieldID(clazz,"fd","I");
    int value=env->GetIntField(fd,field);env->DeleteLocalRef(clazz);return value;
}
extern "C" int64_t ref_read(int fd,void* data,size_t bytes){last_fd=fd;return transfer(data,bytes);}
extern "C" int64_t ref_pread(int fd,void* data,size_t bytes,int64_t offset){last_fd=fd;last_offset=offset;return transfer(data,bytes);}
extern "C" int64_t ref_write(int fd,const void*,size_t bytes){last_fd=fd;return transfer(nullptr,bytes);}
extern "C" int64_t ref_lseek(int fd,int64_t offset,int whence){last_fd=fd;last_offset=offset;
    if(result_mode){errno=result_mode==3?EINTR:EIO;return -1;}return whence==1?INT64_C(0x100000003):offset;}
extern "C" int ref_close(int fd){last_close=fd;++close_calls;if(result_mode){errno=result_mode==3?EINTR:result_mode==5?ECONNRESET:EIO;return -1;}return 0;}
extern "C" int ref_dup2(int from,int to){++dup_calls;last_close=from;last_fd=to;if(result_mode){errno=EBADF;return -1;}return to;}
extern "C" int ref_socketpair(int family,int type,int protocol,int* fds){++pair_calls;
    check(family==1 && type==1 && protocol==0,"BSD local stream socketpair flags");
    if(pair_code){errno=pair_code;return -1;}fds[0]=70;fds[1]=71;return 0;}
extern "C" int ps4jvm_io_fstat(int fd,Ps4jvmIoStat* output){last_fd=fd;if(size_code){errno=size_code;return -1;}
    *output={};output->st_mode=0100644;output->st_size=INT64_C(0x100000003);return 0;}
extern "C" int ref_sigaction(int signal,const ReferenceAction* value,ReferenceAction* previous){
    check(signal==23,"BSD SIGIO23");if(action_code){errno=action_code;return -1;}
    if(previous)*previous={};if(value)action=*value;return 0;}
extern "C" int ref_sigemptyset(ReferenceSignalMask* mask){*mask={};return 0;}
extern "C" uint64_t ref_pthread_self(){return UINT64_C(0x12345678abcdef00);}
extern "C" int ref_pthread_kill(uint64_t thread,int signal){last_thread=thread;last_signal=signal;++signal_calls;return signal_code;}

int main(int argc,char** argv){
    check(argc==2,"JVM path argument");HMODULE module=LoadLibraryA(argv[1]);check(module!=nullptr,"actual host JVM library");
    auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(module,"JNI_CreateJavaVM"));check(create!=nullptr,"create export");
    JavaVMInitArgs args{};args.version=JNI_VERSION_1_8;JavaVM* vm=nullptr;JNIEnv* env=nullptr;
    check(create(&vm,reinterpret_cast<void**>(&env),&args)==0,"actual host VM creation");
    auto clazz=env->FindClass("java/io/FileDescriptor");auto ctor=env->GetMethodID(clazz,"<init>","()V");auto field=env->GetFieldID(clazz,"fd","I");
    auto fd=env->NewObject(clazz,ctor);check(fd && field && !env->ExceptionCheck(),"actual FileDescriptor");env->SetIntField(fd,field,42);
    char buffer[32]{};
    for(int mode=0;mode<=4;++mode){result_mode=mode;
        int value=Java_sun_nio_ch_FileDispatcherImpl_read0(env,nullptr,fd,reinterpret_cast<jlong>(buffer),20);
        check(value==(mode==0?3:mode==1?-1:mode==2?-2:mode==3?-3:-5) && last_fd==42,"read EOF/unavailable/interrupted/thrown mapping");
        if(mode==4)exception(env,EIO);else check(!env->ExceptionCheck(),"read status needs no exception");
        value=Java_sun_nio_ch_FileDispatcherImpl_write0(env,nullptr,fd,reinterpret_cast<jlong>(buffer),20);
        check(value==(mode==0?3:mode==1?0:mode==2?-2:mode==3?-3:-5),"write zero differs from EOF");
        if(mode==4)exception(env,EIO);else check(!env->ExceptionCheck(),"write status needs no exception");
    }
    result_mode=0;check(!memcmp(buffer,"nio",3),"read buffer bytes");
    check(Java_sun_nio_ch_FileDispatcherImpl_pread0(env,nullptr,fd,reinterpret_cast<jlong>(buffer),20,INT64_C(0x100000007))==3 && last_offset==INT64_C(0x100000007),"64-bit positioned read");
    check(Java_sun_nio_ch_FileDispatcherImpl_size0(env,nullptr,fd)==INT64_C(0x100000003),"translated 64-bit file size");
    size_code=EIO;check(Java_sun_nio_ch_FileDispatcherImpl_size0(env,nullptr,fd)==-5,"size failure marker");exception(env,EIO);size_code=0;
    check(Java_sun_nio_ch_FileDispatcherImpl_seek0(env,nullptr,fd,-1)==INT64_C(0x100000003) && last_offset==0,"query position uses SEEK_CUR");
    check(Java_sun_nio_ch_FileDispatcherImpl_seek0(env,nullptr,fd,INT64_C(0x100000009))==INT64_C(0x100000009) && last_offset==INT64_C(0x100000009),"64-bit absolute seek");
    result_mode=3;check(Java_sun_nio_ch_FileDispatcherImpl_seek0(env,nullptr,fd,7)==-3 && !env->ExceptionCheck(),"interrupted seek marker");
    result_mode=4;check(Java_sun_nio_ch_FileDispatcherImpl_seek0(env,nullptr,fd,7)==-5,"seek failure marker");exception(env,EIO);result_mode=0;
    pair_code=EACCES;Java_sun_nio_ch_FileDispatcherImpl_init(env,nullptr);exception(env,EACCES);
    check(pair_calls==1 && close_calls==0,"failed init closes no uninitialized descriptor");
    pair_code=0;Java_sun_nio_ch_FileDispatcherImpl_init(env,nullptr);check(!env->ExceptionCheck() && pair_calls==2 && last_close==71 && close_calls==1,"real init body creates pair and closes peer");
    Java_sun_nio_ch_FileDispatcherImpl_preClose0(env,nullptr,fd);check(!env->ExceptionCheck() && dup_calls==1 && last_close==70 && last_fd==42,"preclose duplicates retained socket");
    result_mode=4;Java_sun_nio_ch_FileDispatcherImpl_preClose0(env,nullptr,fd);exception(env,EBADF);result_mode=0;
    auto other=env->NewObject(clazz,ctor);env->SetIntField(other,field,43);
    Java_sun_nio_ch_FileDispatcherImpl_dup0(env,nullptr,fd,other);check(!env->ExceptionCheck() && last_close==42 && last_fd==43,"descriptor duplication order");
    Java_sun_nio_ch_FileDispatcherImpl_close0(env,nullptr,fd);check(!env->ExceptionCheck() && last_close==42,"descriptor close");
    int count=close_calls;env->SetIntField(other,field,-1);Java_sun_nio_ch_FileDispatcherImpl_close0(env,nullptr,other);
    check(!env->ExceptionCheck() && close_calls==count,"invalidated descriptor close skipped");
    Java_sun_nio_ch_FileDispatcherImpl_closeIntFD(env,nullptr,57);check(!env->ExceptionCheck() && last_close==57,"raw fd close");
    result_mode=5;Java_sun_nio_ch_FileDispatcherImpl_closeIntFD(env,nullptr,57);check(!env->ExceptionCheck(),"close connection reset suppressed upstream");
    result_mode=3;count=close_calls;Java_sun_nio_ch_FileDispatcherImpl_closeIntFD(env,nullptr,57);exception(env,EINTR);check(close_calls==count+1,"channel close does not retry");result_mode=0;
    action_code=EACCES;Java_sun_nio_ch_NativeThread_init(env,nullptr);exception(env,EACCES);action_code=0;
    Java_sun_nio_ch_NativeThread_init(env,nullptr);check(!env->ExceptionCheck() && action.handler && action.flags==0 && action.tail==0,"native thread handler installed with zero padding");
    bool mask_empty=true;for(auto word:action.mask.words)if(word)mask_empty=false;check(mask_empty,"SIGIO handler mask empty");
    check(static_cast<uint64_t>(Java_sun_nio_ch_NativeThread_current(env,nullptr))==UINT64_C(0x12345678abcdef00),"native thread identity retains 64 bits");
    check(Java_sun_nio_ch_NativeThread_supportPendingSignals0(env,nullptr)==JNI_FALSE,"actual BSD pending-signal policy");
    Java_sun_nio_ch_NativeThread_signal(env,nullptr,static_cast<jlong>(UINT64_C(0x23456789abcdef01)));
    check(!env->ExceptionCheck() && last_signal==23 && last_thread==UINT64_C(0x23456789abcdef01) && signal_calls==1,"interrupt targets correct native thread");
    errno=EIO;signal_code=ESRCH;Java_sun_nio_ch_NativeThread_signal(env,nullptr,2);exception(env,ESRCH);
    env->DeleteLocalRef(fd);env->DeleteLocalRef(other);env->DeleteLocalRef(clazz);check(vm->DestroyJavaVM()==0,"actual VM shutdown");
    printf("NIO_STREAM_REFERENCE_PASS checks=%d create=0 destroy=0\n",checks);
}
