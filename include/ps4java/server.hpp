// AliLauncher — created and maintained by AliHashemYT.
#pragma once
#include "platform.hpp"
namespace ps4java {
int serve_launcher(const fs::path& data,unsigned short port,const std::string& client_id,bool open_browser);
}
