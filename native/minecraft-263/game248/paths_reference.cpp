/* AliLauncher by AliHashemYT. Genuine upstream anchor and controlled cwd absence. */
#include "host_dirent_fixture.hpp"
#include "host_platform.hpp"
#include <orbis/libkernel.h>
#include <cstdarg>
static unsigned chdirCalls,cwdCalls,checks;
static bool chdirFixtureSucceeds;
static int unavailable_chdir248(const char*){++chdirCalls;if(chdirFixtureSucceeds)return 0;errno=ENOSYS;return -1;}
static char* unavailable_getcwd248(char*,size_t){++cwdCalls;errno=ENOSYS;return nullptr;}
#define chdir unavailable_chdir248
#define getcwd unavailable_getcwd248
#define ali247_startup_paths old247_startup_paths
#include "../game247/startup_paths.hpp"
#undef ali247_startup_paths
#include "startup_paths.hpp"
#undef stat
extern "C" void orbis_log(const char*,...){ }
extern "C" int32_t sceKernelGetAppInfo(int,OrbisAppInfo*){return -1;}
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"ANCHOR248_FAILED line=%d errno=%d\n",__LINE__,errno);return 2;}}while(0)
int main(int argc,char**argv){
    CHECK(argc==3);fs::path root=fs::absolute(argv[1]);CHECK(!fs::exists(root));fs::create_directories(root);
    fs::path game=root/"instance/game";fs::create_directories(game/"saves");std::ofstream(game/"saves/canary.txt")<<"save-must-remain";
    // Select the fixture volume so /absolute/path has ordinary Windows CRT
    // rooted-path semantics. No target path policy is replaced or relaxed.
    std::string nativeRoot=game.generic_string();CHECK(nativeRoot.size()>3&&nativeRoot[1]==':');
    CHECK(_chdrive((nativeRoot[0]>='a'?nativeRoot[0]-'a':nativeRoot[0]-'A')+1)==0);
    std::string directory=nativeRoot.substr(2);
    CHECK(old247_startup_paths(directory.c_str())==ENOSYS);CHECK(chdirCalls==1);CHECK(cwdCalls==0);
    chdirFixtureSucceeds=true;CHECK(old247_startup_paths(directory.c_str())==ENOSYS);CHECK(chdirCalls==2&&cwdCalls==1);
    chdirCalls=cwdCalls=0;
    CHECK(ali248_startup_paths(directory.c_str())==0);CHECK(chdirCalls==0&&cwdCalls==0);
    char buf[1024];const char*p=orbis::anchorPath("logs/latest.log",buf,sizeof(buf));
    CHECK(p&&std::string(p)==directory+"/logs/latest.log");std::ofstream(p)<<"relative-log-fixture";CHECK(fs::file_size(game/"logs/latest.log")==20);
    CHECK(ali248_startup_paths(directory.c_str())==0);
    CHECK(orbis::anchorPath(directory.c_str(),buf,sizeof(buf))==directory.c_str());
    CHECK(fs::file_size(game/"saves/canary.txt")==16);CHECK(raw_lstat_calls==0);
    CHECK(ali248_startup_paths(nullptr)==EINVAL);CHECK(ali248_startup_paths("")==EINVAL);
    injected_entry=directory+"/logs";injected_type=DT_LNK;CHECK(ali248_startup_paths(directory.c_str())==ELOOP);
    injected_type=0;CHECK(ali248_startup_paths(directory.c_str())==ENOTSUP);injected_entry.clear();
    fs::path other=root/"other-game";fs::create_directories(other);
    CHECK(ali248_startup_paths(other.generic_string().substr(2).c_str())==EBUSY);
    CHECK(fs::file_size(game/"saves/canary.txt")==16);CHECK(chdirCalls==0&&cwdCalls==0);
    printf("ANCHOR248_REFERENCE_PASSED checks=%u original247UnsupportedCwdReproduced=true actualUpstreamAnchorExecuted=true OSWorkingDirectoryFabricated=false relativeLogWritten=true saveCanaryPreserved=true lateAnchorRejected=true\n",checks);return 0;
}
