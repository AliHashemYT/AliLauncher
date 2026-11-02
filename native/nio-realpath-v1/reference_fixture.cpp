#include <windows.h>
#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <map>
#include <string>
#include <vector>
#include "realpath.h"
#include "../nio-mutation-v2/mutation.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
static int checks,calls,forced_error;
static std::map<std::string,unsigned> nodes;
static std::vector<std::string> visited;
static void check(bool yes,const char* name) { if(!yes) { fprintf(stderr,"FAIL %s at%d\n",name,checks);exit(32); } ++checks; }
extern "C" int ps4jvm_mut_lstat(const char* path,Ps4jvmNioMetadata* out) {
    ++calls;visited.emplace_back(path);*out={};if(forced_error)return forced_error;
    auto it=nodes.find(path);if(it==nodes.end())return ENOENT;out->mode=it->second;return 0;
}
struct Case { const char* path;const char* answer;int error; };
static void exception(JNIEnv* env,int error) {
    auto value=env->ExceptionOccurred();check(value!=nullptr,"real pending exception");env->ExceptionClear();
    auto type=env->FindClass("sun/nio/fs/UnixException");check(type && env->IsInstanceOf(value,type),"source UnixException class");
    auto field=env->GetFieldID(type,"errno","I");check(field && env->GetIntField(value,field)==error,"supplied errno");
    env->DeleteLocalRef(value);env->DeleteLocalRef(type);
}
int main(int argc,char** argv) {
    check(argc==4,"arguments");
    nodes={{"/",0040755},{"/a",0040755},{"/a/b",0040700},{"/a/b/c",0040755},
        {"/a/file",0100644},{"/a/b/c/file",0100600},{"/caf\xc3\xa9.txt",0100644},{"/link",0120777}};
    const Case cases[]={
        {"/","/",0},{"////","/",0},{"/./../..","/",0},{"/a/b/../file","/a/file",0},
        {"/a//b/./c/../","/a/b",0},{"/../../a/file","/a/file",0},
        {"/a/b/../../a/./file","/a/file",0},{"/a/b/c/file","/a/b/c/file",0},
        {"/caf\xc3\xa9.txt","/caf\xc3\xa9.txt",0},
        {"/missing/../a",nullptr,ENOENT},{"/missing",nullptr,ENOENT},{"/a/file/..",nullptr,ENOTDIR},
        {"/a/file/.",nullptr,ENOTDIR},{"/a/file/",nullptr,ENOTDIR},{"/a/file//",nullptr,ENOTDIR},
        {"/link",nullptr,ENOTSUP},{"/link/../a",nullptr,ENOTSUP},{"relative",nullptr,EINVAL},{"",nullptr,EINVAL}};
    struct Guard { uint64_t before;char data[4096];uint64_t after; } result{77,{},99};size_t bytes=0;
    for(const auto& item:cases) {
        calls=0;visited.clear();memset(result.data,0xa5,sizeof(result.data));bytes=99;
        const int code=ps4jvm_nio_realpath(item.path,result.data,sizeof(result.data),&bytes);
        check(code==item.error,"prefix semantics result");check(result.before==77 && result.after==99,"output canaries");
        if(code)check(!bytes && !result.data[0],"failed path unpublished");
        else check(bytes==strlen(item.answer) && !strcmp(result.data,item.answer),"exact verified canonical path");
        if(item.error==EINVAL)check(!calls,"invalid input no metadata calls");
    }
    calls=0;check(ps4jvm_nio_realpath(nullptr,result.data,sizeof(result.data),&bytes)==EINVAL && !calls,"null path");
    check(ps4jvm_nio_realpath("/",nullptr,10,&bytes)==EINVAL && !calls,"null output");
    check(ps4jvm_nio_realpath("/",result.data,0,&bytes)==EINVAL && !calls,"zero capacity");
    check(ps4jvm_nio_realpath("/",result.data,sizeof(result.data),nullptr)==EINVAL && !calls,"null length");
    char bad[4096];memset(bad,'x',sizeof(bad));check(ps4jvm_nio_realpath(bad,result.data,sizeof(result.data),&bytes)==ENAMETOOLONG && !calls,"unterminated input bounded");
    check(ps4jvm_nio_realpath("/a/file",result.data,3,&bytes)==ERANGE && !bytes && !result.data[0],"short output refuses truncation");
    std::string longest="/"+std::string(4094,'x');nodes[longest]=0100644;
    check(ps4jvm_nio_realpath(longest.c_str(),result.data,sizeof(result.data),&bytes)==0 && bytes==4095 && !strcmp(result.data,longest.c_str()),"maximum complete path");
    for(int error:{EACCES,EIO,ELOOP,EFAULT}) { forced_error=error;check(ps4jvm_nio_realpath("/a",result.data,sizeof(result.data),&bytes)==error && !bytes && !result.data[0],"metadata error retained"); }forced_error=0;
    nodes["/"]=0100644;check(ps4jvm_nio_realpath("/",result.data,sizeof(result.data),&bytes)==ENOTDIR,"root must be real directory");nodes["/"]=0040755;
    // Different syntactic forms must validate the file prefix before resolving
    // dots. These would be false successes under unchecked normalization.
    for(int count=1;count<=200;++count) {
        const std::string path="/a/"+std::string(count,'/')+"b/./c/../../file";
        check(ps4jvm_nio_realpath(path.c_str(),result.data,sizeof(result.data),&bytes)==0 && !strcmp(result.data,"/a/file"),"repeated separators and parent traversal");
    }
    const int native_checks=checks;
    HMODULE dll=LoadLibraryA(argv[1]);check(dll!=nullptr,"real host JVM library");
    auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(dll,"JNI_CreateJavaVM"));check(create!=nullptr,"real JNI invocation export");
    std::string patch="--patch-module=java.base="+std::string(argv[2]);
    JavaVMOption options[]={{const_cast<char*>(patch.c_str()),nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr}};
    JavaVMInitArgs args{JNI_VERSION_1_8,2,options,JNI_FALSE};JavaVM* vm=nullptr;JNIEnv* env=nullptr;
    check(create(&vm,reinterpret_cast<void**>(&env),&args)==0 && vm && env,"real VM creation");
    for(int repeat=0;repeat<20;++repeat)for(const auto& item:cases) {
        auto value=Java_sun_nio_fs_UnixNativeDispatcher_realpath0(env,nullptr,reinterpret_cast<jlong>(item.path));
        if(item.error) { check(!value,"failed JNI returns null");exception(env,item.error); }
        else {
            check(value && !env->ExceptionCheck(),"actual JNI byte array");const auto length=env->GetArrayLength(value);
            check(length==static_cast<jsize>(strlen(item.answer)),"byte length excludes terminator");
            char actual[4096]={};env->GetByteArrayRegion(value,0,length,reinterpret_cast<jbyte*>(actual));
            check(!env->ExceptionCheck() && !strcmp(actual,item.answer),"exact native UTF8 byte content");env->DeleteLocalRef(value);
        }
    }
    auto pending=env->FindClass("java/lang/IllegalStateException");env->ThrowNew(pending,"retained");const int before=calls;
    check(!Java_sun_nio_fs_UnixNativeDispatcher_realpath0(env,nullptr,reinterpret_cast<jlong>("/a/file")) && calls==before,"pending exception prevents native work");
    auto value=env->ExceptionOccurred();env->ExceptionClear();check(value && env->IsInstanceOf(value,pending),"pending type preserved");env->DeleteLocalRef(value);env->DeleteLocalRef(pending);
    check(vm->DestroyJavaVM()==0,"real VM cleanup");
    printf("NIO_REALPATH_REFERENCE_PASS native=%d total=%d create=0 destroy=0\n",native_checks,checks);
}
