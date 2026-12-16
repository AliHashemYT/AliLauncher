#pragma once
#include <stddef.h>
extern "C" size_t ps4j_page_size();
extern "C" void* ps4j_reserve(size_t);
extern "C" int ps4j_protect(void*,size_t,int,int,int);
extern "C" int ps4j_release(void*,size_t);
