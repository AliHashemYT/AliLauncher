// AliLauncher — created and maintained by AliHashemYT.
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <shellapi.h>
#include "ps4java/server.hpp"
#include "ps4java/services.hpp"
#include "ps4java/runtime.hpp"
#include <thread>
#include <mutex>
#include <atomic>
#include <chrono>
#include <iostream>
#include <sstream>
#include <algorithm>
#include <set>
#include <cctype>
namespace ps4java {
namespace {
using Clock=std::chrono::steady_clock;
struct Request {std::string method,path;std::map<std::string,std::string> headers,query;std::string body;};
std::string lower(std::string s){std::transform(s.begin(),s.end(),s.begin(),[](unsigned char c){return static_cast<char>(std::tolower(c));});return s;}
std::string decode(const std::string& value){std::string out;for(size_t i=0;i<value.size();++i){if(value[i]=='%'){if(i+2>=value.size())throw std::runtime_error("Invalid URL escape");auto hex=[](char c)->int{if(c>='0'&&c<='9')return c-'0';c=static_cast<char>(std::tolower(static_cast<unsigned char>(c)));if(c>='a'&&c<='f')return c-'a'+10;throw std::runtime_error("Invalid URL escape");};out+=static_cast<char>((hex(value[i+1])<<4)|hex(value[i+2]));i+=2;}else out+=value[i]=='+'?' ':value[i];}return out;}
Request receive_request(SOCKET socket){
    std::string data;char buffer[8192];size_t head=std::string::npos;
    while((head=data.find("\r\n\r\n"))==std::string::npos){int got=recv(socket,buffer,sizeof(buffer),0);if(got<=0)throw std::runtime_error("Incomplete request");data.append(buffer,got);if(data.size()>32*1024)throw std::runtime_error("Request headers too large");}
    Request r;std::istringstream in(data.substr(0,head));std::string line;std::getline(in,line);if(!line.empty()&&line.back()=='\r')line.pop_back();std::istringstream first(line);std::string uri,version,extra;first>>r.method>>uri>>version;if((first>>extra)||version!="HTTP/1.1"||uri.empty()||uri.front()!='/')throw std::runtime_error("Invalid request line");
    while(std::getline(in,line)){if(!line.empty()&&line.back()=='\r')line.pop_back();auto split=line.find(':');if(split==std::string::npos)throw std::runtime_error("Invalid header");auto key=lower(line.substr(0,split));auto value=line.substr(split+1);while(!value.empty()&&(value.front()==' '||value.front()=='\t'))value.erase(0,1);if(r.headers.count(key))throw std::runtime_error("Duplicate header");r.headers[key]=value;}
    if(r.headers.count("transfer-encoding"))throw std::runtime_error("Chunked requests are unsupported");
    size_t length=0;if(r.headers.count("content-length")){const auto& n=r.headers.at("content-length");if(n.empty()||n.find_first_not_of("0123456789")!=std::string::npos)throw std::runtime_error("Invalid content length");length=std::stoull(n);}
    if(length>24*1024*1024)throw std::runtime_error("Request exceeds 24 MiB limit");
    r.body=data.substr(head+4);while(r.body.size()<length){int got=recv(socket,buffer,static_cast<int>(std::min(sizeof(buffer),length-r.body.size())),0);if(got<=0)throw std::runtime_error("Incomplete request body");r.body.append(buffer,got);}if(r.body.size()!=length)throw std::runtime_error("Pipelined requests are unsupported");
    auto query=uri.find('?');r.path=decode(uri.substr(0,query));if(query!=std::string::npos){std::istringstream parts(uri.substr(query+1));while(std::getline(parts,line,'&')){auto eq=line.find('=');auto key=decode(line.substr(0,eq));if(r.query.count(key))throw std::runtime_error("Duplicate query key");r.query[key]=eq==std::string::npos?"":decode(line.substr(eq+1));}}
    return r;
}
void respond(SOCKET socket,int status,const std::string& body,const std::string& type="application/json; charset=utf-8"){
    std::string header="HTTP/1.1 "+std::to_string(status)+" "+(status==200?"OK":status==202?"Accepted":status==404?"Not Found":"Error")+"\r\nContent-Type: "+type+"\r\nContent-Length: "+std::to_string(body.size())+"\r\nConnection: close\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nContent-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' https: data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'\r\n\r\n";
    auto send_all=[&](const std::string& data){size_t pos=0;while(pos<data.size()){int n=send(socket,data.data()+pos,static_cast<int>(std::min<size_t>(65536,data.size()-pos)),0);if(n<=0)return;pos+=n;}};send_all(header);send_all(body);
}
SOCKET listener(unsigned short port,bool lan){SOCKET s=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);if(s==INVALID_SOCKET)throw std::runtime_error("Cannot create listener");BOOL exclusive=TRUE;setsockopt(s,SOL_SOCKET,SO_EXCLUSIVEADDRUSE,reinterpret_cast<const char*>(&exclusive),sizeof(exclusive));sockaddr_in addr{};addr.sin_family=AF_INET;addr.sin_port=htons(port);addr.sin_addr.s_addr=htonl(lan?INADDR_ANY:INADDR_LOOPBACK);if(bind(s,reinterpret_cast<sockaddr*>(&addr),sizeof(addr))||listen(s,16)){closesocket(s);throw std::runtime_error("Cannot bind port; another app may already use it");}return s;}
std::string b64_decode(const std::string& text){if(text.size()%4)throw std::runtime_error("Invalid base64");static const std::string chars="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";std::string out;out.reserve(text.size()/4*3);for(size_t i=0;i<text.size();i+=4){unsigned value=0;int padding=0;for(int j=0;j<4;++j){char c=text[i+j];if(c=='='){if(j<2||i+4!=text.size())throw std::runtime_error("Invalid base64 padding");++padding;value<<=6;}else{if(padding)throw std::runtime_error("Invalid base64 padding");auto pos=chars.find(c);if(pos==std::string::npos)throw std::runtime_error("Invalid base64 character");value=(value<<6)|static_cast<unsigned>(pos);}}out+=static_cast<char>(value>>16);if(padding<2)out+=static_cast<char>(value>>8);if(!padding)out+=static_cast<char>(value);}return out;}
struct Pair {std::string id,name,token;bool approved=false;Clock::time_point expires;};
struct App {
    SystemHttpClient http;fs::path root;LauncherServices services;std::mutex state_mutex,service_mutex,files_mutex,lan_mutex;
    Json cached,job=Json::object(),runtime;std::string token=random_hex();unsigned short port;std::atomic<bool> busy{false},lan_active{false};SOCKET lan_socket=INVALID_SOCKET;
    std::string code;Clock::time_point code_expiry;std::map<std::string,Pair> pairs;std::map<std::string,int> attempts;std::set<std::string> running;std::map<std::string,Json> completed_jobs;
    App(fs::path data,unsigned short p,std::string client):root(std::move(data)),services(http,root,std::move(client)),port(p){cached=services.status();runtime=runtime_capabilities();services.set_progress_callback([this](const Json& progress){std::lock_guard<std::mutex> lock(state_mutex);job["progress"]=progress;});}
    Json snapshot(){std::lock_guard<std::mutex> lock(state_mutex);Json state=cached;state["runtime"]=runtime;state["job"]=job;state["busy"]=busy.load();state["lan"]={{"active",lan_active.load()},{"port",port+1},{"code",lan_active?code:""},{"pairing_expired",Clock::now()>code_expiry},{"transport","HTTP on trusted local network"},{"pending",Json::array()}};for(const auto& p:pairs)if(!p.second.approved&&p.second.expires>Clock::now())state["lan"]["pending"].push_back({{"id",p.second.id},{"name",p.second.name}});return state;}
    std::string start_job(const std::string& action,const Json& params){
        std::lock_guard<std::mutex> files_lock(files_mutex);
        bool expected=false;if(!busy.compare_exchange_strong(expected,true))throw std::runtime_error("Wait for the active job to finish");
        const auto job_id=random_hex(8);
        {std::lock_guard<std::mutex> lock(state_mutex);job={{"id",job_id},{"action",action},{"state","running"},{"progress",{{"phase","starting"}}}};}
        std::thread([this,action,params]{
            std::string active_profile;
            try{
                Json result;
                {std::lock_guard<std::mutex> lock(service_mutex);
                    if(action=="launch.desktop"){
                        active_profile=params.at("id").get<std::string>();auto details=services.launch_details(active_profile);
                        services.set_profile_running(active_profile,true);{std::lock_guard<std::mutex> lock2(state_mutex);running.insert(active_profile);}
                        result=launch_desktop(details);
                        services.set_profile_running(active_profile,false);{std::lock_guard<std::mutex> lock2(state_mutex);running.erase(active_profile);}active_profile.clear();
                    }else if(action=="controller.install"){
                        const auto id=params.at("id").get<std::string>();auto profiles=services.dispatch("profile.list");Json profile;
                        for(const auto& item:profiles)if(item.at("id")==id)profile=item;
                        if(profile.is_null()||profile.value("loader","")!="fabric")throw std::runtime_error("Install Fabric in this profile first");
                        const auto artifact_root=fs::path(PS4JAVA_WEB_DIR).parent_path()/"artifacts";
                        const auto jar=artifact_root/"ps4java-controller-0.1.0.jar";
                        if(path_is_link(jar))throw std::runtime_error("Controller artifact cannot be a link");
                        const auto bytes=read_file(jar,8*1024*1024);
                        const auto report=Json::parse(read_file(artifact_root/"controller-build-report.json",1024*1024));
                        if(report.value("status","")!="passed"||sha256(bytes)!=report.at("sha256"))throw std::runtime_error("Controller mod build/hash verification failed");
                        const auto game=services.profile_game_directory(id);
                        atomic_write(safe_profile_path(game,"mods/ps4java-controller-0.1.0.jar"),bytes);
                        auto config_path=safe_profile_path(game,"config/ps4java-controller.json");Json config=fs::exists(config_path)?Json::parse(read_file(config_path,64*1024)):Json::object();
                        config["sensitivity"]=profile.at("controller").value("sensitivity",1.0);config["invert_y"]=profile.at("controller").value("invert_y",false);config["enabled"]=true;
                        atomic_write(config_path,config.dump(2));result={{"installed",true},{"profile_id",id},{"ps4_verified",false}};
                    }else if(action=="runtime.probe")result=runtime_capabilities();
                    else result=services.dispatch(action,params);
                    auto current=services.status();std::lock_guard<std::mutex> lock2(state_mutex);cached=current;job["state"]="complete";job["result"]=result;if(action=="runtime.probe")runtime=result;
                }
            }catch(const std::exception& error){
                std::lock_guard<std::mutex> lock(service_mutex);if(!active_profile.empty())services.set_profile_running(active_profile,false);
                auto current=services.status();std::lock_guard<std::mutex> lock2(state_mutex);if(!active_profile.empty())running.erase(active_profile);cached=current;job["state"]="failed";job["error"]=error.what();
            }
            {std::lock_guard<std::mutex> lock(state_mutex);completed_jobs[job.at("id").get<std::string>()]=job;while(completed_jobs.size()>20)completed_jobs.erase(completed_jobs.begin());}
            busy=false;
        }).detach();
        return job_id;
    }
    void remote_loop(SOCKET server_socket){while(lan_active){sockaddr_in peer{};int size=sizeof(peer);SOCKET client=accept(server_socket,reinterpret_cast<sockaddr*>(&peer),&size);if(client==INVALID_SOCKET)break;char ip[INET_ADDRSTRLEN]{};inet_ntop(AF_INET,&peer.sin_addr,ip,sizeof(ip));std::string source=ip;std::thread([this,client,source]{handle(client,true,source);}).detach();}}
    Json lan_action(const std::string& action,const Json& params){
        std::lock_guard<std::mutex> lan_lock(lan_mutex);
        if(action=="lan.start"){
            if(lan_active)return {{"active",true}};
            lan_socket=listener(static_cast<unsigned short>(port+1),true);
            {std::lock_guard<std::mutex> lock(state_mutex);code=random_hex(4);code_expiry=Clock::now()+std::chrono::minutes(2);pairs.clear();attempts.clear();}
            lan_active=true;const auto server_socket=lan_socket;std::thread([this,server_socket]{remote_loop(server_socket);}).detach();return {{"active",true},{"port",port+1}};
        }
        std::lock_guard<std::mutex> lock(state_mutex);
        if(action=="lan.stop"){lan_active=false;if(lan_socket!=INVALID_SOCKET){closesocket(lan_socket);lan_socket=INVALID_SOCKET;}pairs.clear();code.clear();return {{"active",false}};}
        if(!lan_active)throw std::runtime_error("Remote Files is disabled");
        if(action=="lan.renew"){code=random_hex(4);code_expiry=Clock::now()+std::chrono::minutes(2);attempts.clear();return {{"code",code}};}
        if(action=="lan.approve"){auto id=params.at("id").get<std::string>();auto it=pairs.find(id);if(it==pairs.end()||it->second.expires<Clock::now())throw std::runtime_error("Pairing request expired");it->second.approved=true;it->second.token=random_hex();it->second.expires=Clock::now()+std::chrono::hours(1);return {{"approved",true}};}
        throw std::runtime_error("Unknown LAN operation");
    }
    bool authenticate(const Request& request,bool remote){auto it=request.headers.find("authorization");if(it==request.headers.end()||it->second.rfind("Bearer ",0)!=0)return false;const auto value=it->second.substr(7);if(!remote)return constant_time_equal(value,token);std::lock_guard<std::mutex> lock(state_mutex);if(!lan_active)return false;for(const auto& p:pairs)if(p.second.approved&&p.second.expires>Clock::now()&&constant_time_equal(value,p.second.token))return true;return false;}
    fs::path file_path(const std::string& id,const std::string& relative){
        if(!safe_relative_path(id)||id.find('/')!=std::string::npos)throw std::runtime_error("Invalid profile ID");
        const auto prefix=relative.substr(0,relative.find('/'));static const std::set<std::string> allowed={"mods","saves","resourcepacks","config","logs"};if(!allowed.count(prefix))throw std::runtime_error("Only profile mods, saves, packs, config and logs are accessible");
        bool found=false;{std::lock_guard<std::mutex> lock(state_mutex);for(const auto& profile:cached.value("profiles",Json::array()))if(profile.value("id","")==id)found=true;}if(!found)throw std::runtime_error("Unknown profile");
        return safe_profile_path(root/"instances"/id/"game",relative);
    }
    Json files_action(const Request& request){
        std::lock_guard<std::mutex> files_lock(files_mutex);
        auto id=request.query.count("id")?request.query.at("id"):"";auto relative=request.query.count("path")?request.query.at("path"):"";
        if(request.path=="/api/files/profiles"){std::lock_guard<std::mutex> lock(state_mutex);Json result=Json::array();for(const auto& p:cached.value("profiles",Json::array()))result.push_back({{"id",p.at("id")},{"name",p.value("name","Profile")},{"running",running.count(p.at("id").get<std::string>())!=0}});return {{"profiles",result}};}
        if(request.method!="GET"){std::lock_guard<std::mutex> lock(state_mutex);if(busy||running.count(id))throw std::runtime_error("Profile changes are locked during launcher jobs and gameplay");}
        if(request.path=="/api/files/list"&&relative.empty())return {{"entries",Json::array({{{"name","mods"},{"directory",true}},{{"name","saves"},{"directory",true}},{{"name","resourcepacks"},{"directory",true}},{{"name","config"},{"directory",true}},{{"name","logs"},{"directory",true}}})}};
        auto path=file_path(id,relative);
        if(request.path=="/api/files/list"&&request.method=="GET"){Json list=Json::array();if(fs::exists(path)){if(!fs::is_directory(path))throw std::runtime_error("Path is not a directory");for(const auto& e:fs::directory_iterator(path)){if(path_is_link(e.path()))continue;if(list.size()>=2000)throw std::runtime_error("Directory has too many entries");list.push_back({{"name",e.path().filename().string()},{"directory",e.is_directory()},{"size",e.is_regular_file()?e.file_size():0}});}}return {{"entries",list}};}
        if(request.path=="/api/files/upload"&&request.method=="POST"){const auto params=Json::parse(request.body);auto data=b64_decode(params.at("data").get<std::string>());if(data.size()>16*1024*1024)throw std::runtime_error("Upload limit is 16 MiB");if(fs::exists(path)&&!params.value("overwrite",false))throw std::runtime_error("File exists; explicitly enable overwrite");atomic_write(path,data);return {{"written",data.size()}};}
        if(request.path=="/api/files/mkdir"&&request.method=="POST"){fs::create_directories(path);return {{"created",true}};}
        if(request.path=="/api/files/delete"&&request.method=="POST"){if(relative.find('/')==std::string::npos)throw std::runtime_error("Cannot remove profile content roots");return {{"removed",fs::remove(path)}};}
        throw std::runtime_error("Unsupported file operation");
    }
    void handle(SOCKET socket,bool remote,const std::string& source){
        struct Close{SOCKET s;~Close(){closesocket(s);}} close{socket};DWORD timeout=15000;setsockopt(socket,SOL_SOCKET,SO_RCVTIMEO,reinterpret_cast<const char*>(&timeout),sizeof(timeout));
        try{
            auto request=receive_request(socket);auto host=request.headers.find("host");if(host==request.headers.end())throw std::runtime_error("Missing Host header");
            if(!remote&&host->second!="127.0.0.1:"+std::to_string(port)&&host->second!="localhost:"+std::to_string(port))throw std::runtime_error("Host is not allowed");
            if(remote&&(host->second.find_first_not_of("0123456789.:")!=std::string::npos||host->second.size()>32))throw std::runtime_error("Use the console's local IPv4 address");
            auto origin=request.headers.find("origin");if(origin!=request.headers.end()&&origin->second!="http://"+host->second)throw std::runtime_error("Cross-origin requests are forbidden");
            if(request.path=="/"&&request.method=="GET"){auto html=read_file(fs::path(PS4JAVA_WEB_DIR)/(remote?"files.html":"index.html"),1024*1024);if(!remote){auto marker=html.find("__APP_TOKEN__");if(marker!=std::string::npos)html.replace(marker,13,token);}respond(socket,200,html,"text/html; charset=utf-8");return;}
            if((request.path=="/app.js"||request.path=="/style.css")&&!remote&&request.method=="GET"){respond(socket,200,read_file(fs::path(PS4JAVA_WEB_DIR)/request.path.substr(1),1024*1024),request.path=="/app.js"?"application/javascript; charset=utf-8":"text/css; charset=utf-8");return;}
            if(remote&&request.path=="/api/files/pair"&&request.method=="POST"){
                const auto params=Json::parse(request.body);std::lock_guard<std::mutex> lock(state_mutex);if(!lan_active||Clock::now()>code_expiry||++attempts[source]>10||pairs.size()>=32||!constant_time_equal(params.value("code",""),code))throw std::runtime_error("Pairing code invalid, expired, or rate limited");Pair pair;pair.id=random_hex(16);pair.name=params.value("name","Browser").substr(0,48);pair.expires=Clock::now()+std::chrono::minutes(2);pairs[pair.id]=pair;respond(socket,200,Json({{"request_id",pair.id},{"state","pending"}}).dump());return;
            }
            if(remote&&request.path=="/api/files/pair-status"&&request.method=="GET"){
                const auto id=request.query.at("id");std::lock_guard<std::mutex> lock(state_mutex);auto it=pairs.find(id);if(it==pairs.end()||it->second.expires<Clock::now())throw std::runtime_error("Pairing request expired");Json state={{"state",it->second.approved?"approved":"pending"}};if(it->second.approved)state["token"]=it->second.token;respond(socket,200,state.dump());return;
            }
            if(!authenticate(request,remote)){respond(socket,401,Json({{"error","Authorization required"}}).dump());return;}
            if(request.path.rfind("/api/files/",0)==0){if(request.path=="/api/files/download"&&request.method=="GET"){auto path=file_path(request.query.at("id"),request.query.at("path"));respond(socket,200,read_file(path,64*1024*1024),"application/octet-stream");return;}respond(socket,200,files_action(request).dump());return;}
            if(remote){respond(socket,404,"{\"error\":\"Unknown file endpoint\"}");return;}
            if(request.path=="/api/status"&&request.method=="GET"){respond(socket,200,snapshot().dump());return;}
            if(request.path=="/api/job"&&request.method=="GET"){std::lock_guard<std::mutex> lock(state_mutex);const auto id=request.query.at("id");if(job.value("id","")==id)respond(socket,200,job.dump());else if(completed_jobs.count(id))respond(socket,200,completed_jobs.at(id).dump());else respond(socket,404,"{\"error\":\"Job expired or unknown\"}");return;}
            if(request.path=="/api/action"&&request.method=="POST"){
                const auto params=Json::parse(request.body);const auto action=params.at("action").get<std::string>();const auto payload=params.value("params",Json::object());
                if(action.rfind("lan.",0)==0)respond(socket,200,lan_action(action,payload).dump());else{const auto id=start_job(action,payload);respond(socket,202,Json({{"accepted",true},{"job_id",id}}).dump());}return;
            }
            respond(socket,404,"{\"error\":\"Unknown endpoint\"}");
        }catch(const std::exception& error){respond(socket,400,Json({{"error",error.what()}}).dump());}
    }
};
}
int serve_launcher(const fs::path& data,unsigned short port,const std::string& client_id,bool open_browser){
    WSADATA wsa{};if(WSAStartup(MAKEWORD(2,2),&wsa))throw std::runtime_error("Winsock initialization failed");
    App app(data,port,client_id);SOCKET socket=listener(port,false);std::string url="http://127.0.0.1:"+std::to_string(port)+"/";
    std::cout<<"PS4 Java Launcher desktop harness: "<<url<<"\nNative PS4 gameplay: pending runtime and hardware verification\n"<<std::flush;
    if(open_browser){std::wstring target(url.begin(),url.end());ShellExecuteW(nullptr,L"open",target.c_str(),nullptr,nullptr,SW_SHOWNORMAL);}
    for(;;){SOCKET client=accept(socket,nullptr,nullptr);if(client==INVALID_SOCKET)break;std::thread([&app,client]{app.handle(client,false,"127.0.0.1");}).detach();}
    closesocket(socket);WSACleanup();return 0;
}
}
