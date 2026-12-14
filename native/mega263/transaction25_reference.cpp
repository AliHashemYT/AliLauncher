/* AliLauncher by AliHashemYT. Execute the production Orbis no-follow helper
 * with typed directory-entry responses on Windows. No physical PS4 claim. */
#include <filesystem>
#include <fstream>
#include <vector>
#include <string>
#include <sys/stat.h>
#include <io.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define fsync _commit
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0 // Host regular-file fixture only, never a target flag.
#endif
#ifndef S_ISLNK
#define S_ISLNK(x) (((x)&0170000)==0120000)
#define S_IFLNK 0120000
#endif
#define DT_REG 8
#define DT_DIR 4
#define DT_LNK 10
namespace fs=std::filesystem;
static unsigned raw_lstat_calls,raw_stat_calls;
static std::string injected_entry;static unsigned injected_type;
static int stat_real(const char*p,struct stat*s){++raw_stat_calls;return stat(p,s);}
static int lstat(const char*,struct stat*){++raw_lstat_calls;errno=ENOTSUP;return -1;}
struct TestEntry{unsigned char d_type;char d_name[256];};
struct TestDirectory{std::vector<TestEntry> rows;size_t next=0;};
static TestDirectory* directory_open(const char*path){
    std::error_code error;fs::directory_iterator iterator(path,error);if(error){errno=ENOENT;return nullptr;}
    auto*d=new TestDirectory;
    for(const auto&e:iterator){TestEntry row={};auto status=e.symlink_status(error);if(error){delete d;errno=EIO;return nullptr;}
        std::string name=e.path().filename().string();if(name.size()>255){delete d;errno=ENAMETOOLONG;return nullptr;}
        strcpy(row.d_name,name.c_str());row.d_type=fs::is_symlink(status)?DT_LNK:fs::is_directory(status)?DT_DIR:fs::is_regular_file(status)?DT_REG:0;
        if(e.path().generic_string()==injected_entry)row.d_type=(unsigned char)injected_type;
        d->rows.push_back(row);
    }return d;
}
static TestEntry* directory_read(TestDirectory*d){return d->next==d->rows.size()?nullptr:&d->rows[d->next++];}
static int directory_close(TestDirectory*d){delete d;return 0;}
#define DIR TestDirectory
#define dirent TestEntry
#define opendir directory_open
#define readdir directory_read
#define closedir directory_close
#define stat(p,s) stat_real(p,s)
#define LC_DIRENT_REFERENCE 1
#include "transaction25.cpp"
#undef stat
static int checks;static std::string root;
static void check(bool ok){++checks;if(!ok){fprintf(stderr,"TRANSACTION25_REFERENCE_FAILED check=%d errno=%d\n",checks,errno);exit(2);}}
static void write(const fs::path&p,const std::string&s){fs::create_directories(p.parent_path());std::ofstream f(p,std::ios::binary|std::ios::trunc);f<<s;f.close();check(bool(f));}
static void prepare(const std::string&base,const std::string&name,const std::string&version="26.4",const std::string&marker="26.4"){
    root=base+"/"+name;launch_root=root.c_str();fs::create_directories(root+"/instances/i-test123/game/saves");
    injected_entry.clear();injected_type=0;
    write(root+"/instances/i-test123/instance.ini","id=i-test123\nminecraft="+version+"\nloader=vanilla\n");
    write(root+"/instances/i-test123/port25-instance.ini","schema=1\nminecraft="+marker+"\nnativeJava=25\nfreshProfile=true\n");
    write(root+"/selected.ini","id=i-test123\n");write(root+"/active.lock","id=i-test123\n");write(root+"/launch.ticket","id=i-test123\n");
    write(root+"/instances/i-test123/game/saves/canary.txt","fixture-save-must-remain\n");
}
int main(int argc,char**argv){
    check(argc==2);std::string base=fs::path(argv[1]).generic_string();check(!fs::exists(base));fs::create_directories(base);
    prepare(base,"normal");check(ali263_select_transaction()==0);check(ali263_transaction_phase()==11);check(!strcmp(ali25_selected_version(),"26.4"));check(!fs::exists(root+"/launch.ticket"));check(ali263_finish_transaction(0)==0);check(!fs::exists(root+"/active.lock"));
    check(fs::exists(root+"/instances/i-test123/game/saves/canary.txt"));check(raw_lstat_calls==0&&raw_stat_calls==3);
    prepare(base,"future","26.5.1","26.5.1");check(ali263_select_transaction()==0);check(!strcmp(ali25_selected_version(),"26.5.1"));check(ali263_finish_transaction(0)==0);
    prepare(base,"version-changed","1.20.1","26.4");check(ali263_select_transaction()==EACCES);check(ali263_transaction_phase()==8);check(!*ali25_selected_version());check(ali263_finish_transaction(22)==EINVAL);check(fs::exists(root+"/launch.ticket")&&fs::exists(root+"/active.lock"));
    prepare(base,"is-263","26.3","26.4");check(ali263_select_transaction()==EACCES);
    prepare(base,"no-marker");fs::remove(root+"/instances/i-test123/port25-instance.ini");check(ali263_select_transaction()==ENOENT);check(ali263_transaction_phase()==8);
    prepare(base,"old-marker-only");fs::remove(root+"/instances/i-test123/port25-instance.ini");write(root+"/instances/i-test123/port263-instance.ini","schema=1\nminecraft=26.4\nnativeJava=25\nfreshProfile=true\n");check(ali263_select_transaction()==ENOENT);
    for(const char*bad:{"../26.4","26.4/x","a26","26..4","","26.4 x","999999999999999999999999999999999"}){prepare(base,std::string("bad-")+std::to_string(checks),bad,bad);check(ali263_select_transaction()==ENOTSUP);check(ali263_transaction_phase()==7);check(!*ali25_selected_version());}
    prepare(base,"changed-selection");write(root+"/selected.ini","id=i-other\n");check(ali263_select_transaction()==EACCES);check(ali263_transaction_phase()==4);
    prepare(base,"duplicate");write(root+"/instances/i-test123/instance.ini","id=i-test123\nminecraft=26.4\nminecraft=26.4\nloader=vanilla\n");check(ali263_select_transaction()==ENOTSUP);
    prepare(base,"fabric");write(root+"/instances/i-test123/instance.ini","id=i-test123\nminecraft=26.4\nloader=fabric\n");check(ali263_select_transaction()==ENOTSUP);
    prepare(base,"marker");write(root+"/instances/i-test123/port25-instance.ini","schema=1\nminecraft=26.4\nnativeJava=25\nfreshProfile=false\n");check(ali263_select_transaction()==EACCES);check(ali263_transaction_phase()==8);
    for(const auto&relative:std::vector<std::string>{"instances","instances/i-test123","instances/i-test123/game"}){
        prepare(base,"link-"+std::to_string(checks));injected_entry=root+"/"+relative;injected_type=DT_LNK;check(ali263_select_transaction()==ELOOP);check(fs::exists(root+"/launch.ticket"));check(ali263_finish_transaction(0)==EINVAL);
        prepare(base,"unknown-"+std::to_string(checks));injected_entry=root+"/"+relative;injected_type=0;check(ali263_select_transaction()==ENOTSUP);check(fs::exists(root+"/active.lock"));
    }
    prepare(base,"changed-lock");check(ali263_select_transaction()==0);write(root+"/active.lock","id=i-other\n");check(ali263_finish_transaction(0)==EACCES);check(fs::exists(root+"/active.lock"));
    check(raw_lstat_calls==0);
    printf("TRANSACTION25_REFERENCE_PASSED checks=%d rawLstatCalls=0 realNoFollowHelper=true hostOnly=true\n",checks);return 0;
}
