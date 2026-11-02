// AliLauncher — created and maintained by AliHashemYT.
#pragma once
#include <nlohmann/json.hpp>
#include <map>
#include <string>
#include <string_view>
#include <filesystem>
namespace ps4java {
using Json = nlohmann::json;
namespace fs = std::filesystem;
struct HttpResponse { int status{}; Json headers=Json::object(); std::string body; };
class HttpClient {
public:
    virtual ~HttpClient()=default;
    virtual HttpResponse request(const std::string& method,const std::string& url,
        const std::map<std::string,std::string>& headers={},const std::string& body="")=0;
};
class SystemHttpClient final : public HttpClient {
public:
    HttpResponse request(const std::string&,const std::string&,
        const std::map<std::string,std::string>& ={},const std::string& ="") override;
};
std::string sha1(std::string_view);
std::string sha256(std::string_view);
std::string sha512(std::string_view);
std::string random_hex(size_t bytes=32);
std::string read_file(const fs::path& path,size_t limit=128*1024*1024);
void atomic_write(const fs::path& path,std::string_view content);
bool safe_relative_path(const std::string& path);
bool path_is_link(const fs::path& path);
fs::path confined_path(const fs::path& root,const std::string& relative);
bool constant_time_equal(std::string_view a,std::string_view b);
}
