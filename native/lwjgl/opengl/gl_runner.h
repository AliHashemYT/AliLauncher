#pragma once
#include "../v133/java_runner.h"
struct Ps4JavaGLReport {
    Ps4LwjglJavaReport invocation;
    int fixtures_verified;
    uint64_t core_bytes, gl_bytes;
    char core_sha[65], gl_sha[65];
};
extern "C" int ps4jvm_java_gl(JNIEnv*,const char*,uint64_t,const char*,const char*,uint64_t,const char*,
    const char*,uint64_t,const char*,Ps4JavaGLReport*,void(*)(const char*));
extern "C" int ps4jvm_java_gl_format(const Ps4JavaGLReport*,int,char*,size_t);
