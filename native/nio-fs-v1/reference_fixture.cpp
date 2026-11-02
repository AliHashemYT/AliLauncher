// Desktop-only kernel injection. Calls the production backend and real JNI;
// this fixture is never linked into a console archive or package.
#include <windows.h>
#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <string>
#include <vector>
#include <thread>
#include <atomic>
#include "orbis_fs.h"
#include "kernel_api.h"
#include "../openjdk/orbis_file_stat.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"

namespace {
int checks, open_calls, close_calls, read_calls, write_calls, access_calls, dents_calls;
int open_fault, close_fault, transfer_fault, access_fault, dents_fault, stat_fault;
int last_flags, live_handles;
std::vector<unsigned char> records;
bool real_files;
std::string fixture_root;
HANDLE file_handle = INVALID_HANDLE_VALUE;
std::vector<std::string> real_names;
void check(bool ok, const char* name) {
    if (!ok) { fprintf(stderr,"FAIL: %s (checks=%d)\n",name,checks); exit(30); }
    ++checks;
}
int encoded(int error) { return static_cast<int>(0x80020000U | static_cast<unsigned>(error)); }
size_t encoded_size(int error) { return static_cast<size_t>(static_cast<int64_t>(encoded(error))); }
void entry(std::vector<unsigned char>& data,const std::string& name,uint32_t inode=5) {
    const size_t at=data.size(), size=(name.size()+9+3)&~size_t(3);
    data.resize(at+size,0);const uint16_t length=static_cast<uint16_t>(size);
    memcpy(data.data()+at,&inode,4);memcpy(data.data()+at+4,&length,2);
    data[at+6]=8;data[at+7]=static_cast<unsigned char>(name.size());
    memcpy(data.data()+at+8,name.c_str(),name.size()+1);
}
void reset() {
    open_fault=close_fault=transfer_fault=access_fault=dents_fault=stat_fault=0;
    open_calls=close_calls=read_calls=write_calls=access_calls=dents_calls=0;
    records.clear();entry(records,".");entry(records,"..");
    entry(records,"default_local.policy");entry(records,"default_US_export.policy");
}
uint64_t directory() {
    uint64_t handle=0;dents_calls=0;
    check(ps4jvm_fs_opendir("/policy",&handle)==0 && handle,"open directory");return handle;
}
void expect_name(uint64_t handle,const char* expected) {
    char name[256];size_t bytes=99;
    check(ps4jvm_fs_readdir(handle,name,sizeof(name),&bytes)==0 &&
          bytes==strlen(expected) && !memcmp(name,expected,bytes+1),"directory name bytes");
}
void unix_exception(JNIEnv* env,int error) {
    jthrowable ex=env->ExceptionOccurred();check(ex!=nullptr,"real pending exception");env->ExceptionClear();
    jclass clazz=env->FindClass("sun/nio/fs/UnixException");
    check(clazz && env->IsInstanceOf(ex,clazz),"source-built UnixException type");
    auto field=env->GetFieldID(clazz,"errno","I");
    check(field && env->GetIntField(ex,field)==error,"actual exception errno");
    env->DeleteLocalRef(ex);env->DeleteLocalRef(clazz);
}
}
extern "C" int ps4jvm_fs_kernel_open(const char* path,int flags,uint32_t mode) {
    ++open_calls;last_flags=flags;
    if(open_fault==1)return encoded(ENOENT);
    if(open_fault==2)return -19;
    if(open_fault==3 && open_calls<4)return encoded(EINTR);
    if(open_fault==4)return encoded(EINTR);
    if(real_files) {
        if(flags&0x20000) {
            real_names.clear();WIN32_FIND_DATAA info;
            HANDLE search=FindFirstFileA((fixture_root+"\\*").c_str(),&info);
            if(search==INVALID_HANDLE_VALUE)return encoded(ENOENT);
            do { real_names.emplace_back(info.cFileName); } while(FindNextFileA(search,&info));
            FindClose(search);records.clear();
            for(const auto& name:real_names)entry(records,name);
        } else {
            const char* leaf=strrchr(path,'/');leaf=leaf?leaf+1:path;
            file_handle=CreateFileA((fixture_root+"\\"+leaf).c_str(),GENERIC_READ,FILE_SHARE_READ,
                                    nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
            if(file_handle==INVALID_HANDLE_VALUE)return encoded(ENOENT);
        }
    }
    (void)mode;++live_handles;return 42;
}
extern "C" int ps4jvm_fs_kernel_close(int) {
    ++close_calls;--live_handles;
    if(real_files && file_handle!=INVALID_HANDLE_VALUE){CloseHandle(file_handle);file_handle=INVALID_HANDLE_VALUE;}
    return close_fault?encoded(close_fault):0;
}
extern "C" int ps4jvm_fs_kernel_access(const char*,int,int* error) {
    ++access_calls;*error=0;
    if(access_fault==1){*error=EACCES;return -1;}
    if(access_fault==2)return -1;
    if(access_fault==3 && access_calls<4){*error=EINTR;return -1;}
    if(access_fault==4){*error=EINTR;return -1;}
    if(access_fault==5){*error=EACCES;return 1;}
    return 0;
}
extern "C" size_t ps4jvm_fs_kernel_read(int,void* data,size_t bytes) {
    ++read_calls;
    if(transfer_fault==1)return encoded_size(EACCES);
    if(transfer_fault==2)return bytes+1;
    if(transfer_fault==3 && read_calls<4)return encoded_size(EINTR);
    if(transfer_fault==4)return encoded_size(EINTR);
    if(transfer_fault==5)return 0;
    if(transfer_fault==6)return static_cast<uint32_t>(encoded(EACCES));
    if(transfer_fault==7)return (UINT64_C(0x1234)<<32)|static_cast<uint32_t>(encoded(EACCES));
    if(real_files){DWORD done=0;return ReadFile(file_handle,data,static_cast<DWORD>(bytes),&done,nullptr)?done:encoded_size(EIO);}
    const size_t length=bytes<6?bytes:6;
    if(length)memcpy(data,"policy",length);return length;
}
extern "C" size_t ps4jvm_fs_kernel_write(int,const void*,size_t bytes) {
    ++write_calls;
    if(transfer_fault==1)return encoded_size(ENOSPC);
    if(transfer_fault==2)return bytes+1;
    if(transfer_fault==3 && write_calls<4)return encoded_size(EINTR);
    if(transfer_fault==4)return encoded_size(EINTR);
    return bytes>2?2:bytes;
}
extern "C" int ps4jvm_fs_kernel_getdents(int,char* data,int capacity) {
    ++dents_calls;
    if(dents_fault==1)return encoded(EACCES);
    if(dents_fault==2)return encoded(EINTR);
    if(dents_fault==3 && dents_calls<4)return encoded(EINTR);
    if(dents_fault==4){data[capacity]^=1;return 0;}
    if(dents_fault==5)return capacity+1;
    if(dents_fault!=6 && dents_calls>(dents_fault==3?4:1))return 0;
    if(records.size()>static_cast<size_t>(capacity))return encoded(EINVAL);
    memcpy(data,records.data(),records.size());return static_cast<int>(records.size());
}
extern "C" int ps4jvm_raw_stat(const char*,Ps4jvmNativeStat* value) {
    if(stat_fault)return encoded(ENOENT);
    *value={};value->device=1;value->inode=23;value->mode=0100644;value->links=1;value->bytes=193;
    return 0;
}
extern "C" char* getcwd(char*,size_t) { return nullptr; }

int main(int argc,char** argv) {
    check(argc==4,"fixture arguments");fixture_root=argv[3];reset();
    char buffer[512]{};int fd=77,done=77;size_t bytes=77;uint64_t token=77;
    check(ps4jvm_fs_open(nullptr,0,0,&fd)==EFAULT && fd==-1,"null path rejected");
    check(ps4jvm_fs_open("",0,0,&fd)==ENOENT,"empty path");
    std::string overlong(4096,'x');
    check(ps4jvm_fs_open(overlong.c_str(),0,0,&fd)==ENAMETOOLONG,"unterminated bounded path");
    check(ps4jvm_fs_open("/x",0,-1,&fd)==EINVAL && open_calls==0,"invalid mode no syscall");
    check(ps4jvm_fs_open("/x",0,0,nullptr)==EINVAL,"null fd output");
    check(ps4jvm_fs_access("/x",8)==EINVAL && access_calls==0,"invalid access mask");
    check(ps4jvm_fs_access("/x",4)==0,"access success");
    access_fault=1;check(ps4jvm_fs_access("/x",4)==EACCES,"readability denial retained");
    access_fault=2;check(ps4jvm_fs_access("/x",4)==EIO,"missing kernel errno refused");
    access_fault=3;access_calls=0;check(ps4jvm_fs_access("/x",0)==0 && access_calls==4,"access EINTR bounded recovery");
    access_fault=4;access_calls=0;check(ps4jvm_fs_access("/x",0)==EINTR && access_calls==4,"access interruption limit");
    access_fault=5;check(ps4jvm_fs_access("/x",0)==EIO,"invalid access convention");reset();
    open_fault=1;check(ps4jvm_fs_open("/x",0,0,&fd)==ENOENT && fd==-1,"open error clears output");
    open_fault=2;check(ps4jvm_fs_open("/x",0,0,&fd)==EIO,"unknown native error refused");
    open_fault=3;open_calls=0;check(ps4jvm_fs_open("/x",0,0,&fd)==0 && fd==42 && open_calls==4,"open EINTR recovery");
    check(ps4jvm_fs_close(fd)==0,"close opened fd");
    open_fault=4;open_calls=0;check(ps4jvm_fs_open("/x",0,0,&fd)==EINTR && open_calls==4,"open interruption limit");reset();
    check(ps4jvm_fs_close(-1)==EBADF && close_calls==0,"negative close no syscall");
    check(ps4jvm_fs_read(-1,buffer,2,&done)==EBADF && done==0,"invalid read fd");
    check(ps4jvm_fs_read(42,buffer,-1,&done)==EINVAL,"negative read length");
    check(ps4jvm_fs_read(42,nullptr,2,&done)==EFAULT,"null read buffer");
    check(ps4jvm_fs_read(42,buffer,2,nullptr)==EINVAL,"null count output");
    check(ps4jvm_fs_read(42,nullptr,0,&done)==0 && !done,"zero byte transfer");
    check(ps4jvm_fs_read(42,buffer,20,&done)==0 && done==6 && !memcmp(buffer,"policy",6),"short read retained");
    check(ps4jvm_fs_write(42,buffer,20,&done)==0 && done==2,"partial write retained");
    for(int fault=1;fault<=7;++fault) {
        transfer_fault=fault;read_calls=0;done=77;
        const int expected=fault==1||fault==6?EACCES:fault==2||fault==7?EPROTO:fault==4?EINTR:0;
        check(ps4jvm_fs_read(42,buffer,20,&done)==expected,"read fault policy");
        check(expected?done==0:fault==5?done==0:done==6,"read output on error/EOF/retry");
        if(fault==3||fault==4)check(read_calls==4,"bounded read retries");
    }
    for(int fault=1;fault<=4;++fault){transfer_fault=fault;write_calls=0;
        check(ps4jvm_fs_write(42,buffer,20,&done)==(fault==1?ENOSPC:fault==2?EPROTO:fault==4?EINTR:0),"write faults/retries");
        if(fault>=3)check(write_calls==4,"bounded write retries");}
    reset();token=directory();
    check(last_flags==(0x20000|0x100000),"BSD directory and close-on-exec flags");
    expect_name(token,".");expect_name(token,"..");expect_name(token,"default_local.policy");expect_name(token,"default_US_export.policy");
    check(ps4jvm_fs_readdir(token,buffer,sizeof(buffer),&bytes)==0 && !bytes,"EOF distinct from error");
    const int calls=dents_calls;
    check(ps4jvm_fs_readdir(token,buffer,sizeof(buffer),&bytes)==0 && !bytes && dents_calls==calls,"EOF cached");
    check(ps4jvm_fs_closedir(token)==0,"directory cleanup");
    check(ps4jvm_fs_closedir(token)==EBADF,"double close rejected");
    auto next=directory();check(next!=token,"generation changes on reuse");
    check(ps4jvm_fs_readdir(token,buffer,sizeof(buffer),&bytes)==EBADF,"stale read rejected");
    check(ps4jvm_fs_closedir(token)==EBADF,"stale close cannot close replacement");
    check(ps4jvm_fs_closedir(next)==0,"replacement still live");
    check(ps4jvm_fs_readdir(UINT64_MAX,buffer,sizeof(buffer),&bytes)==EBADF,"arbitrary token rejected");
    check(ps4jvm_fs_readdir(0,buffer,sizeof(buffer),&bytes)==EBADF,"zero token rejected");
    check(ps4jvm_fs_readdir(0,buffer,255,&bytes)==EINVAL,"small name buffer rejected");
    check(ps4jvm_fs_opendir("/x",nullptr)==EINVAL,"null token output rejected");
    for(int fault=1;fault<=6;++fault) {
        reset();token=directory();dents_fault=fault;
        if(fault==6){records.assign(8,0);records[4]=8;}
        const int expected=fault==1?EACCES:fault==2?EINTR:fault==4?EFAULT:fault==5?EPROTO:fault==6?EAGAIN:0;
        check(ps4jvm_fs_readdir(token,buffer,sizeof(buffer),&bytes)==expected,"getdents fault/guard/progress");
        if(fault==2)check(dents_calls==4,"bounded getdents retry");
        if(fault==3)check(dents_calls==4 && bytes==1 && buffer[0]=='.',"getdents retry succeeds");
        if(fault==6)check(dents_calls==64,"deleted-only batches bounded");
        if(fault==4||fault==5){int before=dents_calls;check(ps4jvm_fs_readdir(token,buffer,sizeof(buffer),&bytes)==expected && dents_calls==before,"poisoned stream stops syscalls");}
        check(ps4jvm_fs_closedir(token)==0,"fault stream cleanup");
    }
    for(int malformed=0;malformed<9;++malformed) {
        reset();records.clear();entry(records,"valid");const size_t at=records.size();entry(records,"bad");
        if(malformed==0){records[at+4]=0;records[at+5]=0;}
        if(malformed==1)records[at+4]=10;
        if(malformed==2){records[at+4]=0xfc;records[at+5]=0xff;}
        if(malformed==3)records[at+7]=255;
        if(malformed==4)records[at+8+3]='x';
        if(malformed==5)records[at+8]=0;
        if(malformed==6)records[at+9]='/';
        if(malformed==7)records.resize(at+7);
        if(malformed==8)records[at+7]=0;
        token=directory();check(ps4jvm_fs_readdir(token,buffer,sizeof(buffer),&bytes)==EPROTO && !bytes,"whole batch validated before publishing first name");
        check(ps4jvm_fs_closedir(token)==0,"malformed batch cleanup");
    }
    reset();records.clear();entry(records,"deleted",0);std::string longest(255,'x');longest[1]=static_cast<char>(0xc3);longest[2]=static_cast<char>(0xa9);entry(records,longest);
    token=directory();expect_name(token,longest.c_str());check(ps4jvm_fs_closedir(token)==0,"max raw-byte name cleanup");
    reset();std::vector<uint64_t> held;
    for(int i=0;i<64;++i)held.push_back(directory());
    const int opened=open_calls;
    check(ps4jvm_fs_opendir("/x",&token)==EMFILE && !token && open_calls==opened,"capacity failure opens no fd");
    for(auto handle:held)check(ps4jvm_fs_closedir(handle)==0,"capacity cleanup");
    reset();token=directory();close_fault=EINTR;
    check(ps4jvm_fs_closedir(token)==EINTR && close_calls==1,"interrupted close attempted once");
    check(ps4jvm_fs_closedir(token)==EBADF && close_calls==1,"interrupted directory invalidated");
    reset();
    std::atomic<bool> threads_ok{true};
    std::vector<std::thread> threads;
    // Only registry operations race here; injected counters are under the
    // production directory lock. No JNI calls from unattached native threads.
    for(int i=0;i<8;++i)threads.emplace_back([&]{for(int n=0;n<100;++n){uint64_t h=0;if(ps4jvm_fs_opendir("/x",&h)||ps4jvm_fs_closedir(h))threads_ok=false;}});
    for(auto& thread:threads)thread.join();
    check(threads_ok.load() && live_handles==0 && open_calls==800 && close_calls==800,"800 concurrent lifecycles without leaks");
    const int native_checks=checks;
    HMODULE jvm=LoadLibraryA(argv[1]);check(jvm!=nullptr,"load actual host JVM");
    auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(jvm,"JNI_CreateJavaVM"));
    check(create!=nullptr,"JNI create export");
    std::string option="--patch-module=java.base="+std::string(argv[2]);
    JavaVMOption options[1]={{const_cast<char*>(option.c_str()),nullptr}};
    JavaVMInitArgs args{};args.version=JNI_VERSION_1_8;args.nOptions=1;args.options=options;
    JavaVM* vm=nullptr;JNIEnv* env=nullptr;
    check(create(&vm,reinterpret_cast<void**>(&env),&args)==0 && vm && env,"real JVM creation");
    reset();
    check(Java_sun_nio_fs_UnixNativeDispatcher_stat1(env,nullptr,reinterpret_cast<jlong>("/x"))==0100644,"JNI stat1 mode");
    check(Java_sun_nio_fs_UnixNativeDispatcher_exists0(env,nullptr,reinterpret_cast<jlong>("/x"))==JNI_TRUE,"JNI exists true");
    stat_fault=1;
    check(Java_sun_nio_fs_UnixNativeDispatcher_stat1(env,nullptr,reinterpret_cast<jlong>("/missing"))==0 && !env->ExceptionCheck(),"stat1 failure is zero without exception");
    check(Java_sun_nio_fs_UnixNativeDispatcher_exists0(env,nullptr,reinterpret_cast<jlong>("/missing"))==JNI_FALSE && !env->ExceptionCheck(),"exists failure is false without exception");
    access_fault=1;Java_sun_nio_fs_UnixNativeDispatcher_access0(env,nullptr,reinterpret_cast<jlong>("/x"),4);unix_exception(env,EACCES);
    open_fault=1;check(Java_sun_nio_fs_UnixNativeDispatcher_open0(env,nullptr,reinterpret_cast<jlong>("/missing"),0,0)==-1,"JNI failed open value");unix_exception(env,ENOENT);
    Java_sun_nio_fs_UnixNativeDispatcher_close0(env,nullptr,-1);unix_exception(env,EBADF);
    reset();token=static_cast<uint64_t>(Java_sun_nio_fs_UnixNativeDispatcher_opendir0(env,nullptr,reinterpret_cast<jlong>("/policy")));
    check(token && !env->ExceptionCheck(),"JNI open directory");
    for(const char* name:{".","..","default_local.policy","default_US_export.policy"}) {
        auto array=Java_sun_nio_fs_UnixNativeDispatcher_readdir(env,nullptr,static_cast<jlong>(token));
        check(array && !env->ExceptionCheck() && env->GetArrayLength(array)==static_cast<int>(strlen(name)),"real JNI byte array name length");
        memset(buffer,0,sizeof(buffer));env->GetByteArrayRegion(array,0,env->GetArrayLength(array),reinterpret_cast<jbyte*>(buffer));
        check(!env->ExceptionCheck() && !strcmp(buffer,name),"real JNI byte array name bytes");env->DeleteLocalRef(array);
    }
    check(!Java_sun_nio_fs_UnixNativeDispatcher_readdir(env,nullptr,static_cast<jlong>(token)) && !env->ExceptionCheck(),"JNI EOF null without exception");
    Java_sun_nio_fs_UnixNativeDispatcher_closedir(env,nullptr,static_cast<jlong>(token));check(!env->ExceptionCheck(),"JNI directory close");
    Java_sun_nio_fs_UnixNativeDispatcher_readdir(env,nullptr,static_cast<jlong>(token));unix_exception(env,EBADF);
    reset();transfer_fault=1;
    check(Java_sun_nio_fs_UnixNativeDispatcher_read(env,nullptr,42,reinterpret_cast<jlong>(buffer),20)==-1,"JNI read error value");unix_exception(env,EACCES);
    check(Java_sun_nio_fs_UnixNativeDispatcher_write(env,nullptr,42,reinterpret_cast<jlong>(buffer),20)==-1,"JNI write error value");unix_exception(env,ENOSPC);
    // Actual host file bytes through injected Windows kernel functions. This
    // does not run the host's Unix filesystem provider or claim PS4 I/O.
    reset();real_files=true;token=directory();
    std::vector<std::string> found;
    for(;;){auto array=Java_sun_nio_fs_UnixNativeDispatcher_readdir(env,nullptr,static_cast<jlong>(token));check(!env->ExceptionCheck(),"host directory JNI no exception");if(!array)break;
        std::string name(static_cast<size_t>(env->GetArrayLength(array)),0);env->GetByteArrayRegion(array,0,static_cast<jsize>(name.size()),reinterpret_cast<jbyte*>(name.data()));
        found.push_back(name);env->DeleteLocalRef(array);}
    Java_sun_nio_fs_UnixNativeDispatcher_closedir(env,nullptr,static_cast<jlong>(token));check(!env->ExceptionCheck(),"host directory cleanup");
    for(const char* name:{"default_local.policy","default_US_export.policy"}) {
        bool included=false;for(auto& item:found)if(item==name)included=true;check(included,"enumerated actual policy fixture");
        auto descriptor=Java_sun_nio_fs_UnixNativeDispatcher_open0(env,nullptr,reinterpret_cast<jlong>(name),0,0);
        check(descriptor>=0 && !env->ExceptionCheck(),"open actual host policy through JNI");std::string actual;
        for(;;){int length=Java_sun_nio_fs_UnixNativeDispatcher_read(env,nullptr,descriptor,reinterpret_cast<jlong>(buffer),17);check(length>=0 && !env->ExceptionCheck(),"actual host chunk read");if(!length)break;actual.append(buffer,length);}
        Java_sun_nio_fs_UnixNativeDispatcher_close0(env,nullptr,descriptor);check(!env->ExceptionCheck(),"actual host policy close");
        FILE* original=fopen((fixture_root+"\\"+name).c_str(),"rb");check(original!=nullptr,"independent comparison open");
        std::string expected;for(;;){size_t length=fread(buffer,1,sizeof(buffer),original);expected.append(buffer,length);if(!length)break;}fclose(original);
        check(actual==expected && !actual.empty(),"exact source policy bytes via production JNI");
    }
    real_files=false;check(live_handles==0,"all injected handles closed");
    check(vm->DestroyJavaVM()==0,"actual VM destruction");
    printf("NIO_FS_REFERENCE_PASS native=%d total=%d lifecycleStress=800 sourcePolicies=2 create=0 destroy=0\n",native_checks,checks);
}
