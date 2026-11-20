/* AliLauncher by AliHashemYT. Run the production store against a new host directory. */
#include "store.h"
#include <cassert>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>

int lc_seed_comparison253(LcStore*);
namespace fs = std::filesystem;

int main(int argc,char** argv) {
    assert(argc==2);
    fs::path root(argv[1]);
    assert(!fs::exists(root));
    LcStore store{};
    auto dir=root.generic_string();
    assert(lc_init(&store,dir.c_str())==0);
    LcInstance existing{};
    assert(lc_create(&store,"Existing world","vanilla",2048,&existing)==0);
    auto saves=root/"instances"/existing.id/"game"/"saves";
    std::ofstream(saves/"preserve.txt")<<"sentinel";
    assert(lc_seed_comparison253(&store)==0 && store.count==3);
    for(const char* id:{"i-c1-1201","i-c2-1201"}) {
        auto base=root/"instances"/id;
        assert(fs::exists(base/"runtime-comparison253.ini"));
        assert(fs::is_empty(base/"game"/"saves"));
        bool found=false;
        for(int i=0;i<store.count;i++) {
            auto row=store.items[i];
            if(strcmp(row.id,id)) continue;
            assert(!strcmp(row.minecraft,"1.20.1") && !strcmp(row.loader,"vanilla"));
            assert(row.heap==1536 && lc_launch_supported(&row)==0);
            assert(!strcmp(row.gameMode,"auto"));
            found=true;
        }
        assert(found);
    }
    assert(lc_init(&store,dir.c_str())==0 && lc_seed_comparison253(&store)==0 && store.count==3);
    std::string saved;
    std::ifstream(saves/"preserve.txt")>>saved;
    assert(saved=="sentinel");
    return 0;
}
