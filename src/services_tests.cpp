// AliLauncher — created and maintained by AliHashemYT.
#include "ps4java/services.hpp"
#include "ps4java/archive.hpp"
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <thread>
#include <cstdlib>

namespace ps4java {
namespace {
void check(bool condition,const char* message) {if(!condition)throw std::runtime_error(message);}
template<class F> void rejects(F function,const char* message) {
    bool rejected=false;try{function();}catch(const std::exception&){rejected=true;}
    check(rejected,message);
}
void file(const fs::path& path,const std::string& value) {atomic_write(path,std::string_view(value));}
struct MockHttp : HttpClient {
    std::map<std::string,HttpResponse> responses;
    std::map<std::string,int> calls;
    std::function<void(const std::string&,const std::string&,const std::map<std::string,std::string>&,const std::string&)> inspect;
    void json(const std::string& url,const Json& value,int status=200) {responses[url]={status,Json::object(),value.dump()};}
    void raw(const std::string& url,const std::string& value,int status=200) {responses[url]={status,Json::object(),value};}
    HttpResponse request(const std::string& method,const std::string& url,const std::map<std::string,std::string>& headers,const std::string& body) override {
        ++calls[url];if(inspect)inspect(method,url,headers,body);
        if(!responses.count(url))throw std::runtime_error("Unexpected mock URL: "+url);
        return responses.at(url);
    }
};
Json artifact(const std::string& url,const std::string& data) {return {{"url",url},{"sha1",sha1(data)},{"size",data.size()}};}
// Tiny stored ZIP writer gives tests actual archives and CRCs without requiring
// a Java runtime, shell extractor, or network fixtures.
std::string zip(const std::map<std::string,std::string>& entries) {
    auto number=[](std::string& out,std::uint32_t value,int width){for(int i=0;i<width;++i)out.push_back(char(value>>(i*8)));};
    auto crc=[](const std::string& text){std::uint32_t result=~0u;for(unsigned char c:text){result^=c;for(int i=0;i<8;++i)result=(result>>1)^((result&1)?0xedb88320u:0u);}return ~result;};
    std::string result,directory;
    for(const auto& [name,data]:entries) {
        auto offset=result.size();auto checksum=crc(data);
        number(result,0x04034b50,4);number(result,20,2);number(result,0,2);number(result,0,2);
        number(result,0,2);number(result,0,2);number(result,checksum,4);number(result,data.size(),4);number(result,data.size(),4);
        number(result,name.size(),2);number(result,0,2);result+=name;result+=data;
        number(directory,0x02014b50,4);number(directory,20,2);number(directory,20,2);number(directory,0,2);number(directory,0,2);
        number(directory,0,2);number(directory,0,2);number(directory,checksum,4);number(directory,data.size(),4);number(directory,data.size(),4);
        number(directory,name.size(),2);number(directory,0,2);number(directory,0,2);number(directory,0,2);number(directory,0,2);number(directory,0,4);number(directory,offset,4);directory+=name;
    }
    auto directoryOffset=result.size();result+=directory;
    number(result,0x06054b50,4);number(result,0,2);number(result,0,2);number(result,entries.size(),2);number(result,entries.size(),2);
    number(result,directory.size(),4);number(result,directoryOffset,4);number(result,0,2);return result;
}
Json mod(const std::string& id,const std::string& project,const std::string& url,const std::string& body,Json deps=Json::array()) {
    return {{"id",id},{"project_id",project},{"name",project},{"game_versions",Json::array({"1.20.1"})},
        {"loaders",Json::array({"fabric"})},{"dependencies",deps},{"files",Json::array({{
            {"primary",true},{"url",url},{"filename",project+".jar"},{"size",body.size()},{"hashes",{{"sha512",sha512(body)},{"sha1",sha1(body)}}}}})}};
}
}

void run_services_tests() {
    const auto root=fs::temp_directory_path()/("ps4java-services-"+random_hex(8));
    struct Cleanup {fs::path root;~Cleanup(){std::error_code ec;fs::remove_all(root,ec);}} cleanup{root};
    MockHttp http;LauncherServices service(http,root);
    rejects([&]{service.dispatch("profile.create",{{"id","../escape"}});},"Traversal profile ID accepted");
    for(const auto& unsafe:{"../evil","mods/../../evil","C:/outside","mods\\evil","mods/con.jar","mods/a:secret","/etc/passwd","mods/name.","mods//bad"})
        rejects([&]{safe_profile_path(root,unsafe);},"Unsafe path accepted");
    auto first=service.dispatch("profile.create",{{"id","main"},{"name","Main"}});
    service.dispatch("profile.create",{{"id","other"}});
    check(first.at("minecraft")=="1.20.1" && first.at("target")=="ps4","Wrong profile defaults");
    check(service.profile_game_directory("main")!=service.profile_game_directory("other"),"Profiles are not isolated");
    const auto controllerConfig=service.profile_game_directory("other")/"config"/"ps4java-controller.json";
    file(controllerConfig,Json{{"enabled",true},{"sensitivity",1.0},{"invert_y",false},{"deadzone",0.17},{"custom",{{"preserved",true}}}}.dump());
    service.dispatch("profile.settings",{{"id","other"},{"sensitivity",2.3},{"invert_y",true}});
    auto controller=Json::parse(read_file(controllerConfig));
    check(controller.at("sensitivity")==2.3 && controller.at("invert_y")==true,"Controller config did not follow profile settings");
    check(controller.at("deadzone")==0.17 && controller.at("custom").at("preserved")==true && controller.at("enabled")==true,"Controller config lost unrelated fields");
    const auto oldProfile=read_file(service.profile_directory("other")/"profile.json");
    file(controllerConfig,"{malformed");
    rejects([&]{service.dispatch("profile.settings",{{"id","other"},{"sensitivity",1.5},{"name","Should not save"}});},"Malformed controller config accepted");
    check(read_file(service.profile_directory("other")/"profile.json")==oldProfile,"Malformed controller config still changed profile settings");
    service.dispatch("profile.rename",{{"id","other"},{"name","Renamed without controller changes"}});
    file(controllerConfig,controller.dump());
    file(service.profile_game_directory("main")/"saves"/"world"/"level.dat","world-save");
    service.set_profile_running("main",true);
    rejects([&]{service.dispatch("profile.rename",{{"id","main"},{"name","Blocked"}});},"Running profile modification accepted");
    rejects([&]{service.dispatch("profile.delete",{{"id","main"}});},"Running profile deletion accepted");
    service.set_profile_running("main",false);
#ifdef _WIN32
    auto outside=root/"outside",junction=service.profile_game_directory("main")/"mods"/"escape";
    fs::create_directories(outside);file(outside/"keep.txt","outside-data");
    auto command="cmd.exe /d /c mklink /J \""+junction.string()+"\" \""+outside.string()+"\" >NUL 2>&1";
    check(std::system(command.c_str())==0,"Cannot create junction regression fixture");
    struct JunctionCleanup {fs::path path;~JunctionCleanup(){std::error_code error;fs::remove(path,error);}} junctionCleanup{junction};
    check(path_is_link(junction),"NTFS junction was not recognized as a link");
    rejects([&]{safe_profile_path(service.profile_game_directory("main"),"mods/escape/keep.txt");},"Junction path escape accepted");
    rejects([&]{service.dispatch("profile.delete",{{"id","main"}});},"Profile delete traversed a junction");
    check(read_file(outside/"keep.txt")=="outside-data","Junction operation damaged outside files");
    fs::remove(junction);
#endif

    const std::string client="mock-client",core="mock-library",asset="texture";
    const std::string nativeZip=zip({{"lwjgl.dll","x64-native"}});
    Json index={{"objects",{{"texture.png",{{"hash",sha1(asset)},{"size",asset.size()}}}}}};
    Json metadata={{"id","1.20.1"},{"javaVersion",{{"majorVersion",17}}},{"mainClass","net.minecraft.client.main.Main"},
        {"downloads",{{"client",artifact("https://example.test/client.jar",client)}}},
        {"assetIndex",artifact("https://example.test/assets.json",index.dump())},
        {"libraries",Json::array({
            {{"name","example:core:1"},{"downloads",{{"artifact",artifact("https://example.test/core.jar",core)}}}},
            {{"name","org.lwjgl:lwjgl:3.3.1:natives-windows"},{"downloads",{{"artifact",artifact("https://example.test/native.jar",nativeZip)}}}},
            {{"name","org.lwjgl:lwjgl:3.3.1:natives-windows-arm64"},{"downloads",{{"artifact",artifact("https://example.test/nativearm.jar","arm-native")}}}}})},
        {"arguments",{{"jvm",Json::array({"-Djava.library.path=${natives_directory}","-cp","${classpath}"})},
            {"game",Json::array({"--username","${auth_player_name}","--version","${version_name}","--gameDir","${game_directory}",
                "--assetsDir","${assets_root}","--assetIndex","${assets_index_name}","--uuid","${auth_uuid}","--accessToken","${auth_access_token}","--userType","msa"})}}}};
    metadata["assetIndex"]["id"]="5";
    http.json("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json",{{"versions",Json::array({{
        {"id","1.20.1"},{"url","https://example.test/version.json"},{"sha1",sha1(metadata.dump())}}})}});
    http.json("https://example.test/version.json",metadata);http.raw("https://example.test/client.jar",client);http.raw("https://example.test/core.jar",core);
    http.raw("https://example.test/native.jar",nativeZip);http.json("https://example.test/assets.json",index);
    http.raw("https://resources.download.minecraft.net/"+sha1(asset).substr(0,2)+"/"+sha1(asset),asset);
    int progressCount=0;service.set_progress_callback([&](const Json& p){check(p.contains("phase"),"Progress has no phase");++progressCount;});
    auto installation=service.dispatch("minecraft.install",{{"id","main"},{"desktop_natives",true}});
    check(installation.at("native_play_ready")==false,"Desktop installation enabled native play");
    check(http.calls["https://example.test/nativearm.jar"]==0,"Wrong native architecture downloaded");
    check(read_file(service.profile_directory("main")/"desktop-natives"/"lwjgl.dll")=="x64-native","Native extraction failed");
    check(read_file(service.profile_game_directory("main")/"saves"/"world"/"level.dat")=="world-save","Install destroyed a world");
    check(progressCount>3,"No install progress emitted");
    const auto installed=Json::parse(read_file(service.profile_directory("main")/"installation.json"));
    auto corePath=fs::path(installed.at("records").at(1).at("object").get<std::string>());
    file(corePath,"corrupted");service.dispatch("minecraft.repair",{{"id","main"}});
    check(read_file(corePath)==core,"Corrupted library not repaired");
    check(http.calls["https://example.test/core.jar"]==2,"Repair did not fetch corrupt file");
    service.dispatch("profile.create",{{"id","failed"}});fs::remove(corePath);http.raw("https://example.test/core.jar","invalid-download");
    rejects([&]{service.dispatch("minecraft.install",{{"id","failed"}});},"Bad download digest accepted");
    check(!Json::parse(read_file(service.profile_directory("failed")/"profile.json")).at("installed").get<bool>(),"Failed install marked complete");
    http.raw("https://example.test/core.jar",core);service.dispatch("minecraft.repair",{{"id","main"}});

    const std::string fabric="mock-fabric";
    http.json("https://meta.fabricmc.net/v2/versions/loader/1.20.1",Json::array({{{"loader",{{"version","0.16.10"},{"stable",true}}}}}));
    Json fm={{"id","fabric-loader-0.16.10-1.20.1"},{"inheritsFrom","1.20.1"},{"mainClass","net.fabricmc.loader.impl.launch.knot.KnotClient"},
        {"libraries",Json::array({{{"name","net.fabricmc:fabric-loader:0.16.10"},{"url","https://maven.fabricmc.net/"}}})}};
    http.json("https://meta.fabricmc.net/v2/versions/loader/1.20.1/0.16.10/profile/json",fm);
    http.raw("https://maven.fabricmc.net/net/fabricmc/fabric-loader/0.16.10/fabric-loader-0.16.10.jar.sha1",sha1(fabric));
    http.raw("https://maven.fabricmc.net/net/fabricmc/fabric-loader/0.16.10/fabric-loader-0.16.10.jar",fabric);
    service.dispatch("fabric.install",{{"id","main"},{"version","0.16.10"}});
    check(Json::parse(read_file(service.profile_directory("main")/"profile.json")).at("fabric_loader")=="0.16.10","Fabric Loader not pinned");
    rejects([&]{service.dispatch("fabric.install",{{"id","main"},{"version","latest"}});},"Unpinned Fabric release accepted");
    auto dependency=mod("dep1","dependency","https://example.test/dependency.jar","dependency-content");
    auto requested=mod("mod1","requested","https://example.test/requested.jar","requested-content",Json::array({{
        {"dependency_type","required"},{"version_id","dep1"},{"project_id","dependency"}}}));
    http.json("https://api.modrinth.com/v2/version/mod1",requested);http.json("https://api.modrinth.com/v2/version/dep1",dependency);
    http.raw("https://example.test/dependency.jar","dependency-content");http.raw("https://example.test/requested.jar","requested-content");
    auto mods=service.dispatch("modrinth.install",{{"id","main"},{"version_id","mod1"}});
    check(mods.at("count")==2 && fs::exists(service.profile_game_directory("main")/"mods"/"dependency.jar"),"Required dependency not installed");
    rejects([&]{service.dispatch("modrinth.remove",{{"id","main"},{"project_id","dependency"}});},"Required mod removal accepted");
    file(service.profile_game_directory("main")/"mods"/"dependency.jar","damaged-mod");
    auto repair=service.dispatch("minecraft.repair",{{"id","main"}});
    check(repair.at("mods_repaired")==1 && read_file(service.profile_game_directory("main")/"mods"/"dependency.jar")=="dependency-content","Managed mod not repaired");
    auto depUpdate=mod("dep2","dependency","https://example.test/dependency2.jar","new-dependency");
    http.json("https://api.modrinth.com/v2/version/dep2",depUpdate);
    rejects([&]{service.dispatch("modrinth.install",{{"id","main"},{"version_id","dep2"}});},"Update broke another mod's pinned dependency");
    auto incompatible=mod("wrong","wrong","https://example.test/wrong.jar","content");incompatible["game_versions"]=Json::array({"1.21"});
    http.json("https://api.modrinth.com/v2/version/wrong",incompatible);
    rejects([&]{service.dispatch("modrinth.install",{{"id","main"},{"version_id","wrong"}});},"Incompatible mod accepted");
    auto failedMod=mod("bad","bad","https://example.test/bad.jar","expected");http.json("https://api.modrinth.com/v2/version/bad",failedMod);
    http.raw("https://example.test/bad.jar","corrupt");
    rejects([&]{service.dispatch("modrinth.install",{{"id","main"},{"version_id","bad"}});},"Corrupt mod accepted");
    check(fs::exists(service.profile_game_directory("main")/"mods"/"requested.jar"),"Failed mod transaction destroyed existing mods");

    const auto packBody=std::string("pack-mod");http.raw("https://example.test/pack.jar",packBody);
    Json pack={{"formatVersion",1},{"game","minecraft"},{"versionId","v1"},{"name","Test pack"},
        {"dependencies",{{"minecraft","1.20.1"},{"fabric-loader","0.16.10"}}},
        {"files",Json::array({{{"path","mods/pack.jar"},{"fileSize",packBody.size()},
            {"hashes",{{"sha1",sha1(packBody)},{"sha512",sha512(packBody)}}},{"downloads",Json::array({"https://example.test/pack.jar"})}}})}};
    auto packPath=root/"test.mrpack";
    file(packPath,zip({{"modrinth.index.json",pack.dump()},{"overrides/config/test.txt","common"},{"client-overrides/config/test.txt","client"}}));
    service.dispatch("modpack.import",{{"id","main"},{"path",packPath.string()}});
    check(read_file(service.profile_game_directory("main")/"config"/"test.txt")=="client","Client override precedence is wrong");
    check(read_file(service.profile_game_directory("main")/"saves"/"world"/"level.dat")=="world-save","Pack import destroyed worlds");
    auto packed=read_file(packPath);auto remote=mod("pack1","pack","https://example.test/remote.mrpack",packed);remote["files"][0]["filename"]="remote.mrpack";
    http.json("https://api.modrinth.com/v2/version/pack1",remote);http.raw("https://example.test/remote.mrpack",packed);
    service.dispatch("modrinth.pack.install",{{"id","main"},{"version_id","pack1"}});
    file(service.profile_game_directory("main")/"mods"/"pack.jar","damaged-pack-mod");
    service.dispatch("minecraft.repair",{{"id","main"}});
    check(read_file(service.profile_game_directory("main")/"mods"/"pack.jar")==packBody,"Modpack file not repaired");
    pack["files"][0]["path"]="../profile.json";file(packPath,zip({{"modrinth.index.json",pack.dump()}}));
    rejects([&]{service.dispatch("modpack.import",{{"id","main"},{"path",packPath.string()}});},"Pack traversal accepted");
    file(packPath,zip({{"modrinth.index.json",pack.dump()},{"../outside","bad"}}));
    rejects([&]{read_zip_entries(packPath);},"ZIP traversal accepted");

    rejects([&]{service.dispatch("auth.begin");},"Login accepted without own client registration");
    const std::string clientId="12345678-1234-1234-1234-123456789abc";
    http.json("https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode",{
        {"device_code","secret-device"},{"user_code","VISIBLE"},{"verification_uri","https://microsoft.com/devicelogin"},{"interval",1},{"expires_in",120}});
    http.json("https://login.microsoftonline.com/consumers/oauth2/v2.0/token",{{"access_token","secret-microsoft"},{"refresh_token","secret-refresh"}});
    http.json("https://user.auth.xboxlive.com/user/authenticate",{{"Token","secret-xbox"}});
    http.json("https://xsts.auth.xboxlive.com/xsts/authorize",{{"Token","secret-xsts"},{"DisplayClaims",{{"xui",Json::array({{{"uhs","12345"}}})}}}});
    http.json("https://api.minecraftservices.com/authentication/login_with_xbox",{{"access_token","secret-minecraft"},{"expires_in",3600}});
    http.json("https://api.minecraftservices.com/entitlements/mcstore",{{"items",Json::array({{{"name","game_minecraft"}}})}});
    http.json("https://api.minecraftservices.com/minecraft/profile",{{"id","1234567890abcdef1234567890abcdef"},{"name","TestPlayer"}});
    http.inspect=[&](const std::string& method,const std::string& url,const std::map<std::string,std::string>& headers,const std::string& body) {
        if(url.find("devicecode")!=std::string::npos)check(method=="POST" && body.find(clientId)!=std::string::npos && body.find("XboxLive.signin")!=std::string::npos,"Device flow uses wrong client or scope");
        if(url.find("/entitlements/")!=std::string::npos)check(headers.at("Authorization")=="Bearer secret-minecraft","Ownership check is unauthenticated");
        if(url.find("user.auth.xboxlive.com")!=std::string::npos)check(Json::parse(body).at("Properties").at("RpsTicket")=="d=secret-microsoft","Wrong Xbox ticket");
    };
    auto device=service.dispatch("auth.begin",{{"client_id",clientId}});
    check(!device.contains("device_code") && device.at("user_code")=="VISIBLE","Device secret exposed");
    auto pending=service.dispatch("auth.poll");check(pending.at("state")=="authorization_pending","Early polling not rate-limited");
    check(http.calls["https://login.microsoftonline.com/consumers/oauth2/v2.0/token"]==0,"Provider polled before interval");
    std::this_thread::sleep_for(std::chrono::milliseconds(1100));
    auto auth=service.dispatch("auth.poll");check(auth.at("authenticated")==true,"Auth exchange failed");
    check(service.status().dump().find("secret-")==std::string::npos,"Credentials leaked into status");
    auto launch=service.launch_details("main");
    check(launch.at("main_class")=="net.fabricmc.loader.impl.launch.knot.KnotClient","Fabric launch main class wrong");
    check(launch.at("arguments").dump().find("secret-minecraft")!=std::string::npos,"Game launch omitted access token");
    check(launch.at("target")=="ps4" && launch.at("desktop_natives_installed")==true,"Desktop/native target separation lost");
    for(const auto& entry:fs::recursive_directory_iterator(root))if(entry.is_regular_file())
        check(read_file(entry.path()).find("secret-")==std::string::npos,"Credentials persisted to disk");
    service.dispatch("auth.logout");check(service.status().at("authenticated")==false,"Logout failed");
    rejects([&]{service.launch_details("main");},"Anonymous launch accepted");
    http.json("https://api.minecraftservices.com/entitlements/mcstore",{{"items",Json::array()}});
    service.dispatch("auth.begin",{{"client_id",clientId}});std::this_thread::sleep_for(std::chrono::milliseconds(1100));
    rejects([&]{service.dispatch("auth.poll");},"Unowned Minecraft account accepted");
    check(service.status().at("authenticated")==false,"Unowned account was retained");
    http.json("https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode",{
        {"device_code","secret-device"},{"user_code","VISIBLE"},{"verification_uri","https://microsoft.com/devicelogin"},{"interval",1},{"expires_in",0}});
    service.dispatch("auth.begin",{{"client_id",clientId}});
    rejects([&]{service.dispatch("auth.poll");},"Expired device code accepted");

    // Simulate a power loss after an old profile file has been moved aside.
    auto configuration=service.profile_directory("other")/"profile.json";
    fs::rename(configuration,fs::path(configuration.string()+".previous"));
    LauncherServices recovered(http,root);
    check(fs::exists(configuration) && recovered.dispatch("profile.list").size()==3,"Abandoned profile metadata not recovered");
}
} // namespace ps4java

int main() {
    try {ps4java::run_services_tests();std::cout<<"Service tests passed\n";return 0;}
    catch(const std::exception& error){std::cerr<<"Service test failure: "<<error.what()<<"\n";return 1;}
}
