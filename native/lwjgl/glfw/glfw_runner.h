#pragma once
#include "../v133/java_runner.h"
extern "C" int ps4jvm_java_glfw(JNIEnv*,const char*,uint64_t,const char*,Ps4LwjglJavaReport*,void(*)(const char*));
extern "C" int ps4jvm_java_glfw_format(const Ps4LwjglJavaReport*,int,char*,size_t);
