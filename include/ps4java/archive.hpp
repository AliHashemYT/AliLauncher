// AliLauncher — created and maintained by AliHashemYT.
#pragma once
#include "platform.hpp"
namespace ps4java {
std::map<std::string,std::string> read_zip_entries(const fs::path&,size_t max_total=512*1024*1024,size_t max_file=128*1024*1024);
void extract_zip_safely(const fs::path&,const fs::path&,size_t max_total=512*1024*1024,size_t max_file=128*1024*1024);
}
