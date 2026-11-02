#pragma once
#include "../glfw_runner.h"
extern "C" int ps4jvm_java_physical_input(JNIEnv*,const char*,uint64_t,const char*,Ps4LwjglJavaReport*,void(*)(const char*));
extern "C" int ps4jvm_java_physical_input_format(const Ps4LwjglJavaReport*,int,char*,size_t);
