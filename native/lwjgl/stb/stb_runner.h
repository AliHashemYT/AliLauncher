#pragma once
#include "../glfw/glfw_runner.h"
extern "C" int ps4jvm_java_stb(JNIEnv*,const char*,uint64_t,const char*,Ps4LwjglJavaReport*,void(*)(const char*));
extern "C" int ps4jvm_java_stb_format(const Ps4LwjglJavaReport*,int,char*,size_t);
extern "C" Ps4LwjglJavaReport ps4jvm_java_stb_report;
