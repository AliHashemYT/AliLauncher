// Production resolver tests only. Addresses are injected and never executed.
#include "orbis_builtin_java.h"
#include "jni_util.h"
#include <atomic>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <thread>
#include <vector>
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv*,const char*) { return nullptr; }
extern "C" const char *GetStringPlatformChars(JNIEnv*,jstring,jboolean*) { return nullptr; }
static void fixture_function() { }
#define CHECK(x) do {if(!(x)){fprintf(stderr,"OPENAL_REGISTRY_FAIL line=%d\n",__LINE__);return 1;}++checks;}while(0)
int main(int argc,char **argv)
{
    if(argc!=2)return 2;size_t count=strtoul(argv[1],nullptr,10);if(count<3 || count>8192)return 2;
    size_t checks{};std::vector<std::string> names(count);std::vector<Ps4jvmBuiltinSymbol> table(count),replacement;
    names[0]="JNI_OnLoad_java";names[1]="JNI_OnLoad_jimage";names[2]="JNI_OnLoad_lwjgl_openal";
    for(size_t i{3};i<count;++i){char name[80];snprintf(name,sizeof(name),"Java_openal_registry_reference_%05zu",i);names[i]=name;}
    for(size_t i{0};i<count;++i)table[i]={names[i].c_str(),&fixture_function};
    void *address=reinterpret_cast<void*>(1);
    CHECK(!ps4jvm_builtin_java_handle());CHECK(ps4jvm_builtin_java_lookup(nullptr,names[2].c_str(),&address)==EINVAL && !address);
    CHECK(ps4jvm_register_builtin_java(nullptr,count)==EINVAL);CHECK(ps4jvm_register_builtin_java(table.data(),0)==EINVAL);
    Ps4jvmBuiltinSymbol single={"JNI_OnLoad_java",&fixture_function};CHECK(ps4jvm_register_builtin_java(&single,8193)==EINVAL);
    auto saved=table[2];
    for(const char *bad : {"JNI_OnLoad_fake","JNI_OnLoad_lwjgl_openalSuffix","JNI_OnLoad_LWJGL_openal","JNI_OnLoad_openal","JNU_Invalid"}) {
        table[2].name=bad;CHECK(ps4jvm_register_builtin_java(table.data(),count)==EINVAL);table[2]=saved;
    }
    table[2].name=nullptr;CHECK(ps4jvm_register_builtin_java(table.data(),count)==EINVAL);table[2]=saved;
    table[2].function=nullptr;CHECK(ps4jvm_register_builtin_java(table.data(),count)==EINVAL);table[2]=saved;
    table[2].name=table[1].name;CHECK(ps4jvm_register_builtin_java(table.data(),count)==EINVAL);table[2]=saved;
    std::string overlong="Java_"+std::string(507,'a');table[2].name=overlong.c_str();CHECK(ps4jvm_register_builtin_java(table.data(),count)==EINVAL);table[2]=saved;
    auto first=table[0];table[0].name="JNI_OnLoad_jimage";table[1].name="JNI_OnLoad_lwjgl";
    CHECK(ps4jvm_register_builtin_java(table.data(),count)==ENOENT);table[0]=first;table[1].name=names[1].c_str();
    CHECK(!ps4jvm_builtin_java_handle());
    CHECK(ps4jvm_register_builtin_java(table.data(),count)==0);void *handle=ps4jvm_builtin_java_handle();CHECK(handle!=nullptr);
    for(const auto &entry:table)CHECK(ps4jvm_builtin_java_lookup(handle,entry.name,&address)==0 && address==reinterpret_cast<void*>(&fixture_function));
    CHECK(ps4jvm_register_builtin_java(table.data(),count)==0);replacement=table;CHECK(ps4jvm_register_builtin_java(replacement.data(),count)==EBUSY);
    if(count>3)CHECK(ps4jvm_register_builtin_java(table.data(),count-1)==EBUSY);
    CHECK(ps4jvm_builtin_java_lookup(reinterpret_cast<void*>(1),names[2].c_str(),&address)==EINVAL && !address);
    for(const char *bad: {"JNI_OnLoad_fake","JNI_OnLoad_lwjgl_openalSuffix","Java_missing_openal_binding"})CHECK(ps4jvm_builtin_java_lookup(handle,bad,&address)==ENOENT && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle,nullptr,&address)==EINVAL && !address);CHECK(ps4jvm_builtin_java_lookup(handle,"",&address)==EINVAL && !address);
    CHECK(ps4jvm_builtin_java_lookup(handle,overlong.c_str(),&address)==EINVAL && !address);CHECK(ps4jvm_builtin_java_lookup(handle,names[2].c_str(),nullptr)==EINVAL);
    CHECK(ps4jvm_builtin_java_lookup(handle,"JNU_NewStringPlatform",&address)==0 && address==reinterpret_cast<void*>(&JNU_NewStringPlatform));
    CHECK(ps4jvm_builtin_java_lookup(handle,"GetStringPlatformChars",&address)==0 && address==reinterpret_cast<void*>(&GetStringPlatformChars));
    std::atomic<unsigned> failures{},lookups{};std::vector<std::thread> threads;
    for(size_t thread{0};thread<4;++thread)threads.emplace_back([&,thread]{
        for(size_t iteration{0};iteration<64;++iteration){void *p=nullptr;const size_t slot=(iteration*31+thread)%count;
            if(ps4jvm_builtin_java_handle()!=handle || ps4jvm_builtin_java_lookup(handle,names[slot].c_str(),&p)!=0 || p!=reinterpret_cast<void*>(&fixture_function))++failures;
            ++lookups;
        }
    });
    for(auto &thread:threads)thread.join();CHECK(!failures.load() && lookups.load()==256);checks+=lookups.load();
    printf("OPENAL_REGISTRY_REFERENCE_PASS entries=%zu checks=%zu concurrentLookups=%u\n",count,checks,lookups.load());
}
