/* AliLauncher by AliHashemYT. Real directory I/O with typed dirent fixture. */
#include "host_dirent_fixture.hpp"
#include <direct.h>
static char* host_getcwd(char* p,size_t n){if(!_getcwd(p,(int)n))return nullptr;for(char*c=p;*c;c++)if(*c=='\\')*c='/';return p;}
#define mkdir(p,m) _mkdir(p)
#define getcwd host_getcwd
#include "startup_paths.hpp"
#undef stat
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"PATHS247_FAILED line=%d errno=%d\n",__LINE__,errno);return 2;}}while(0)
int main(int argc,char**argv){
    CHECK(argc==2);fs::path root=fs::absolute(argv[1]);CHECK(!fs::exists(root));fs::create_directories(root);
    fs::path game=root/"isolated-game";fs::create_directories(game/"saves");std::ofstream(game/"saves/canary.txt")<<"save-must-remain";
    std::string directory=game.generic_string();CHECK(ali247_startup_paths(directory.c_str())==0);
    CHECK(fs::exists(game/"logs"));std::ofstream("logs/latest.log")<<"fixture-relative-log";CHECK(fs::file_size(game/"logs/latest.log")>0);
    CHECK(ali247_startup_paths(directory.c_str())==0);CHECK(fs::file_size(game/"saves/canary.txt")==16);
    CHECK(ali247_startup_paths(nullptr)==EINVAL);CHECK(ali247_startup_paths("")==EINVAL);
    injected_entry=(game/"logs").generic_string();injected_type=DT_LNK;CHECK(ali247_startup_paths(directory.c_str())==ELOOP);
    injected_type=0;CHECK(ali247_startup_paths(directory.c_str())==ENOTSUP);injected_entry.clear();
    fs::path other=root/"file-instead-of-logs";fs::create_directory(other);std::ofstream(other/"logs")<<"must-not-overwrite";
    CHECK(ali247_startup_paths(other.generic_string().c_str())==ENOTDIR);CHECK(fs::file_size(other/"logs")==18);
    injected_entry=game.generic_string();injected_type=DT_LNK;CHECK(ali247_startup_paths(directory.c_str())==ELOOP);injected_entry.clear();
    CHECK(raw_lstat_calls==0);CHECK(fs::file_size(game/"saves/canary.txt")==16);
    printf("PATHS247_REFERENCE_PASSED checks=%u actualDirectoryAndRelativeLogIO=true realNoFollowHelper=true typedDirectoryEntriesSupplied=true saveCanaryPreserved=true\n",checks);return 0;
}
