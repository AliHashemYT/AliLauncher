// AliLauncher by AliHashemYT. Isolated regular-file PC fixture, never user data.
#include <filesystem>
#include <fstream>
#include <string>
#include <stdio.h>
#include <stdlib.h>
#include <io.h>
#define lstat stat
#define fsync _commit
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0 // Windows fixture limitation; target retains real flag.
#endif
#ifndef S_ISLNK
#define S_ISLNK(x) 0 // Does not claim a Windows symlink-security test.
#endif
#include "transaction.cpp"
namespace fs=std::filesystem;
static int checks;static std::string root;
static void check(bool ok){++checks;if(!ok){fprintf(stderr,"TRANSACTION_REFERENCE_FAILED %d\n",checks);exit(2);}}
static void write(const fs::path&p,const std::string&s){fs::create_directories(p.parent_path());std::ofstream f(p,std::ios::binary|std::ios::trunc);f<<s;f.close();check(bool(f));}
static void prepare(const std::string&base,const std::string&name,const std::string&version="26.3"){
    root=base+"/"+name;launch_root=root.c_str();fs::create_directories(root+"/instances/i-test123/game/saves");
    write(root+"/instances/i-test123/instance.ini","id=i-test123\nminecraft="+version+"\nloader=vanilla\n");
    write(root+"/instances/i-test123/port263-instance.ini","schema=1\nminecraft=26.3\nnativeJava=25\nfreshProfile=true\n");
    write(root+"/selected.ini","id=i-test123\n");write(root+"/active.lock","id=i-test123\n");write(root+"/launch.ticket","id=i-test123\n");
    write(root+"/instances/i-test123/game/saves/canary.txt","fixture-save-must-remain\n");
}
int main(int argc,char**argv){
    check(argc==2);std::string base=argv[1];check(!fs::exists(base));fs::create_directories(base);
    prepare(base,"old-version","1.20.1");check(ali263_select_transaction()==ENOTSUP);check(ali263_finish_transaction(5)==EINVAL);check(fs::exists(root+"/active.lock")&&fs::exists(root+"/launch.ticket"));
    prepare(base,"mismatch");write(root+"/selected.ini","id=i-other\n");check(ali263_select_transaction()==EACCES);check(fs::exists(root+"/active.lock"));
    prepare(base,"duplicate");write(root+"/instances/i-test123/instance.ini","id=i-test123\nid=i-test123\nminecraft=26.3\nloader=vanilla\n");check(ali263_select_transaction()==ENOTSUP);
    prepare(base,"old-marker");write(root+"/instances/i-test123/port263-instance.ini","schema=1\nminecraft=26.3\nnativeJava=25\nfreshProfile=false\n");check(ali263_select_transaction()==EACCES);check(fs::exists(root+"/launch.ticket"));
    prepare(base,"traversal");write(root+"/launch.ticket","id=i-../outside\n");check(ali263_select_transaction()==EINVAL);
    prepare(base,"normal");check(ali263_select_transaction()==0);check(!fs::exists(root+"/launch.ticket")&&fs::exists(root+"/active.lock"));check(std::string(ali263_game_directory())==root+"/instances/i-test123/game");check(ali263_finish_transaction(0)==0);check(!fs::exists(root+"/active.lock"));check(fs::exists(root+"/instances/i-test123/game/saves/canary.txt"));check(ali263_finish_transaction(0)==EINVAL);
    prepare(base,"changed-owner");check(ali263_select_transaction()==0);write(root+"/active.lock","id=i-other\n");check(ali263_finish_transaction(0)==EACCES);check(fs::exists(root+"/active.lock"));
    printf("TRANSACTION_REFERENCE_PASSED checks=%d hostRegularFilesOnly=true\n",checks);return 0;
}
