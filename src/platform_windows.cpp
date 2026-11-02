// AliLauncher — created and maintained by AliHashemYT.
#include "ps4java/platform.hpp"
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winhttp.h>
#include <bcrypt.h>
#include <algorithm>
#include <memory>
#include <limits>
#include <stdexcept>
namespace ps4java {
static std::wstring wide(const std::string& s) {
    int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s.data(),static_cast<int>(s.size()),nullptr,0);
    if(n<=0) throw std::runtime_error("Invalid UTF-8");
    std::wstring out(n,L'\0'); MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s.data(),static_cast<int>(s.size()),out.data(),n); return out;
}
static std::string narrow(const std::wstring& s) {
    int n=WideCharToMultiByte(CP_UTF8,0,s.data(),static_cast<int>(s.size()),nullptr,0,nullptr,nullptr);
    std::string out(n,'\0'); WideCharToMultiByte(CP_UTF8,0,s.data(),static_cast<int>(s.size()),out.data(),n,nullptr,nullptr); return out;
}
struct Handle { HINTERNET value{}; ~Handle(){if(value)WinHttpCloseHandle(value);} };
HttpResponse SystemHttpClient::request(const std::string& method,const std::string& url,const std::map<std::string,std::string>& headers,const std::string& body) {
    if(url.rfind("https://",0)!=0) throw std::runtime_error("HTTPS is required");
    if(body.size()>128*1024*1024) throw std::runtime_error("Request exceeds size limit");
    auto uri=wide(url); URL_COMPONENTS parts{}; parts.dwStructSize=sizeof(parts);
    parts.dwHostNameLength=parts.dwUrlPathLength=parts.dwExtraInfoLength=static_cast<DWORD>(-1);
    if(!WinHttpCrackUrl(uri.c_str(),static_cast<DWORD>(uri.size()),0,&parts)) throw std::runtime_error("Invalid HTTPS URL");
    if(parts.nScheme!=INTERNET_SCHEME_HTTPS || parts.dwUserNameLength || parts.dwPasswordLength) throw std::runtime_error("Unsupported HTTPS URL");
    std::wstring host(parts.lpszHostName,parts.dwHostNameLength),path(parts.lpszUrlPath,parts.dwUrlPathLength);
    if(parts.dwExtraInfoLength)path.append(parts.lpszExtraInfo,parts.dwExtraInfoLength); if(path.empty())path=L"/";
    Handle session{WinHttpOpen(L"PS4JavaLauncher/0.1 (independent experimental homebrew)",WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,WINHTTP_NO_PROXY_NAME,WINHTTP_NO_PROXY_BYPASS,0)};
    if(!session.value) throw std::runtime_error("HTTP initialization failed");
    WinHttpSetTimeouts(session.value,15000,15000,30000,30000);
    Handle connection{WinHttpConnect(session.value,host.c_str(),parts.nPort,0)};
    if(!connection.value) throw std::runtime_error("HTTP connection failed");
    const auto verb=wide(method);
    Handle request{WinHttpOpenRequest(connection.value,verb.c_str(),path.c_str(),nullptr,WINHTTP_NO_REFERER,WINHTTP_DEFAULT_ACCEPT_TYPES,WINHTTP_FLAG_SECURE)};
    if(!request.value) throw std::runtime_error("HTTP request setup failed");
    DWORD disabled=WINHTTP_DISABLE_REDIRECTS; WinHttpSetOption(request.value,WINHTTP_OPTION_DISABLE_FEATURE,&disabled,sizeof(disabled));
    for(const auto& h:headers) {
        if(h.first.find_first_of("\r\n")!=std::string::npos || h.second.find_first_of("\r\n")!=std::string::npos) throw std::runtime_error("Invalid request header");
        const auto line=wide(h.first+": "+h.second);
        if(!WinHttpAddRequestHeaders(request.value,line.c_str(),static_cast<DWORD>(line.size()),WINHTTP_ADDREQ_FLAG_ADD|WINHTTP_ADDREQ_FLAG_REPLACE)) throw std::runtime_error("HTTP header setup failed");
    }
    if(!WinHttpSendRequest(request.value,WINHTTP_NO_ADDITIONAL_HEADERS,0,body.empty()?WINHTTP_NO_REQUEST_DATA:const_cast<char*>(body.data()),static_cast<DWORD>(body.size()),static_cast<DWORD>(body.size()),0) || !WinHttpReceiveResponse(request.value,nullptr)) throw std::runtime_error("HTTPS request failed (network, certificate, or clock)");
    DWORD status=0,size=sizeof(status); WinHttpQueryHeaders(request.value,WINHTTP_QUERY_STATUS_CODE|WINHTTP_QUERY_FLAG_NUMBER,WINHTTP_HEADER_NAME_BY_INDEX,&status,&size,WINHTTP_NO_HEADER_INDEX);
    HttpResponse result; result.status=static_cast<int>(status);
    size=0; WinHttpQueryHeaders(request.value,WINHTTP_QUERY_RAW_HEADERS_CRLF,WINHTTP_HEADER_NAME_BY_INDEX,nullptr,&size,WINHTTP_NO_HEADER_INDEX);
    std::wstring raw(size/sizeof(wchar_t),L'\0');
    if(WinHttpQueryHeaders(request.value,WINHTTP_QUERY_RAW_HEADERS_CRLF,WINHTTP_HEADER_NAME_BY_INDEX,raw.data(),&size,WINHTTP_NO_HEADER_INDEX)) {
        const auto text=narrow(raw); size_t begin=0;
        while(begin<text.size()) { auto end=text.find("\r\n",begin); const auto line=text.substr(begin,end==std::string::npos?end:end-begin); const auto colon=line.find(':');
            if(colon!=std::string::npos) {auto key=line.substr(0,colon);std::transform(key.begin(),key.end(),key.begin(),[](unsigned char c){return static_cast<char>(std::tolower(c));}); auto value=line.substr(colon+1);if(!value.empty()&&value[0]==' ')value.erase(0,1);result.headers[key]=value;} if(end==std::string::npos)break;begin=end+2; }
    }
    for(;;) { DWORD available=0; if(!WinHttpQueryDataAvailable(request.value,&available))throw std::runtime_error("HTTP response read failed");if(!available)break;
        if(available>128*1024*1024-result.body.size())throw std::runtime_error("HTTP response exceeds 128 MiB limit");
        const auto pos=result.body.size();result.body.resize(pos+available);DWORD got=0;
        if(!WinHttpReadData(request.value,result.body.data()+pos,available,&got))throw std::runtime_error("HTTP download interrupted");result.body.resize(pos+got); }
    return result;
}
static std::string digest(std::string_view data,LPCWSTR algorithm) {
    if(data.size()>std::numeric_limits<ULONG>::max())throw std::runtime_error("Hash input too large");
    BCRYPT_ALG_HANDLE alg{};BCRYPT_HASH_HANDLE hash{};
    if(BCryptOpenAlgorithmProvider(&alg,algorithm,nullptr,0)<0)throw std::runtime_error("Hash provider failed");
    struct Cleanup {BCRYPT_ALG_HANDLE& a;BCRYPT_HASH_HANDLE& h;~Cleanup(){if(h)BCryptDestroyHash(h);if(a)BCryptCloseAlgorithmProvider(a,0);}} cleanup{alg,hash};
    DWORD bytes=0,size=0;BCryptGetProperty(alg,BCRYPT_HASH_LENGTH,reinterpret_cast<PUCHAR>(&bytes),sizeof(bytes),&size,0);
    if(BCryptCreateHash(alg,&hash,nullptr,0,nullptr,0,0)<0 || BCryptHashData(hash,reinterpret_cast<PUCHAR>(const_cast<char*>(data.data())),static_cast<ULONG>(data.size()),0)<0)throw std::runtime_error("Hash computation failed");
    std::string raw(bytes,'\0');if(BCryptFinishHash(hash,reinterpret_cast<PUCHAR>(raw.data()),bytes,0)<0)throw std::runtime_error("Hash finish failed");
    static const char* hex="0123456789abcdef";std::string out;out.reserve(bytes*2);for(unsigned char c:raw){out+=hex[c>>4];out+=hex[c&15];}return out;
}
std::string sha1(std::string_view d){return digest(d,BCRYPT_SHA1_ALGORITHM);}
std::string sha256(std::string_view d){return digest(d,BCRYPT_SHA256_ALGORITHM);}
std::string sha512(std::string_view d){return digest(d,BCRYPT_SHA512_ALGORITHM);}
std::string random_hex(size_t count) {
    if(count>4096)throw std::runtime_error("Random request too large");std::string raw(count,'\0');
    if(BCryptGenRandom(nullptr,reinterpret_cast<PUCHAR>(raw.data()),static_cast<ULONG>(count),BCRYPT_USE_SYSTEM_PREFERRED_RNG)<0)throw std::runtime_error("Secure random generator failed");
    static const char* hex="0123456789abcdef";std::string out;out.reserve(count*2);for(unsigned char c:raw){out+=hex[c>>4];out+=hex[c&15];}return out;
}
}
