#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string>
#include <vector>

// Protocol policy is host-testable; actual kernel calls remain in handoff.cpp.
struct AccountSharedOps {
 int (*open)(const char*,bool);
 int (*resize)(int,size_t);
 int (*validate)(int,size_t);
 int (*map)(int,size_t,void**);
 int (*unmap)(void*,size_t);
 int (*close)(int);
 int (*unlink)(const char*);
 int (*random)(unsigned char*,size_t);
 int64_t (*now)();
};
namespace account_shared {
constexpr size_t pageBytes=16384,maxPayload=4096;
bool validName(const std::string&);
void erase(void*,size_t);
int prepare(const AccountSharedOps&,const std::vector<unsigned char>&,std::string&);
int receive(const AccountSharedOps&,const std::string&,std::vector<unsigned char>&);
int discard(const AccountSharedOps&,const std::string&);
}
