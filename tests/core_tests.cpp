#include "ps4java/platform.hpp"
#include "ps4java/archive.hpp"
#include <miniz.h>
#include <iostream>
#include <stdexcept>
using namespace ps4java;
static void require(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
template<class F> static void rejects(F operation){bool threw=false;try{operation();}catch(...){threw=true;}require(threw,"Expected rejection");}
int main(){
 try {
    require(sha1("abc")=="a9993e364706816aba3e25717850c26c9cd0d89d","SHA1");
    require(sha256("abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","SHA256");
    require(sha512("abc")=="ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f","SHA512");
    for(const auto* path:{"../escape","/absolute","C:/drive","mods\\bad","mods/../bad","mods/file:stream","mods/CON.jar","mods/file. ","mods//bad","mods/a\n.jar"})require(!safe_relative_path(path),"Unsafe path accepted");
    require(safe_relative_path("mods/example.jar"),"Valid path rejected");
    require(constant_time_equal("abc","abc")&&!constant_time_equal("abc","abd")&&!constant_time_equal("abc","abcd"),"Constant time comparison");
    const auto root=fs::temp_directory_path()/("ps4java-test-"+random_hex(8));fs::create_directories(root);
    struct Clean{fs::path p;~Clean(){std::error_code ec;fs::remove_all(p,ec);}}clean{root};
    atomic_write(root/"data.json","first");atomic_write(root/"data.json","second");require(read_file(root/"data.json")=="second","Atomic replacement");
    rejects([&]{confined_path(root,"../outside");});
    auto create_zip=[&](const std::string& name,const std::string& payload){
        const auto path=root/(random_hex(4)+".zip");mz_zip_archive zip{};require(mz_zip_writer_init_file(&zip,path.string().c_str(),0),"ZIP create");
        require(mz_zip_writer_add_mem(&zip,name.c_str(),payload.data(),payload.size(),MZ_BEST_COMPRESSION),"ZIP add");require(mz_zip_writer_finalize_archive(&zip),"ZIP finalize");mz_zip_writer_end(&zip);return path;
    };
    require(read_zip_entries(create_zip("mods/a.jar","hello")).at("mods/a.jar")=="hello","ZIP extraction");
    rejects([&]{read_zip_entries(create_zip("../escape","hello"));});
    rejects([&]{read_zip_entries(create_zip("mods/a.jar",std::string(100,'a')),50,50);});
    SystemHttpClient http;rejects([&]{http.request("GET","http://example.com/");});
    std::cout<<"Core checks passed: hashes, path confinement, atomic replacement, ZIP validation, HTTPS policy\n";return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
