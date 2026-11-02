// AliLauncher — created and maintained by AliHashemYT.
#include "ps4java/services.hpp"
#include "ps4java/archive.hpp"

#include <algorithm>
#include <cctype>
#include <fstream>
#include <iomanip>
#include <regex>
#include <sstream>
#include <stdexcept>
#include <unordered_set>

namespace ps4java {
namespace fs = std::filesystem;
namespace {
constexpr const char* game_version = "1.20.1";
constexpr const char* user_agent = "OrbisJavaLauncher/0.1 (independent homebrew research)";
constexpr const char* manifest_url = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json";
constexpr const char* fabric_url = "https://meta.fabricmc.net/v2/versions/loader/1.20.1";
constexpr const char* modrinth_url = "https://api.modrinth.com/v2";
const std::map<std::string,std::string> json_headers = {
    {"Content-Type", "application/json"}, {"Accept", "application/json"}, {"User-Agent", user_agent}};

[[noreturn]] void fail(const std::string& message) { throw std::runtime_error(message); }

std::string lower(std::string s) {
    std::transform(s.begin(),s.end(),s.begin(),[](unsigned char c){return char(std::tolower(c));});
    return s;
}
std::string encode(const std::string& s) {
    std::ostringstream out;
    for (unsigned char c : s) {
        if (std::isalnum(c) || c=='-' || c=='_' || c=='.' || c=='~') out << c;
        else out << '%' << std::uppercase << std::hex << std::setw(2) << std::setfill('0') << int(c);
    }
    return out.str();
}
bool identifier(const std::string& id) {
    return !id.empty() && id.size()<=64 && std::all_of(id.begin(),id.end(),[](unsigned char c){
        return std::isalnum(c) || c=='-' || c=='_';
    });
}
bool hash_valid(const std::string& hash, const std::string& algorithm) {
    auto size = algorithm=="sha1" ? 40u : algorithm=="sha256" ? 64u : algorithm=="sha512" ? 128u : 0u;
    return hash.size()==size && size && std::all_of(hash.begin(),hash.end(),[](unsigned char c){
        return std::isxdigit(c);
    });
}
std::string digest(const std::string& bytes,const std::string& algorithm) {
    if (algorithm=="sha1") return sha1(bytes);
    if (algorithm=="sha256") return sha256(bytes);
    if (algorithm=="sha512") return sha512(bytes);
    fail("Unsupported digest algorithm");
}
std::string bytes(const fs::path& path, std::uintmax_t maximum=128u*1024u*1024u) {
    if (!fs::is_regular_file(path) || path_is_link(path)) fail("Expected a regular file");
    if (fs::file_size(path)>maximum) fail("File exceeds the size limit");
    std::ifstream in(path,std::ios::binary);
    if (!in) fail("Cannot read file");
    return std::string(std::istreambuf_iterator<char>(in),std::istreambuf_iterator<char>());
}
void write(const fs::path& path,const std::string& value) {
    safe_profile_path(path.parent_path(),path.filename().generic_string());
    fs::create_directories(path.parent_path());
    std::ofstream out(path,std::ios::binary|std::ios::trunc);
    if (!out || !out.write(value.data(),static_cast<std::streamsize>(value.size()))) fail("Cannot write file");
    out.close();
    if (!out) fail("Cannot finish writing file");
}
Json read_json(const fs::path& path) { return Json::parse(bytes(path,16u*1024u*1024u)); }
void atomic_write(const fs::path& path,const std::string& value) {
    // The calling server serializes jobs, so only one .pending writer exists.
    auto temporary=path; temporary += ".pending";
    auto backup=path; backup += ".previous";
    safe_profile_path(temporary.parent_path(),temporary.filename().generic_string());
    safe_profile_path(backup.parent_path(),backup.filename().generic_string());
    write(temporary,value);
    if (fs::exists(backup)) fs::remove(backup);
    bool old=fs::exists(path);
    if (old) fs::rename(path,backup);
    try { fs::rename(temporary,path); }
    catch (...) { if (old && !fs::exists(path)) fs::rename(backup,path); throw; }
    if (old) fs::remove(backup);
}
Json parse_response(const HttpResponse& response,const std::string& service) {
    // Never surface response bodies from providers: they can contain credentials.
    if (response.status<200 || response.status>=300)
        fail(service+" request failed (HTTP "+std::to_string(response.status)+")");
    try { return Json::parse(response.body); }
    catch (...) { fail(service+" returned invalid JSON"); }
}
void require_https(const std::string& url) {
    if (url.rfind("https://",0)!=0 || url.find_first_of("\r\n")!=std::string::npos)
        fail("Downloads require HTTPS");
    auto hostEnd=url.find('/',8);
    auto host=url.substr(8,hostEnd==std::string::npos?std::string::npos:hostEnd-8);
    if (host.empty() || host.find('@')!=std::string::npos || host.find('#')!=std::string::npos)
        fail("Invalid HTTPS URL");
}
std::string maven_path(const std::string& name) {
    std::vector<std::string> fields;
    std::istringstream stream(name); std::string field;
    while (std::getline(stream,field,':')) fields.push_back(field);
    if (fields.size()<3 || fields.size()>4) fail("Invalid library coordinates");
    auto group=fields[0]; std::replace(group.begin(),group.end(),'.','/');
    auto result=group+"/"+fields[1]+"/"+fields[2]+"/"+fields[1]+"-"+fields[2];
    if (fields.size()==4) result+="-"+fields[3];
    result+=".jar";
    safe_profile_path(fs::temp_directory_path(),result);
    return result;
}
bool allows_windows(const Json& item) {
    if (!item.contains("rules")) return true;
    bool allowed=false;
    for (const auto& rule:item.at("rules")) {
        bool applies=true;
        if (rule.contains("os")) {
            const auto& os=rule.at("os");
            applies=os.value("name",std::string("windows"))=="windows";
            if (os.contains("arch")) {
                auto arch=os.at("arch").get<std::string>();
                applies=applies && (arch=="x86_64" || arch=="amd64");
            }
            if (os.contains("version")) applies=false;
        }
        if (rule.contains("features")) {
            for (auto it=rule.at("features").begin();it!=rule.at("features").end();++it)
                if (it.value()==true) applies=false;
        }
        if (applies) allowed=rule.value("action",std::string())=="allow";
    }
    return allowed;
}
bool contains_string(const Json& array,const std::string& text) {
    if (!array.is_array()) return false;
    return std::find(array.begin(),array.end(),Json(text))!=array.end();
}
bool mod_compatible(const Json& version) {
    return contains_string(version.value("game_versions",Json::array()),game_version)
        && contains_string(version.value("loaders",Json::array()),"fabric");
}
void require_tree_no_links(const fs::path& root) {
    safe_profile_path(root.parent_path(),root.filename().generic_string());
    for (const auto& entry:fs::recursive_directory_iterator(root))
        if (path_is_link(entry.path())) fail("Profile trees cannot contain links or junctions");
}
void clone_tree(const fs::path& source,const fs::path& destination) {
    safe_profile_path(source.parent_path(),source.filename().generic_string());
    safe_profile_path(destination.parent_path(),destination.filename().generic_string());
    fs::create_directories(destination);
    for (const auto& entry:fs::recursive_directory_iterator(source)) {
        if (path_is_link(entry.path())) fail("Profiles containing links cannot be modified");
        auto target=safe_profile_path(destination,fs::relative(entry.path(),source).generic_string());
        if (entry.is_directory()) fs::create_directories(target);
        else if (entry.is_regular_file()) {
            fs::create_directories(target.parent_path());
            fs::copy_file(entry.path(),target,fs::copy_options::overwrite_existing);
        } else fail("Unsupported profile file type");
    }
}
class ProfileTransaction {
public:
    fs::path stage;
    explicit ProfileTransaction(const fs::path& live):live_(live),backup_(live.string()+".previous") {
        stage=live.string()+".stage";
        safe_profile_path(live.parent_path(),live.filename().generic_string());
        safe_profile_path(stage.parent_path(),stage.filename().generic_string());
        safe_profile_path(backup_.parent_path(),backup_.filename().generic_string());
        if (fs::exists(stage)) {require_tree_no_links(stage);fs::remove_all(stage);}
        if (fs::exists(backup_)) fail("Previous profile transaction needs recovery");
        clone_tree(live_,stage);
    }
    ~ProfileTransaction() {
        std::error_code error;
        if (path_is_link(stage)) {fs::remove(stage,error);return;}
        try {if (fs::exists(stage)) require_tree_no_links(stage);else return;}catch (...) {return;}
        fs::remove_all(stage,error);
    }
    void commit() {
        fs::rename(live_,backup_);
        try { fs::rename(stage,live_); }
        catch (...) { fs::rename(backup_,live_); throw; }
        require_tree_no_links(backup_);std::error_code error; fs::remove_all(backup_,error);
    }
private:
    fs::path live_,backup_;
};
std::string replace_all(std::string value,const std::string& key,const std::string& replacement) {
    std::size_t pos=0;
    while ((pos=value.find(key,pos))!=std::string::npos) { value.replace(pos,key.size(),replacement);pos+=replacement.size(); }
    return value;
}
Json arguments_from(const Json& items,const std::map<std::string,std::string>& replacements) {
    Json result=Json::array();
    for (const auto& item:items) {
        Json values;
        if (item.is_string()) values=Json::array({item});
        else if (item.is_object() && allows_windows(item)) {
            values=item.at("value"); if (values.is_string()) values=Json::array({values});
        } else continue;
        for (const auto& val:values) {
            auto arg=val.get<std::string>();
            for (const auto& [key,value]:replacements) arg=replace_all(arg,"${"+key+"}",value);
            if (arg.find("${")!=std::string::npos) fail("Unresolved Minecraft launch argument");
            result.push_back(arg);
        }
    }
    return result;
}
}

fs::path safe_profile_path(const fs::path& base,const std::string& relative) {
    if (!safe_relative_path(relative)) fail("Invalid relative profile path");
    if (relative.empty() || relative.size()>1024 || relative.front()=='/' || relative.front()=='\\'
        || relative.find('\\')!=std::string::npos || relative.find(':')!=std::string::npos
        || relative.find('\0')!=std::string::npos) fail("Invalid relative profile path");
    fs::path rel=fs::u8path(relative);
    if (rel.is_absolute() || rel.has_root_name() || rel.has_root_directory()) fail("Absolute paths are not allowed");
    fs::path current=fs::absolute(base).lexically_normal();
    fs::path ancestor;
    for (const auto& component:current) {
        ancestor/=component;
        if (path_is_link(ancestor)) fail("Profile root cannot contain links");
    }
    for (const auto& component:rel) {
        auto part=component.u8string();
        if (part.empty() || part=="." || part==".." || part.back()=='.' || part.back()==' '
            || std::any_of(part.begin(),part.end(),[](unsigned char c){return c<32 || c=='<' || c=='>' || c=='"' || c=='|' || c=='?' || c=='*';}))
            fail("Unsafe profile path component");
        auto stem=lower(part.substr(0,part.find('.')));
        if (stem=="con" || stem=="prn" || stem=="aux" || stem=="nul"
            || (stem.size()==4 && (stem.rfind("com",0)==0 || stem.rfind("lpt",0)==0) && stem[3]>='1' && stem[3]<='9'))
            fail("Reserved device paths are not allowed");
        current/=component;
        if (path_is_link(current)) fail("Profile paths cannot contain links");
    }
    return confined_path(base,relative);
}

LauncherServices::LauncherServices(HttpClient& http,fs::path root,std::string clientId)
    :http_(http),root_(fs::absolute(root).lexically_normal()),client_id_(std::move(clientId)) {
    safe_profile_path(root_,"instances");safe_profile_path(root_,"shared/objects");
    fs::create_directories(root_/"instances"); fs::create_directories(root_/"shared"/"objects");
    // Restore only abandoned transactions, never credentials. A committed tree
    // takes precedence; an interrupted swap restores its previous tree.
    for (const auto& entry:fs::directory_iterator(root_/"instances")) {
        const auto name=entry.path().filename().string();
        if (name.size()>9 && name.substr(name.size()-9)==".previous") {
            auto id=name.substr(0,name.size()-9);
            if (!identifier(id) || path_is_link(entry.path())) continue;
            auto live=root_/"instances"/id;
            safe_profile_path(root_/"instances",id);
            if (!fs::exists(live)) fs::rename(entry.path(),live);
            else {require_tree_no_links(entry.path());fs::remove_all(entry.path());}
        }
    }
    for (const auto& entry:fs::directory_iterator(root_/"instances")) {
        if (!entry.is_directory() || path_is_link(entry.path()) || !identifier(entry.path().filename().string())) continue;
        const auto live=entry.path()/"profile.json",previous=entry.path()/"profile.json.previous";
        if (!fs::exists(live) && fs::is_regular_file(previous) && !path_is_link(previous)) fs::rename(previous,live);
    }
}
void LauncherServices::set_progress_callback(std::function<void(const Json&)> callback) {progress_callback_=std::move(callback);}
void LauncherServices::progress(const std::string& phase,std::size_t current,std::size_t total,const std::string& message) {
    progress_={{"phase",phase},{"current",current},{"total",total},{"message",message}};
    if (progress_callback_) progress_callback_(progress_);
}
void LauncherServices::set_profile_running(const std::string& id,bool running) {
    read_profile(id); if (running) running_.insert(id);else running_.erase(id);
}
fs::path LauncherServices::profile_directory(const std::string& id) const {
    if (!identifier(id)) fail("Profile ID must use 1-64 letters, digits, underscores or dashes");
    return safe_profile_path(root_/"instances",id);
}
fs::path LauncherServices::profile_game_directory(const std::string& id) const {
    read_profile(id);
    return safe_profile_path(profile_directory(id),"game");
}
Json LauncherServices::read_profile(const std::string& id) const {
    auto result=read_json(profile_directory(id)/"profile.json");
    if (result.value("id",std::string())!=id || result.value("minecraft",std::string())!=game_version
        || result.value("target",std::string())!="ps4") fail("Invalid profile configuration");
    return result;
}
void LauncherServices::save_profile(const Json& profile) {
    atomic_write(profile_directory(profile.at("id").get<std::string>())/"profile.json",profile.dump(2));
}
void LauncherServices::require_unlocked(const std::string& id) const {
    read_profile(id); if (running_.count(id)) fail("The running profile cannot be modified");
}
Json LauncherServices::get_json(const std::string& url) {
    require_https(url); return parse_response(http_.request("GET",url,{{"User-Agent",user_agent},{"Accept","application/json"}}),"Metadata");
}
Json LauncherServices::post_json(const std::string& url,const Json& body,const std::map<std::string,std::string>& headers) {
    auto merged=json_headers;for (const auto& h:headers) merged[h.first]=h.second;
    return parse_response(http_.request("POST",url,merged,body.dump()),"Authentication");
}
Json LauncherServices::authenticated_get(const std::string& url) {
    return parse_response(http_.request("GET",url,{{"Authorization","Bearer "+minecraft_token_},{"User-Agent",user_agent}}),"Minecraft account");
}
fs::path LauncherServices::download(const std::string& url,const std::string& hash,const std::string& algorithm,std::int64_t size) {
    require_https(url);
    if (!hash_valid(hash,algorithm)) fail("Missing or invalid download digest");
    const auto canonical=lower(hash);
    auto path=safe_profile_path(root_/"shared"/"objects",algorithm+"/"+canonical.substr(0,2)+"/"+canonical);
    auto valid=[&]() {
        if (!fs::exists(path) || !fs::is_regular_file(path) || path_is_link(path)) return false;
        if (size>=0 && fs::file_size(path)!=static_cast<std::uintmax_t>(size)) return false;
        return digest(bytes(path),algorithm)==canonical;
    };
    if (valid()) return path;
    auto response=http_.request("GET",url,{{"User-Agent",user_agent}});
    if (response.status<200 || response.status>=300) fail("Download failed (HTTP "+std::to_string(response.status)+")");
    if (size>=0 && response.body.size()!=static_cast<std::size_t>(size)) fail("Download size verification failed");
    if (digest(response.body,algorithm)!=canonical) fail("Download hash verification failed");
    atomic_write(path,response.body);
    return path;
}

Json LauncherServices::status() const {
    Json profiles=Json::array();
    for (const auto& entry:fs::directory_iterator(root_/"instances")) {
        if (!entry.is_directory() || path_is_link(entry.path())) continue;
        auto id=entry.path().filename().string();if (!identifier(id)) continue;
        try {auto p=read_profile(id);p["running"]=bool(running_.count(id));profiles.push_back(p);} catch (...) { }
    }
    return {{"profiles",profiles},{"account",account_},{"authenticated",!minecraft_token_.empty() && std::chrono::steady_clock::now()<token_expiry_},
        {"client_configured",!client_id_.empty()},{"progress",progress_},{"target",{{"platform","ps4"},{"firmware","11.00"},{"java",17},{"minecraft",game_version}}}};
}

Json LauncherServices::install_minecraft(const std::string& id,bool desktopNatives,bool assets) {
    require_unlocked(id);auto profile=read_profile(id);
    progress("metadata",0,1,"Reading official Minecraft metadata");
    auto manifest=get_json(manifest_url);Json descriptor;
    for (const auto& v:manifest.at("versions")) if (v.at("id")==game_version) {descriptor=v;break;}
    if (descriptor.is_null()) fail("Minecraft 1.20.1 is absent from the official manifest");
    auto metadataPath=download(descriptor.at("url"),descriptor.at("sha1"),"sha1");
    auto metadata=read_json(metadataPath);
    if (metadata.at("id")!=game_version || metadata.at("javaVersion").at("majorVersion")!=17) fail("Unexpected Minecraft runtime metadata");
    Json records=Json::array(),classPath=Json::array(),nativeJars=Json::array();
    struct Item {Json descriptor;bool native=false;bool client=false;};
    std::vector<Item> items; items.push_back({metadata.at("downloads").at("client"),false,true});
    for (const auto& library:metadata.at("libraries")) {
        if (!allows_windows(library)) continue;
        auto name=library.value("name",std::string());
        bool native=name.find(":natives-")!=std::string::npos;
        if (native && !desktopNatives) continue;
        // 1.20.1 metadata permits all three Windows architectures with identical
        // OS rules. Select x86_64 explicitly to avoid overwriting its DLLs with
        // ARM64 or x86 files during extraction.
        const std::string windowsClassifier=":natives-windows";
        if (native && (name.size()<windowsClassifier.size() || name.substr(name.size()-windowsClassifier.size())!=windowsClassifier)) continue;
        if (library.contains("downloads") && library.at("downloads").contains("artifact"))
            items.push_back({library.at("downloads").at("artifact"),native,false});
        if (desktopNatives && library.contains("natives") && library.at("natives").contains("windows")) {
            auto classifier=replace_all(library.at("natives").at("windows"),"${arch}","64");
            if (library.at("downloads").contains("classifiers") && library.at("downloads").at("classifiers").contains(classifier))
                items.push_back({library.at("downloads").at("classifiers").at(classifier),true,false});
        }
    }
    std::size_t done=0;
    for (const auto& item:items) {
        auto d=item.descriptor;
        progress("libraries",done,items.size(),item.client?"Minecraft client":"Java libraries");
        auto object=download(d.at("url"),d.at("sha1"),"sha1",d.value("size",std::int64_t(-1)));
        records.push_back({{"url",d.at("url")},{"sha1",d.at("sha1")},{"size",d.value("size",std::int64_t(-1))},{"object",object.string()},{"kind",item.native?"desktop_native":"classpath"}});
        if (item.native) nativeJars.push_back(object.string());else classPath.push_back(object.string());
        ++done;
    }
    auto assetIndex=metadata.at("assetIndex");
    auto indexPath=download(assetIndex.at("url"),assetIndex.at("sha1"),"sha1",assetIndex.value("size",std::int64_t(-1)));
    auto index=read_json(indexPath);std::size_t assetDone=0;
    auto assetsRoot=root_/"shared"/"assets";
    fs::create_directories(assetsRoot/"indexes");
    atomic_write(assetsRoot/"indexes"/(assetIndex.at("id").get<std::string>()+".json"),index.dump());
    if (assets) for (auto it=index.at("objects").begin();it!=index.at("objects").end();++it) {
        auto hash=it.value().at("hash").get<std::string>();
        progress("assets",assetDone,index.at("objects").size(),it.key());
        auto url="https://resources.download.minecraft.net/"+hash.substr(0,2)+"/"+hash;
        auto object=download(url,hash,"sha1",it.value().value("size",std::int64_t(-1)));
        auto destination=safe_profile_path(assetsRoot/"objects",hash.substr(0,2)+"/"+hash);
        fs::create_directories(destination.parent_path());
        if (!fs::exists(destination) || sha1(bytes(destination))!=hash)
            fs::copy_file(object,destination,fs::copy_options::overwrite_existing);
        ++assetDone;
    }
    ProfileTransaction transaction(profile_directory(id));
    if (desktopNatives) {
        auto natives=transaction.stage/"desktop-natives";
        if (fs::exists(natives)) fs::remove_all(natives);
        fs::create_directories(natives);
        for (const auto& jar:nativeJars) {
            auto entries=read_zip_entries(fs::path(jar.get<std::string>()));
            for (const auto& [name,value]:entries) {
                auto filename=fs::u8path(name).filename().string();
                if (lower(fs::u8path(filename).extension().string())!=".dll") continue;
                write(safe_profile_path(natives,filename),value);
            }
        }
    }
    Json installation={{"minecraft",game_version},{"java",17},{"metadata",metadata},{"classpath",classPath},
        {"records",records},{"assets_installed",assets},{"assets_root",assetsRoot.string()},
        {"desktop_natives_installed",desktopNatives},{"ps4_natives_installed",false}};
    write(transaction.stage/"installation.json",installation.dump(2));
    profile["installed"]=true; profile["assets_installed"]=assets;profile["desktop_natives_installed"]=desktopNatives;
    // Existing Fabric loader remains pinned and classpath is composed at launch.
    write(transaction.stage/"profile.json",profile.dump(2));
    transaction.commit();progress("complete",items.size()+assetDone,items.size()+assetDone,"Minecraft installation verified");
    return {{"profile",profile},{"libraries",items.size()},{"assets",assetDone},{"native_play_ready",false}};
}

Json LauncherServices::install_fabric(const std::string& id,const std::string& version) {
    require_unlocked(id);auto profile=read_profile(id);
    if (!profile.value("installed",false)) fail("Install vanilla Minecraft before Fabric");
    if (!std::regex_match(version,std::regex("[0-9]+\\.[0-9]+\\.[0-9]+([.-][A-Za-z0-9.-]+)?"))) fail("Invalid Fabric Loader version");
    auto options=get_json(fabric_url);bool present=false;
    for (const auto& option:options) if (option.at("loader").at("version")==version) present=true;
    if (!present) fail("Fabric Loader is unavailable for Minecraft 1.20.1");
    auto metadata=get_json(std::string(fabric_url)+"/"+encode(version)+"/profile/json");
    if (metadata.value("inheritsFrom",std::string())!=game_version) fail("Fabric profile targets the wrong Minecraft version");
    Json records=Json::array(),classpath=Json::array();std::size_t done=0;
    for (const auto& library:metadata.at("libraries")) {
        progress("fabric",done,metadata.at("libraries").size(),library.at("name"));
        auto path=maven_path(library.at("name"));
        auto base=library.value("url",std::string("https://libraries.minecraft.net/"));
        if (base.back()!='/') base+='/'; auto url=base+path;
        std::string hash;
        if (library.contains("sha1")) hash=library.at("sha1");
        else {
            require_https(url);
            auto response=http_.request("GET",url+".sha1",{{"User-Agent",user_agent}});
            if (response.status!=200) fail("Fabric library digest unavailable");
            std::istringstream hashStream(response.body); hashStream>>hash;
        }
        auto object=download(url,hash,"sha1",library.value("size",std::int64_t(-1)));
        classpath.push_back(object.string());records.push_back({{"url",url},{"sha1",hash},{"object",object.string()},{"size",library.value("size",std::int64_t(-1))}});++done;
    }
    ProfileTransaction transaction(profile_directory(id));
    write(transaction.stage/"fabric.json",Json{{"loader",version},{"metadata",metadata},{"classpath",classpath},{"records",records}}.dump(2));
    profile["loader"]="fabric";profile["fabric_loader"]=version;
    write(transaction.stage/"profile.json",profile.dump(2));transaction.commit();
    progress("complete",done,done,"Fabric Loader pinned");return {{"profile",profile}};
}

Json LauncherServices::finish_auth(const std::string& access) {
    progress("authentication",1,5,"Xbox Live authentication");
    auto xbox=post_json("https://user.auth.xboxlive.com/user/authenticate",{
        {"Properties",{{"AuthMethod","RPS"},{"SiteName","user.auth.xboxlive.com"},{"RpsTicket","d="+access}}},
        {"RelyingParty","http://auth.xboxlive.com"},{"TokenType","JWT"}},{{"x-xbl-contract-version","1"}});
    progress("authentication",2,5,"Minecraft Xbox authorization");
    auto xsts=post_json("https://xsts.auth.xboxlive.com/xsts/authorize",{
        {"Properties",{{"SandboxId","RETAIL"},{"UserTokens",Json::array({xbox.at("Token")})}}},
        {"RelyingParty","rp://api.minecraftservices.com/"},{"TokenType","JWT"}},{{"x-xbl-contract-version","1"}});
    auto uhs=xsts.at("DisplayClaims").at("xui").at(0).at("uhs").get<std::string>();
    progress("authentication",3,5,"Minecraft Services authentication");
    auto minecraft=post_json("https://api.minecraftservices.com/authentication/login_with_xbox",
        {{"identityToken","XBL3.0 x="+uhs+";"+xsts.at("Token").get<std::string>()}});
    auto pendingToken=minecraft.at("access_token").get<std::string>();
    auto pendingGet=[&](const std::string& endpoint) {
        return parse_response(http_.request("GET","https://api.minecraftservices.com/"+endpoint,
            {{"Authorization","Bearer "+pendingToken},{"User-Agent",user_agent}}),"Minecraft account");
    };
    progress("authentication",4,5,"Verifying Minecraft ownership");
    auto entitlements=pendingGet("entitlements/mcstore");
    bool owns=false;
    for (const auto& item:entitlements.at("items")) {
        auto name=item.value("name",std::string()); if (name=="game_minecraft" || name=="product_minecraft") owns=true;
    }
    if (!owns) fail("The signed-in account does not have a Minecraft Java entitlement");
    auto account=pendingGet("minecraft/profile");
    if (account.value("id",std::string()).size()!=32 || account.value("name",std::string()).empty()) fail("Minecraft account has no Java profile");
    minecraft_token_=std::move(pendingToken);
    token_expiry_=std::chrono::steady_clock::now()+std::chrono::seconds(minecraft.value("expires_in",3600));
    account_={{"uuid",account.at("id")},{"name",account.at("name")},{"owns_minecraft",true}};
    device_code_.clear();progress("complete",5,5,"Minecraft account verified");
    return {{"authenticated",true},{"account",account_}};
}
Json LauncherServices::begin_auth(const Json& params) {
    if (params.contains("client_id")) client_id_=params.at("client_id");
    if (client_id_.empty()) fail("Configure your own Microsoft public-client application ID before signing in");
    if (!std::regex_match(client_id_,std::regex("[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")))
        fail("Microsoft client ID must be an application GUID");
    auto result=parse_response(http_.request("POST","https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode",
        {{"Content-Type","application/x-www-form-urlencoded"},{"User-Agent",user_agent}},
        "client_id="+encode(client_id_)+"&scope="+encode("XboxLive.signin offline_access")),"Microsoft device authorization");
    device_code_=result.at("device_code");poll_interval_=std::max(1,result.value("interval",5));
    auto now=std::chrono::steady_clock::now();device_expiry_=now+std::chrono::seconds(result.value("expires_in",900));
    next_poll_=now+std::chrono::seconds(poll_interval_);
    return {{"user_code",result.at("user_code")},{"verification_uri",result.at("verification_uri")},
        {"expires_in",result.value("expires_in",900)},{"interval",poll_interval_},{"message",result.value("message",std::string())}};
}
Json LauncherServices::poll_auth() {
    if (device_code_.empty()) fail("Start device authorization first");
    auto now=std::chrono::steady_clock::now();
    if (now>=device_expiry_) {device_code_.clear();fail("Device authorization expired");}
    if (now<next_poll_) return {{"state","authorization_pending"},{"retry_after",std::max(1,static_cast<int>(std::chrono::duration_cast<std::chrono::seconds>(next_poll_-now).count()))}};
    next_poll_=now+std::chrono::seconds(poll_interval_);
    auto response=http_.request("POST","https://login.microsoftonline.com/consumers/oauth2/v2.0/token",
        {{"Content-Type","application/x-www-form-urlencoded"},{"User-Agent",user_agent}},
        "grant_type="+encode("urn:ietf:params:oauth:grant-type:device_code")+"&client_id="+encode(client_id_)+"&device_code="+encode(device_code_));
    Json result;
    try {result=Json::parse(response.body);} catch (...) {fail("Microsoft authentication returned invalid JSON");}
    if (response.status>=200 && response.status<300) {
        auto authenticated=finish_auth(result.at("access_token"));
        refresh_token_=result.value("refresh_token",std::string());return authenticated;
    }
    auto error=result.value("error",std::string());
    if (error=="authorization_pending") return {{"state",error},{"retry_after",poll_interval_}};
    if (error=="slow_down") {poll_interval_+=5;next_poll_=now+std::chrono::seconds(poll_interval_);return {{"state",error},{"retry_after",poll_interval_}};}
    device_code_.clear();
    if (error=="authorization_declined" || error=="access_denied") fail("Microsoft sign-in was declined");
    if (error=="expired_token") fail("Device authorization expired");
    fail("Microsoft authentication failed; check the public-client application registration");
}
Json LauncherServices::refresh_auth() {
    if (refresh_token_.empty()) fail("Sign in again to renew the Minecraft session");
    auto result=parse_response(http_.request("POST","https://login.microsoftonline.com/consumers/oauth2/v2.0/token",
        {{"Content-Type","application/x-www-form-urlencoded"},{"User-Agent",user_agent}},
        "grant_type=refresh_token&client_id="+encode(client_id_)+"&refresh_token="+encode(refresh_token_)+"&scope="+encode("XboxLive.signin offline_access")),"Microsoft session renewal");
    auto authenticated=finish_auth(result.at("access_token"));
    refresh_token_=result.value("refresh_token",refresh_token_);return authenticated;
}

Json LauncherServices::install_modrinth(const std::string& id,const std::string& versionId) {
    require_unlocked(id);auto profile=read_profile(id);
    if (profile.value("loader",std::string())!="fabric") fail("Install Fabric Loader before adding Fabric mods");
    if (!identifier(versionId)) fail("Invalid Modrinth version ID");
    auto live=profile_directory(id);Json installed=fs::exists(live/"mods.json")?read_json(live/"mods.json"):Json::object();
    std::map<std::string,Json> versions;std::set<std::string> visiting;std::set<std::string> incompatibleProjects,incompatibleVersions;
    std::function<void(const std::string&)> resolve=[&](const std::string& current) {
        if (!identifier(current)) fail("Invalid dependency identifier");
        if (visiting.count(current)) return;
        visiting.insert(current);
        auto version=get_json(std::string(modrinth_url)+"/version/"+encode(current));
        if (!mod_compatible(version)) fail("Mod or dependency is incompatible with Minecraft 1.20.1/Fabric");
        auto project=version.at("project_id").get<std::string>();
        if (versions.count(project) && versions.at(project).at("id")!=version.at("id")) fail("Dependencies require conflicting versions of one project");
        versions[project]=version;
        for (const auto& dep:version.at("dependencies")) {
            auto type=dep.value("dependency_type",std::string());
            if (type=="incompatible") {
                if (dep.contains("project_id") && dep.at("project_id").is_string()) incompatibleProjects.insert(dep.at("project_id"));
                if (dep.contains("version_id") && dep.at("version_id").is_string()) incompatibleVersions.insert(dep.at("version_id"));
                continue;
            }
            if (type!="required") continue;
            if (dep.contains("version_id") && dep.at("version_id").is_string()) resolve(dep.at("version_id"));
            else if (dep.contains("project_id") && dep.at("project_id").is_string()) {
                auto depProject=dep.at("project_id").get<std::string>();
                if (!identifier(depProject)) fail("Invalid dependency project ID");
                auto candidates=get_json(std::string(modrinth_url)+"/project/"+encode(depProject)+"/version?loaders="+encode("[\"fabric\"]")+"&game_versions="+encode("[\"1.20.1\"]"));
                if (candidates.empty()) fail("Required mod dependency has no compatible release");
                resolve(candidates.at(0).at("id"));
            } else fail("Required dependency cannot be resolved");
        }
    };
    resolve(versionId);
    for (const auto& [project,v]:versions) if (incompatibleProjects.count(project) || incompatibleVersions.count(v.at("id"))) fail("The mod dependency graph contains an incompatible dependency");
    for (auto it=installed.begin();it!=installed.end();++it) {
        auto actual=versions.count(it.key())?versions.at(it.key()).at("id"):it.value().at("version_id");
        if (incompatibleProjects.count(it.key()) || incompatibleVersions.count(actual.get<std::string>())) fail("The selected mod conflicts with an installed mod");
    }
    Json resulting=installed;
    for (const auto& [project,v]:versions) resulting[project]={{"version_id",v.at("id")},{"dependencies",v.at("dependencies")}};
    for (auto it=resulting.begin();it!=resulting.end();++it) {
        for (const auto& dependency:it.value().value("dependencies",Json::array())) {
            auto type=dependency.value("dependency_type",std::string());
            if (type!="required" && type!="incompatible") continue;
            bool present=false;
            if (dependency.contains("version_id") && dependency.at("version_id").is_string()) {
                for (auto other=resulting.begin();other!=resulting.end();++other)
                    if (other.value().at("version_id")==dependency.at("version_id")) present=true;
            } else if (dependency.contains("project_id") && dependency.at("project_id").is_string())
                present=resulting.contains(dependency.at("project_id").get<std::string>());
            if (type=="required" && !present) fail("This update would break an installed mod's required dependency");
            if (type=="incompatible" && present) fail("An installed mod declares this dependency incompatible");
        }
    }
    ProfileTransaction transaction(live);std::size_t done=0;
    for (const auto& [project,v]:versions) {
        progress("mods",done,versions.size(),v.value("name",std::string("Mod")));
        Json chosen;
        for (const auto& file:v.at("files")) if (file.value("primary",false)) {chosen=file;break;}
        if (chosen.is_null() && !v.at("files").empty()) chosen=v.at("files").at(0);
        if (chosen.is_null()) fail("Mod release contains no downloadable files");
        auto filename=chosen.at("filename").get<std::string>();
        if (fs::u8path(filename).filename().string()!=filename || lower(fs::u8path(filename).extension().string())!=".jar") fail("Mod release must contain a JAR file");
        auto target=safe_profile_path(transaction.stage/"game"/"mods",filename);
        auto hash=chosen.at("hashes").at("sha512").get<std::string>();
        auto source=download(chosen.at("url"),hash,"sha512",chosen.value("size",std::int64_t(-1)));
        if (installed.contains(project)) {
            auto old=installed.at(project).at("filename").get<std::string>();
            if (old!=filename) fs::remove(safe_profile_path(transaction.stage/"game"/"mods",old));
        }
        for (auto it=installed.begin();it!=installed.end();++it)
            if (it.key()!=project && it.value().value("filename",std::string())==filename) fail("Two mod projects use the same destination filename");
        fs::create_directories(target.parent_path());fs::copy_file(source,target,fs::copy_options::overwrite_existing);
        installed[project]={{"version_id",v.at("id")},{"name",v.at("name")},{"filename",filename},{"sha512",hash},
            {"url",chosen.at("url")},{"size",chosen.value("size",std::int64_t(-1))},{"dependencies",v.at("dependencies")}};++done;
    }
    write(transaction.stage/"mods.json",installed.dump(2));transaction.commit();progress("complete",done,done,"Mods and required dependencies installed");
    return {{"installed",installed},{"count",done}};
}

Json LauncherServices::import_modpack(const std::string& id,const fs::path& archive) {
    require_unlocked(id);auto profile=read_profile(id);
    if (lower(archive.extension().string())!=".mrpack") fail("Select a .mrpack archive");
    auto entries=read_zip_entries(archive);
    if (!entries.count("modrinth.index.json")) fail("Modpack has no modrinth.index.json");
    auto index=Json::parse(entries.at("modrinth.index.json"));
    if (index.value("formatVersion",0)!=1 || index.value("game",std::string())!="minecraft") fail("Unsupported Modrinth pack format");
    auto dependencies=index.at("dependencies");
    if (dependencies.value("minecraft",std::string())!=game_version || !dependencies.contains("fabric-loader")
        || dependencies.contains("forge") || dependencies.contains("neoforge") || dependencies.contains("quilt-loader"))
        fail("This launcher accepts Minecraft 1.20.1/Fabric packs only");
    for (auto it=dependencies.begin();it!=dependencies.end();++it)
        if (it.key()!="minecraft" && it.key()!="fabric-loader") fail("Unsupported modpack loader dependency");
    // Validate all client paths and environment declarations before any network.
    std::set<std::string> destinations;
    for (const auto& file:index.at("files")) {
        auto path=file.at("path").get<std::string>();safe_profile_path(profile_directory(id)/"game",path);
        auto first=*fs::u8path(path).begin();
        if (first=="saves" || first=="logs" || first=="crash-reports") fail("Packs cannot replace saves or logs");
        auto collision=lower(path);
        if (!destinations.insert(collision).second) fail("Duplicate modpack destination");
        auto env=file.value("env",Json::object()).value("client",std::string("required"));
        if (env!="required" && env!="optional" && env!="unsupported") fail("Invalid modpack client environment");
        if (!hash_valid(file.at("hashes").at("sha1"),"sha1") || !hash_valid(file.at("hashes").at("sha512"),"sha512")) fail("Modpack file needs SHA-1 and SHA-512 digests");
    }
    ProfileTransaction transaction(profile_directory(id));
    // Pack installation must include the base client before the atomic pack swap.
    // Loader preparation uses a temporary profile to keep the live profile intact.
    auto tempId="pack_"+random_hex(12);
    if (fs::exists(profile_directory(tempId))) fail("Temporary modpack profile is unavailable");
    struct TemporaryProfile {fs::path path;~TemporaryProfile(){std::error_code ec;if (path_is_link(path)) fs::remove(path,ec);else fs::remove_all(path,ec);}};
    TemporaryProfile temporary{profile_directory(tempId)};
    clone_tree(transaction.stage,temporary.path);
    auto tempProfile=profile;tempProfile["id"]=tempId;write(temporary.path/"profile.json",tempProfile.dump(2));
    if (!profile.value("installed",false)) fail("Install Minecraft before importing a modpack");
    install_fabric(tempId,dependencies.at("fabric-loader"));
    fs::copy_file(temporary.path/"fabric.json",transaction.stage/"fabric.json",fs::copy_options::overwrite_existing);
    if (fs::exists(transaction.stage/"game"/"mods")) fs::remove_all(transaction.stage/"game"/"mods");
    fs::create_directories(transaction.stage/"game"/"mods");
    std::size_t done=0;
    for (const auto& file:index.at("files")) {
        auto env=file.value("env",Json::object()).value("client",std::string("required"));
        if (env=="unsupported") continue;
        auto relative=file.at("path").get<std::string>();progress("modpack",done,index.at("files").size(),relative);
        auto target=safe_profile_path(transaction.stage/"game",relative);
        fs::path source;bool fetched=false;
        for (const auto& url:file.at("downloads")) {
            try {
                source=download(url,file.at("hashes").at("sha512"),"sha512",file.value("fileSize",std::int64_t(-1)));
                if (sha1(bytes(source))!=lower(file.at("hashes").at("sha1"))) fail("Modpack secondary digest verification failed");
                fetched=true;break;
            } catch (const std::exception&) { }
        }
        if (!fetched) fail("No verified download is available for a modpack file");
        fs::create_directories(target.parent_path());fs::copy_file(source,target,fs::copy_options::overwrite_existing);++done;
    }
    auto applyOverrides=[&](const std::string& prefix) {
        for (const auto& [name,value]:entries) {
            if (name.rfind(prefix,0)!=0 || name.size()==prefix.size()) continue;
            auto relative=name.substr(prefix.size());auto rel=fs::u8path(relative);
            auto first=rel.begin()->string();
            if (first=="saves" || first=="logs" || first=="crash-reports") fail("Pack overrides cannot replace saves or logs");
            write(safe_profile_path(transaction.stage/"game",relative),value);
        }
    };
    applyOverrides("overrides/");applyOverrides("client-overrides/");
    profile["loader"]="fabric";profile["fabric_loader"]=dependencies.at("fabric-loader");
    profile["modpack"]={{"name",index.at("name")},{"version",index.at("versionId")}};
    write(transaction.stage/"profile.json",profile.dump(2));write(transaction.stage/"modpack.json",index.dump(2));
    write(transaction.stage/"mods.json",Json::object().dump());transaction.commit();
    progress("complete",done,done,"Fabric modpack imported");return {{"profile",profile},{"files",done}};
}

Json LauncherServices::launch_details(const std::string& id) {
    auto profile=read_profile(id);
    if (!profile.value("installed",false)) fail("Install Minecraft first");
    if (!profile.value("assets_installed",false)) fail("Install Minecraft assets before launch");
    if (minecraft_token_.empty() || account_.empty()) fail("Sign in with a Minecraft Java account before launch");
    if (std::chrono::steady_clock::now()+std::chrono::seconds(60)>=token_expiry_) refresh_auth();
    auto path=profile_directory(id);auto installation=read_json(path/"installation.json");
    Json classpath=Json::array();Json metadata=installation.at("metadata");
    Json fabric;
    if (profile.value("loader",std::string())=="fabric") {
        fabric=read_json(path/"fabric.json");
        if (fabric.at("loader")!=profile.at("fabric_loader")) fail("Fabric installation does not match its profile pin");
        for (const auto& jar:fabric.at("classpath")) classpath.push_back(jar);
    }
    for (const auto& jar:installation.at("classpath")) classpath.push_back(jar);
    std::string classpathValue;
#ifdef _WIN32
    constexpr char separator=';';
#else
    constexpr char separator=':';
#endif
    for (const auto& jar:classpath) {
        if (!fs::is_regular_file(fs::path(jar.get<std::string>()))) fail("A game library is missing; repair the installation");
        if (!classpathValue.empty()) classpathValue+=separator;classpathValue+=jar.get<std::string>();
    }
    auto nativePath=(path/"desktop-natives").string();auto gamePath=(path/"game").string();
    std::map<std::string,std::string> replacements={
        {"auth_player_name",account_.at("name")},{"version_name",fabric.is_null()?std::string(game_version):fabric.at("metadata").at("id").get<std::string>()},
        {"game_directory",gamePath},{"assets_root",installation.at("assets_root")},{"assets_index_name",metadata.at("assetIndex").at("id")},
        {"auth_uuid",account_.at("uuid")},{"auth_access_token",minecraft_token_},{"clientid",client_id_},{"auth_xuid",""},
        {"user_type","msa"},{"version_type","release"},{"natives_directory",nativePath},{"launcher_name","OrbisJava"},
        {"launcher_version","0.1"},{"classpath",classpathValue},{"classpath_separator",std::string(1,separator)},
        {"library_directory",(root_/"shared"/"objects").string()}};
    auto jvm=arguments_from(metadata.at("arguments").at("jvm"),replacements);
    auto game=arguments_from(metadata.at("arguments").at("game"),replacements);
    auto mainClass=metadata.at("mainClass").get<std::string>();
    if (!fabric.is_null()) {
        auto& fm=fabric.at("metadata");mainClass=fm.at("mainClass");
        if (fm.contains("arguments")) {
            for (const auto& a:arguments_from(fm.at("arguments").value("jvm",Json::array()),replacements)) jvm.push_back(a);
            for (const auto& a:arguments_from(fm.at("arguments").value("game",Json::array()),replacements)) game.push_back(a);
        }
    }
    jvm.insert(jvm.begin(),"-Xmx"+std::to_string(profile.value("memory_mb",1536))+"M");
    Json argv=jvm;argv.push_back(mainClass);for (const auto& arg:game) argv.push_back(arg);
    return {{"main_class",mainClass},{"classpath",classpath},{"jvm_args",jvm},{"game_args",game},{"arguments",argv},
        {"game_directory",gamePath},{"natives_directory",nativePath},{"java_major",17},{"target","ps4"},
        {"desktop_natives_installed",installation.value("desktop_natives_installed",false)},
        {"account",account_},{"sensitive_values",Json::array({minecraft_token_})}};
}

Json LauncherServices::dispatch(const std::string& action,const Json& params) {
    if (!params.is_object()) fail("Service parameters must be a JSON object");
    auto id=[&](){return params.at("id").get<std::string>();};
    if (action=="status") return status();
    if (action=="profile.list") return status().at("profiles");
    if (action=="profile.create") {
        auto profileId=id();auto path=profile_directory(profileId);
        if (fs::exists(path)) fail("Profile already exists");
        auto name=params.value("name",profileId);
        if (name.empty() || name.size()>128) fail("Profile name must use 1-128 characters");
        int memory=params.value("memory_mb",1536);if (memory<512 || memory>3072) fail("Profile memory must be between 512 and 3072 MiB");
        Json profile={{"id",profileId},{"name",name},{"minecraft",game_version},{"target","ps4"},{"firmware","11.00"},
            {"loader","vanilla"},{"fabric_loader",nullptr},{"installed",false},{"assets_installed",false},{"desktop_natives_installed",false},
            {"memory_mb",memory},{"controller",{{"sensitivity",1.0},{"invert_y",false}}}};
        fs::create_directories(path);
        for (const auto& directory:{"saves","mods","resourcepacks","config","logs"}) fs::create_directories(path/"game"/directory);
        save_profile(profile);return profile;
    }
    if (action=="profile.rename" || action=="profile.settings") {
        auto profileId=id();require_unlocked(profileId);auto profile=read_profile(profileId);
        if (params.contains("name")) {
            auto name=params.at("name").get<std::string>();if (name.empty() || name.size()>128) fail("Invalid profile name");profile["name"]=name;
        }
        if (params.contains("memory_mb")) {
            int memory=params.at("memory_mb");if (memory<512 || memory>3072) fail("Memory must be between 512 and 3072 MiB");profile["memory_mb"]=memory;
        }
        if (params.contains("sensitivity")) {
            double sensitivity=params.at("sensitivity");if (sensitivity<0.1 || sensitivity>5.0) fail("Sensitivity must be 0.1-5.0");profile["controller"]["sensitivity"]=sensitivity;
        }
        if (params.contains("invert_y")) profile["controller"]["invert_y"]=params.at("invert_y").get<bool>();
        if (params.contains("sensitivity") || params.contains("invert_y")) {
            const auto configPath=safe_profile_path(profile_game_directory(profileId),"config/ps4java-controller.json");
            if (fs::exists(configPath)) {
                auto config=Json::parse(bytes(configPath,64u*1024u));
                if (!config.is_object()) fail("Controller configuration must be a JSON object");
                config["sensitivity"]=profile.at("controller").at("sensitivity");
                config["invert_y"]=profile.at("controller").at("invert_y");
                // Parse and validate both files before staging. Commit the pair
                // together so settings shown by the launcher match gameplay.
                ProfileTransaction transaction(profile_directory(profileId));
                write(transaction.stage/"profile.json",profile.dump(2));
                write(safe_profile_path(transaction.stage/"game","config/ps4java-controller.json"),config.dump(2));
                transaction.commit();return profile;
            }
        }
        save_profile(profile);return profile;
    }
    if (action=="profile.delete") {auto profileId=id();require_unlocked(profileId);require_tree_no_links(profile_directory(profileId));fs::remove_all(profile_directory(profileId));return {{"deleted",profileId}};}
    if (action=="minecraft.install" || action=="minecraft.repair") {
        auto profileId=id();auto profile=read_profile(profileId);
        auto result=install_minecraft(profileId,params.value("desktop_natives",profile.value("desktop_natives_installed",false)),params.value("assets",true));
        if (action=="minecraft.repair" && profile.value("loader",std::string())=="fabric") {
            install_fabric(profileId,profile.at("fabric_loader"));
            auto live=profile_directory(profileId);
            auto mods=fs::exists(live/"mods.json")?read_json(live/"mods.json"):Json::object();
            Json files=Json::array();
            for (auto it=mods.begin();it!=mods.end();++it) {
                if (!it.value().contains("url")) continue;
                files.push_back({{"path","mods/"+it.value().at("filename").get<std::string>()},
                    {"downloads",Json::array({it.value().at("url")})},{"hashes",{{"sha512",it.value().at("sha512")}}},
                    {"fileSize",it.value().value("size",std::int64_t(-1))}});
            }
            if (fs::exists(live/"modpack.json")) {
                const auto pack=read_json(live/"modpack.json");
                for (const auto& entry:pack.at("files"))
                    if (entry.value("env",Json::object()).value("client",std::string("required"))!="unsupported") files.push_back(entry);
            }
            ProfileTransaction transaction(live);std::size_t repaired=0,done=0;
            for (const auto& entry:files) {
                auto hash=entry.at("hashes").at("sha512").get<std::string>();
                auto target=safe_profile_path(transaction.stage/"game",entry.at("path"));
                progress("repair",done++,files.size(),entry.at("path"));
                if (fs::exists(target) && fs::is_regular_file(target) && sha512(bytes(target))==lower(hash)) continue;
                fs::path source;
                for (const auto& url:entry.at("downloads")) {
                    try {source=download(url,hash,"sha512",entry.value("fileSize",std::int64_t(-1)));break;}catch(const std::exception&){ }
                }
                if (source.empty()) fail("No verified download is available to repair a mod");
                fs::create_directories(target.parent_path());fs::copy_file(source,target,fs::copy_options::overwrite_existing);++repaired;
            }
            transaction.commit();result["mods_repaired"]=repaired;
            progress("complete",files.size(),files.size(),"Minecraft, Fabric and managed mods verified");
        }
        return result;
    }
    if (action=="fabric.versions") return get_json(fabric_url);
    if (action=="fabric.install") return install_fabric(id(),params.at("version"));
    if (action=="auth.begin") return begin_auth(params);
    if (action=="auth.poll") return poll_auth();
    if (action=="auth.refresh") return refresh_auth();
    if (action=="auth.logout") {
        std::fill(minecraft_token_.begin(),minecraft_token_.end(),'\0');minecraft_token_.clear();
        std::fill(refresh_token_.begin(),refresh_token_.end(),'\0');refresh_token_.clear();
        std::fill(device_code_.begin(),device_code_.end(),'\0');device_code_.clear();account_=Json::object();
        return {{"authenticated",false}};
    }
    if (action=="modrinth.search") {
        auto query=params.value("query",std::string());if (query.size()>256) fail("Search query is too long");
        int limit=params.value("limit",20);if (limit<1 || limit>100) fail("Search limit must be 1-100");
        auto type=params.value("type",std::string("mod"));if (type!="mod" && type!="modpack") fail("Search type must be mod or modpack");
        auto facets=Json::array({Json::array({"versions:1.20.1"}),Json::array({"categories:fabric"}),Json::array({"project_type:"+type})});
        return get_json(std::string(modrinth_url)+"/search?query="+encode(query)+"&limit="+std::to_string(limit)+"&facets="+encode(facets.dump()));
    }
    if (action=="modrinth.versions") {
        auto project=params.at("project_id").get<std::string>();if (!identifier(project)) fail("Invalid project ID");
        return get_json(std::string(modrinth_url)+"/project/"+encode(project)+"/version?loaders="+encode("[\"fabric\"]")+"&game_versions="+encode("[\"1.20.1\"]"));
    }
    if (action=="modrinth.install") return install_modrinth(id(),params.at("version_id"));
    if (action=="modrinth.pack.install") {
        auto profileId=id();require_unlocked(profileId);
        auto versionId=params.at("version_id").get<std::string>();if (!identifier(versionId)) fail("Invalid pack version ID");
        auto version=get_json(std::string(modrinth_url)+"/version/"+encode(versionId));
        if (!mod_compatible(version)) fail("Modpack is incompatible with Minecraft 1.20.1/Fabric");
        Json chosen;
        for (const auto& candidate:version.at("files"))
            if (candidate.value("primary",false)) {chosen=candidate;break;}
        if (chosen.is_null() && !version.at("files").empty()) chosen=version.at("files").at(0);
        if (chosen.is_null() || lower(fs::u8path(chosen.at("filename").get<std::string>()).extension().string())!=".mrpack")
            fail("Selected release has no Modrinth pack archive");
        const auto hash=chosen.at("hashes").at("sha512").get<std::string>();
        progress("modpack-download",0,1,version.value("name",std::string("Modpack")));
        const auto object=download(chosen.at("url"),hash,"sha512",chosen.value("size",std::int64_t(-1)));
        const auto archive=safe_profile_path(root_/"shared"/"packs",lower(hash)+".mrpack");
        fs::create_directories(archive.parent_path());fs::copy_file(object,archive,fs::copy_options::overwrite_existing);
        return import_modpack(profileId,archive);
    }
    if (action=="modrinth.remove") {
        auto profileId=id();require_unlocked(profileId);auto live=profile_directory(profileId);
        auto mods=fs::exists(live/"mods.json")?read_json(live/"mods.json"):Json::object();auto project=params.at("project_id").get<std::string>();
        if (!mods.contains(project)) fail("Mod project is not installed");ProfileTransaction transaction(live);
        for (auto it=mods.begin();it!=mods.end();++it) if (it.key()!=project)
            for (const auto& dependency:it.value().value("dependencies",Json::array())) {
                if (dependency.value("dependency_type",std::string())!="required") continue;
                if ((dependency.contains("project_id") && dependency.at("project_id")==project)
                    || (dependency.contains("version_id") && dependency.at("version_id")==mods.at(project).at("version_id")))
                    fail("Another installed mod requires this project");
            }
        fs::remove(safe_profile_path(transaction.stage/"game"/"mods",mods.at(project).at("filename")));
        mods.erase(project);write(transaction.stage/"mods.json",mods.dump(2));transaction.commit();return {{"installed",mods}};
    }
    if (action=="modrinth.installed") {
        auto file=profile_directory(id())/"mods.json";return fs::exists(file)?read_json(file):Json::object();
    }
    if (action=="modpack.import") return import_modpack(id(),fs::u8path(params.at("path").get<std::string>()));
    fail("Unknown launcher action: "+action);
}
} // namespace ps4java
