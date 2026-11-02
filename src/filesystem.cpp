// AliLauncher — created and maintained by AliHashemYT.
#include "ps4java/platform.hpp"
#include <fstream>
#include <algorithm>
#include <cctype>
#include <stdexcept>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif
namespace ps4java {
std::string read_file(const fs::path& path,size_t limit) {
    const auto size=fs::file_size(path);
    if(size>limit) throw std::runtime_error("File exceeds size limit");
    std::ifstream f(path,std::ios::binary);
    if(!f) throw std::runtime_error("Cannot open file");
    std::string bytes(static_cast<size_t>(size),'\0');
    f.read(bytes.data(),static_cast<std::streamsize>(bytes.size()));
    if(!f && !bytes.empty()) throw std::runtime_error("Cannot read complete file");
    return bytes;
}
void atomic_write(const fs::path& path,std::string_view content) {
    fs::create_directories(path.parent_path());
    const auto tmp=fs::path(path.string()+"."+random_hex(8)+".part");
    try {
        { std::ofstream f(tmp,std::ios::binary|std::ios::trunc); if(!f) throw std::runtime_error("Cannot create staging file");
          f.write(content.data(),static_cast<std::streamsize>(content.size())); f.flush(); if(!f) throw std::runtime_error("Staging write failed"); }
        // Windows rename cannot replace an existing file. Preserve the old file until the replacement is ready.
        const auto backup=fs::path(path.string()+"."+random_hex(8)+".backup");
        const bool exists=fs::exists(path);
        if(exists) fs::rename(path,backup);
        try { fs::rename(tmp,path); } catch(...) { if(exists) fs::rename(backup,path); throw; }
        if(exists) fs::remove(backup);
    } catch(...) { std::error_code ec; fs::remove(tmp,ec); throw; }
}
bool safe_relative_path(const std::string& path) {
    if(path.empty() || path.size()>512 || path.front()=='/' || path.front()=='\\') return false;
    if(path.find('\\')!=std::string::npos || path.find(':')!=std::string::npos || path.find('\0')!=std::string::npos) return false;
    size_t begin=0;
    while(begin<path.size()) {
        const auto end=path.find('/',begin); const auto part=path.substr(begin,end==std::string::npos?end:end-begin);
        if(part.empty() || part=="." || part==".." || part.back()=='.' || part.back()==' ') return false;
        std::string stem=part.substr(0,part.find('.')); std::transform(stem.begin(),stem.end(),stem.begin(),[](unsigned char c){return static_cast<char>(std::toupper(c));});
        if(stem=="CON" || stem=="PRN" || stem=="AUX" || stem=="NUL" || (stem.size()==4&&(stem.substr(0,3)=="COM"||stem.substr(0,3)=="LPT")&&stem[3]>='0'&&stem[3]<='9')) return false;
        if(std::any_of(part.begin(),part.end(),[](unsigned char c){return c<32 || c=='<'||c=='>'||c=='"'||c=='|'||c=='?'||c=='*';})) return false;
        if(end==std::string::npos) break; begin=end+1;
    }
    return path.back()!='/';
}
bool path_is_link(const fs::path& path) {
#ifdef _WIN32
    const DWORD attributes=GetFileAttributesW(path.c_str());
    if(attributes!=INVALID_FILE_ATTRIBUTES)return (attributes&FILE_ATTRIBUTE_REPARSE_POINT)!=0;
    const auto error=GetLastError();
    if(error!=ERROR_FILE_NOT_FOUND&&error!=ERROR_PATH_NOT_FOUND&&error!=ERROR_INVALID_NAME)throw std::runtime_error("Cannot inspect path attributes");
#endif
    return fs::is_symlink(fs::symlink_status(path));
}
fs::path confined_path(const fs::path& root,const std::string& relative) {
    if(!safe_relative_path(relative)) throw std::runtime_error("Unsafe relative path");
    fs::path ancestor;
    for(const auto& component:fs::absolute(root).lexically_normal()) {
        ancestor/=component;
        if(path_is_link(ancestor))throw std::runtime_error("Profile root contains a link or reparse point");
    }
    const auto base=fs::weakly_canonical(root);
    auto current=base;
    for(const auto& part:fs::path(relative)) {
        current/=part;
        if(path_is_link(current)) throw std::runtime_error("Links and reparse points are not allowed");
    }
    const auto candidate=fs::weakly_canonical(current);
    auto b=base.begin(),c=candidate.begin();
    for(;b!=base.end();++b,++c) if(c==candidate.end()||*b!=*c) throw std::runtime_error("Path leaves profile root");
    return candidate;
}
bool constant_time_equal(std::string_view a,std::string_view b) {
    size_t diff=a.size()^b.size(); const size_t count=std::max(a.size(),b.size());
    for(size_t i=0;i<count;++i) diff|=(i<a.size()?static_cast<unsigned char>(a[i]):0)^(i<b.size()?static_cast<unsigned char>(b[i]):0);
    return diff==0;
}
}
