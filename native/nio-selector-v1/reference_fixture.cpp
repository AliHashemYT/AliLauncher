#include <windows.h>
#include <jni.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <initializer_list>
#include "reference_api.h"
#include "sun_nio_ch_KQueue.h"
#include "sun_nio_ch_IOUtil.h"
#include "sun_nio_ch_Net.h"
namespace {
int checks,queue_error,event_error,event_interrupts,event_count,queue_calls,event_calls;
int pipe_error,fcntl_failure,fcntl_calls,close_calls,last_closes[4],write_error,write_interrupts,write_calls;
int read_error,read_interrupts,read_calls,read_chunks,helper_calls;
int fdflags[2]; bool poll_mode; int64_t expected_timeout; int expected_capacity;
void check(bool v,const char* s){if(!v){fprintf(stderr,"FAIL %s checks=%d\n",s,checks);exit(30);}++checks;}
void exception(JNIEnv* e,int error){auto x=e->ExceptionOccurred();check(x!=nullptr,"pending exception");e->ExceptionClear();
    auto c=e->FindClass("java/io/IOException");check(c && e->IsInstanceOf(x,c),"actual IOException type");
    auto m=e->GetMethodID(c,"getMessage","()Ljava/lang/String;");auto t=(jstring)e->CallObjectMethod(x,m);auto b=e->GetStringUTFChars(t,nullptr);
    char wanted[40];snprintf(wanted,sizeof(wanted),"errno=%d",error);check(b && strstr(b,wanted),"original SDK errno message");
    e->ReleaseStringUTFChars(t,b);e->DeleteLocalRef(t);e->DeleteLocalRef(c);e->DeleteLocalRef(x);
}
void reset(){pipe_error=fcntl_failure=fcntl_calls=close_calls=write_error=write_interrupts=write_calls=read_error=read_interrupts=read_calls=read_chunks=0;
    memset(last_closes,0,sizeof(last_closes));fdflags[0]=0x80;fdflags[1]=0x100;}
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowIOExceptionWithLastError(JNIEnv* e,const char* message){
    int v=errno;char text[180];snprintf(text,sizeof(text),"%s errno=%d",message,v);auto c=e->FindClass("java/io/IOException");if(c){e->ThrowNew(c,text);e->DeleteLocalRef(c);}}
extern "C" JNIEXPORT void JNICALL JNU_ThrowOutOfMemoryError(JNIEnv* e,const char* message){
    auto c=e->FindClass("java/lang/OutOfMemoryError");if(c){e->ThrowNew(c,message);e->DeleteLocalRef(c);}}
extern "C" void initInetAddressIDs(JNIEnv*){++helper_calls;}
extern "C" jint fdval(JNIEnv* e,jobject fd){auto c=e->GetObjectClass(fd);auto f=e->GetFieldID(c,"fd","I");int v=e->GetIntField(fd,f);e->DeleteLocalRef(c);return v;}
extern "C" int ref_kqueue(){++queue_calls;if(queue_error){errno=queue_error;return -1;}return 63;}
extern "C" int ref_kevent(int q,const kevent* change,int changes,kevent* out,int capacity,const ReferenceTimespec* timeout){
    ++event_calls;check(q==63,"actual queue descriptor forwarded");
    if(!poll_mode){check(changes==1 && change && !out && capacity==0 && !timeout,"registration call shape");
        check(change->ident==37 && change->filter==TARGET_EVFILT_READ && change->flags==(TARGET_EV_ADD|TARGET_EV_CLEAR),"change descriptor/filter/flags");
        check(change->fflags==0 && change->data==0 && !change->udata,"all auxiliary change bytes initialized");}
    else {check(!change && changes==0 && out && capacity==expected_capacity,"poll call shape");
        if(expected_timeout<0)check(!timeout,"negative timeout has null timespec");
        else check(timeout && timeout->tv_sec==expected_timeout/1000 && timeout->tv_nsec==(expected_timeout%1000)*1000000,"exact 64-bit millisecond conversion");}
    if(event_interrupts){--event_interrupts;errno=TARGET_EINTR;return -1;}
    if(event_error){errno=event_error;return -1;}
    if(poll_mode){check(event_count<=capacity,"bounded injected event count");for(int i=0;i<event_count;++i){
        out[i]={};out[i].ident=37+i;out[i].filter=i%2?TARGET_EVFILT_WRITE:TARGET_EVFILT_READ;
        out[i].flags=TARGET_EV_EOF;out[i].fflags=0x1234;out[i].data=INT64_C(0x100000003);out[i].udata=(void*)UINT64_C(0xabcddcba12344321);}}
    return poll_mode?event_count:0;
}
extern "C" int ref_pipe(int* fd){if(pipe_error){errno=pipe_error;return -1;}fd[0]=37;fd[1]=38;return 0;}
extern "C" int ref_fcntl(int fd,int op,...){++fcntl_calls;check(fd==37||fd==38,"pipe descriptor forwarded");
    check(op==TARGET_F_GETFL||op==TARGET_F_SETFL,"real SDK fcntl operation");
    if(fcntl_calls==fcntl_failure){errno=TARGET_EIO;return -1;}
    if(op==TARGET_F_GETFL)return fdflags[fd-37];va_list args;va_start(args,op);fdflags[fd-37]=va_arg(args,int);va_end(args);return 0;}
extern "C" int ref_close(int fd){check(close_calls<4,"bounded cleanup calls");last_closes[close_calls++]=fd;errno=TARGET_EBADF;return -1;}
extern "C" int64_t ref_write(int fd,const void* data,size_t size){++write_calls;check(fd==38 && size==1 && *(const unsigned char*)data==0xa5,"wakeup byte and descriptor");
    if(write_interrupts){--write_interrupts;errno=TARGET_EINTR;return -1;}if(write_error){errno=write_error;return -1;}return 1;}
extern "C" int64_t ref_read(int fd,void* data,size_t size){++read_calls;check(fd==37 && size==16,"drain descriptor and bounded buffer");
    if(read_interrupts){--read_interrupts;errno=TARGET_EINTR;return -1;}if(read_chunks){--read_chunks;memset(data,1,16);return 16;}
    errno=read_error?read_error:TARGET_EAGAIN;return -1;}

int main(int argc,char** argv){
    check(argc==2,"JVM path");auto module=LoadLibraryA(argv[1]);check(module!=nullptr,"load actual host JVM");
    auto create=(jint(JNICALL*)(JavaVM**,void**,void*))GetProcAddress(module,"JNI_CreateJavaVM");check(create!=nullptr,"create export");
    JavaVMInitArgs args{};args.version=JNI_VERSION_1_8;JavaVM* vm=nullptr;JNIEnv* e=nullptr;check(create(&vm,(void**)&e,&args)==0,"actual JVM create");
    check(sizeof(kevent)==32 && alignof(kevent)==8,"event ABI size/alignment");
    check(Java_sun_nio_ch_KQueue_keventSize(e,0)==32,"production event size");
    check(Java_sun_nio_ch_KQueue_identOffset(e,0)==0 && Java_sun_nio_ch_KQueue_filterOffset(e,0)==8 && Java_sun_nio_ch_KQueue_flagsOffset(e,0)==10,"production event offsets");
    check(Java_sun_nio_ch_KQueue_create(e,0)==63 && queue_calls==1,"real queue success");
    queue_error=TARGET_EMFILE;check(Java_sun_nio_ch_KQueue_create(e,0)==-5,"queue failure is IOS_THROWN");exception(e,TARGET_EMFILE);queue_error=0;
    event_interrupts=2;check(Java_sun_nio_ch_KQueue_register(e,0,63,37,TARGET_EVFILT_READ,TARGET_EV_ADD|TARGET_EV_CLEAR)==0 && event_calls==3,"registration EINTR retry");
    event_error=TARGET_EBADF;check(Java_sun_nio_ch_KQueue_register(e,0,63,37,TARGET_EVFILT_READ,TARGET_EV_ADD|TARGET_EV_CLEAR)==TARGET_EBADF && !e->ExceptionCheck(),"registration returns errno");event_error=0;
    poll_mode=true;
    struct Guard { uint64_t head;kevent events[256];uint64_t tail; } guarded;
    for(int cap: {1,256}) for(int64_t timeout: {INT64_C(-1),INT64_C(0),INT64_C(1),INT64_C(999),INT64_C(1000),INT64_C(2147483647),INT64_MAX}) {
        memset(&guarded,0xa5,sizeof(guarded));expected_capacity=cap;expected_timeout=timeout;event_count=cap==1?1:2;
        auto address=(jlong)(uintptr_t)guarded.events;check(Java_sun_nio_ch_KQueue_poll(e,0,63,address,cap,timeout)==event_count,"poll count");
        check(guarded.head==UINT64_C(0xa5a5a5a5a5a5a5a5)&&guarded.tail==guarded.head,"poll outer canaries");
        for(int i=0;i<event_count;++i)check(guarded.events[i].ident==(uintptr_t)(37+i) && guarded.events[i].filter==(i%2?TARGET_EVFILT_WRITE:TARGET_EVFILT_READ) && guarded.events[i].data==INT64_C(0x100000003) && guarded.events[i].udata==(void*)UINT64_C(0xabcddcba12344321),"event output fields retained");
        const auto* rest=(const unsigned char*)&guarded.events[event_count];size_t remain=sizeof(guarded.events)-event_count*sizeof(kevent);
        bool intact=true;for(size_t i=0;i<remain;++i)if(rest[i]!=0xa5)intact=false;check(intact,"no writes beyond returned events");
    }
    expected_timeout=0;expected_capacity=1;event_count=0;check(Java_sun_nio_ch_KQueue_poll(e,0,63,(jlong)(uintptr_t)guarded.events,1,0)==0,"empty poll is zero");
    event_interrupts=1;check(Java_sun_nio_ch_KQueue_poll(e,0,63,(jlong)(uintptr_t)guarded.events,1,0)==-3 && !e->ExceptionCheck(),"poll EINTR returns interrupted");
    event_error=TARGET_EBADF;check(Java_sun_nio_ch_KQueue_poll(e,0,63,(jlong)(uintptr_t)guarded.events,1,0)==-5,"poll error throws");exception(e,TARGET_EBADF);event_error=0;
    reset();jlong packed=Java_sun_nio_ch_IOUtil_makePipe(e,0,JNI_TRUE);check(packed==((jlong)37<<32|38) && fcntl_calls==0 && close_calls==0,"blocking pipe packs exact descriptors");
    reset();packed=Java_sun_nio_ch_IOUtil_makePipe(e,0,JNI_FALSE);check(packed==((jlong)37<<32|38) && fcntl_calls==4 && close_calls==0,"nonblocking pipe calls both fcntl pairs");
    check(fdflags[0]==(0x80|TARGET_O_NONBLOCK) && fdflags[1]==(0x100|TARGET_O_NONBLOCK),"existing flags preserved");
    reset();pipe_error=TARGET_EMFILE;check(Java_sun_nio_ch_IOUtil_makePipe(e,0,JNI_FALSE)==0 && close_calls==0 && fcntl_calls==0,"failed pipe has no owned descriptors");exception(e,TARGET_EMFILE);
    for(int fail=1;fail<=4;++fail){reset();fcntl_failure=fail;check(Java_sun_nio_ch_IOUtil_makePipe(e,0,JNI_FALSE)==0,"configuration failure returns no packed descriptor");
        check(fcntl_calls==fail && close_calls==2 && last_closes[0]==37 && last_closes[1]==38,"close each owned descriptor once after any flag failure");exception(e,TARGET_EIO);}
    auto c=e->FindClass("java/io/FileDescriptor");auto ctor=e->GetMethodID(c,"<init>","()V");auto field=e->GetFieldID(c,"fd","I");auto fd=e->NewObject(c,ctor);e->SetIntField(fd,field,37);
    reset();Java_sun_nio_ch_IOUtil_configureBlocking(e,0,fd,JNI_FALSE);check(!e->ExceptionCheck() && fdflags[0]==(0x80|TARGET_O_NONBLOCK),"actual FileDescriptor nonblocking");
    Java_sun_nio_ch_IOUtil_configureBlocking(e,0,fd,JNI_TRUE);check(!e->ExceptionCheck() && fdflags[0]==0x80,"blocking flag restored");
    reset();fcntl_failure=1;Java_sun_nio_ch_IOUtil_configureBlocking(e,0,fd,JNI_FALSE);check(fcntl_calls==1,"F_GETFL failure never writes flags");exception(e,TARGET_EIO);
    reset();write_interrupts=2;check(Java_sun_nio_ch_IOUtil_write1(e,0,38,(jbyte)0xa5)==1 && write_calls==3,"interrupted wakeup actually writes");
    reset();write_error=TARGET_EAGAIN;check(Java_sun_nio_ch_IOUtil_write1(e,0,38,(jbyte)0xa5)==-2 && !e->ExceptionCheck(),"full pipe is unavailable");
    reset();write_error=TARGET_EIO;check(Java_sun_nio_ch_IOUtil_write1(e,0,38,(jbyte)0xa5)==-5,"wakeup hard failure");exception(e,TARGET_EIO);
    reset();check(!Java_sun_nio_ch_IOUtil_drain(e,0,37) && !e->ExceptionCheck(),"empty drain");
    reset();read_interrupts=2;read_chunks=2;check(Java_sun_nio_ch_IOUtil_drain(e,0,37) && read_calls==5 && !e->ExceptionCheck(),"drain retries interruption and consumes available bytes");
    reset();read_error=TARGET_EIO;check(!Java_sun_nio_ch_IOUtil_drain(e,0,37),"drain error return");exception(e,TARGET_EIO);
    Java_sun_nio_ch_Net_initIDs(e,0);check(!e->ExceptionCheck() && helper_calls==1,"actual InetSocketAddress class/constructor metadata and shared cache call");
    check(Java_sun_nio_ch_Net_isExclusiveBindAvailable(e,0)==-1 && !Java_sun_nio_ch_Net_shouldShutdownWriteBeforeClose0(e,0),"pinned BSD Net policy");
    check(Java_sun_nio_ch_Net_pollinValue(e,0)==TARGET_POLLIN && Java_sun_nio_ch_Net_polloutValue(e,0)==TARGET_POLLOUT && Java_sun_nio_ch_Net_pollerrValue(e,0)==TARGET_POLLERR && Java_sun_nio_ch_Net_pollhupValue(e,0)==TARGET_POLLHUP && Java_sun_nio_ch_Net_pollnvalValue(e,0)==TARGET_POLLNVAL && Java_sun_nio_ch_Net_pollconnValue(e,0)==TARGET_POLLOUT,"all actual target poll flags");
    check(!e->ExceptionCheck(),"no final exception");e->DeleteLocalRef(fd);e->DeleteLocalRef(c);check(vm->DestroyJavaVM()==0,"clean host VM destruction");
    printf("SELECTOR_REFERENCE_PASS checks=%d create=0 destroy=0\n",checks);return 0;
}
