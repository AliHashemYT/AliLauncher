// Desktop-only injection. Never linked into a PS4 artifact.
#include <windows.h>
#include <jni.h>
#include <stdio.h>
#include <stdarg.h>
#include <string>
#include <vector>
#include <map>
#include <errno.h>
#include <string.h>
#include "orbis_fs.h"
#include "kernel_api.h"
#include "../openjdk/orbis_file_stat.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
extern "C" {
#include "jni_util.h"
}
static std::string root;
static HMODULE java_dll;
static std::map<int,std::vector<unsigned char>> directories;
static int next_fd=40, opens, closes, checks;
static void check(bool ok,const char* name) {
    if(!ok){fprintf(stderr,"FAIL %s\n",name);exit(30);} ++checks;
}
static int encoded(int error){return static_cast<int>(0x80020000U|static_cast<unsigned>(error));}
static std::string host(const char* path){
    check(path && (!strcmp(path,"/fixture") || !strncmp(path,"/fixture/",9)),"fixture path boundary");
    return root+std::string(path+8);
}
static void entry(std::vector<unsigned char>& data,const char* name){
    size_t at=data.size(),count=strlen(name),size=(count+12)&~size_t(3);
    data.resize(at+size);uint32_t inode=1;uint16_t length=static_cast<uint16_t>(size);
    memcpy(data.data()+at,&inode,4);memcpy(data.data()+at+4,&length,2);
    data[at+7]=static_cast<unsigned char>(count);memcpy(data.data()+at+8,name,count+1);
}
extern "C" int ps4jvm_raw_stat(const char* path,Ps4jvmNativeStat* value){
    WIN32_FILE_ATTRIBUTE_DATA data;
    if(!GetFileAttributesExA(host(path).c_str(),GetFileExInfoStandard,&data))return encoded(ENOENT);
    *value={};value->mode=(data.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)?0040755:0100644;
    value->links=1;value->device=1;value->inode=static_cast<uint32_t>(strlen(path));
    value->bytes=(static_cast<int64_t>(data.nFileSizeHigh)<<32)|data.nFileSizeLow;
    return 0;
}
extern "C" int ps4jvm_fs_kernel_access(const char* path,int,int* error){
    if(GetFileAttributesA(host(path).c_str())==INVALID_FILE_ATTRIBUTES){*error=ENOENT;return -1;}
    *error=0;return 0;
}
extern "C" int ps4jvm_fs_kernel_open(const char* path,int flags,uint32_t){
    check((flags&0x20000)!=0,"directory-only kernel fixture");
    WIN32_FIND_DATAA data;HANDLE search=FindFirstFileA((host(path)+"/*").c_str(),&data);
    if(search==INVALID_HANDLE_VALUE)return encoded(ENOENT);
    std::vector<unsigned char> entries;
    do {entry(entries,data.cFileName);}while(FindNextFileA(search,&data));FindClose(search);
    ++opens;int fd=next_fd++;directories[fd]=std::move(entries);return fd;
}
extern "C" int ps4jvm_fs_kernel_getdents(int fd,char* data,int capacity){
    auto found=directories.find(fd);if(found==directories.end())return encoded(EBADF);
    if(found->second.size()>static_cast<size_t>(capacity))return encoded(EINVAL);
    int count=static_cast<int>(found->second.size());memcpy(data,found->second.data(),count);
    found->second.clear();return count;
}
extern "C" int ps4jvm_fs_kernel_close(int fd){
    if(!directories.erase(fd))return encoded(EBADF);++closes;return 0;
}
extern "C" size_t ps4jvm_fs_kernel_read(int,void*,size_t){return static_cast<size_t>(static_cast<int64_t>(encoded(ENOSYS)));}
extern "C" size_t ps4jvm_fs_kernel_write(int,const void*,size_t){return static_cast<size_t>(static_cast<int64_t>(encoded(ENOSYS)));}
extern "C" char* getcwd(char*,size_t){return nullptr;}
template<class T> static T imported(const char* name){
    T value=reinterpret_cast<T>(GetProcAddress(java_dll,name));check(value!=nullptr,name);return value;
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowByName(JNIEnv* env,const char* type,const char* text){imported<decltype(&JNU_ThrowByName)>("JNU_ThrowByName")(env,type,text);}
extern "C" JNIEXPORT void JNICALL JNU_ThrowNullPointerException(JNIEnv* env,const char* text){imported<decltype(&JNU_ThrowNullPointerException)>("JNU_ThrowNullPointerException")(env,text);}
extern "C" JNIEXPORT jobject JNICALL JNU_NewObjectByName(JNIEnv* env,const char* type,const char* signature,...){
    check(!strcmp(signature,"(I)V"),"UnixException constructor");va_list args;va_start(args,signature);int error=va_arg(args,int);va_end(args);
    return imported<decltype(&JNU_NewObjectByName)>("JNU_NewObjectByName")(env,type,signature,error);
}
int main(int argc,char** argv){
    check(argc==4,"arguments");root=argv[3];HMODULE jvm=LoadLibraryA(argv[1]);check(jvm!=nullptr,"JVM load");
    auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(jvm,"JNI_CreateJavaVM"));check(create!=nullptr,"JVM export");
    std::string patch="--patch-module=java.base="+std::string(argv[2]);
    JavaVMOption options[]={{patch.data(),nullptr},{const_cast<char*>("-Dsun.nio.fs.chdirAllowed=true"),nullptr},{const_cast<char*>("-Xmx32m"),nullptr}};
    JavaVMInitArgs args={JNI_VERSION_1_8,3,options,JNI_FALSE};JavaVM* vm=nullptr;JNIEnv* env=nullptr;
    check(!create(&vm,reinterpret_cast<void**>(&env),&args)&&vm&&env,"JVM create");java_dll=GetModuleHandleA("java.dll");check(java_dll!=nullptr,"JNU library");
    jclass type=env->FindClass("java/lang/Class");auto for_name=env->GetStaticMethodID(type,"forName","(Ljava/lang/String;ZLjava/lang/ClassLoader;)Ljava/lang/Class;");
    auto name=env->NewStringUTF("sun.nio.fs.UnixNativeDispatcher");
    auto dispatcher=static_cast<jclass>(env->CallStaticObjectMethod(type,for_name,name,JNI_FALSE,nullptr));
    if(env->ExceptionCheck())env->ExceptionDescribe();check(dispatcher&&!env->ExceptionCheck(),"dispatcher load without initialization");
#define METHOD(name,signature) {const_cast<char*>(#name),const_cast<char*>(signature),reinterpret_cast<void*>(&Java_sun_nio_fs_UnixNativeDispatcher_##name)}
    JNINativeMethod methods[]={METHOD(init,"()I"),METHOD(stat0,"(JLsun/nio/fs/UnixFileAttributes;)V"),METHOD(strerror,"(I)[B"),METHOD(getcwd,"()[B"),
        METHOD(stat1,"(J)I"),METHOD(exists0,"(J)Z"),METHOD(access0,"(JI)V"),METHOD(open0,"(JII)I"),METHOD(close0,"(I)V"),
        METHOD(read,"(IJI)I"),METHOD(write,"(IJI)I"),METHOD(opendir0,"(J)J"),METHOD(readdir,"(J)[B"),METHOD(closedir,"(J)V")};
#undef METHOD
    check(!env->RegisterNatives(dispatcher,methods,sizeof(methods)/sizeof(methods[0])),"register production natives");
    auto fixture=env->FindClass("sun/nio/fs/ProviderReference");
    if(env->ExceptionCheck())env->ExceptionDescribe();check(fixture&&!env->ExceptionCheck(),"provider fixture");
    auto run=env->GetStaticMethodID(fixture,"run","()I");check(run!=nullptr,"run method");int result=env->CallStaticIntMethod(fixture,run);
    if(env->ExceptionCheck())env->ExceptionDescribe();check(!env->ExceptionCheck()&&result==15,"actual BSD Files API checks");
    check(opens==closes&&opens==1&&directories.empty(),"directory lifecycle balanced");
    check(!vm->DestroyJavaVM(),"JVM destroy");printf("BSD_PROVIDER_REFERENCE_PASS java=%d native=%d opens=%d closes=%d\n",result,checks,opens,closes);
}
