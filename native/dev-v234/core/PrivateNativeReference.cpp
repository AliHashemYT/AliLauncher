/* AliLauncher by AliHashemYT. Execute the REAL native account adapter with
 * injected SaveData/handoff providers. No PS4 or real account files are used. */
#include "ui.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <string>
#include <fstream>
#include <sstream>
#include <cerrno>
static std::string capability;
static int platformReads,platformWrites,platformForgets,clientForgets,handoffClears,atomicWrites;
const char*alilauncher_private_personal_reference_path(){return capability.c_str();}
extern "C" bool orbiscraft_platform_session_enabled(){++platformReads;return true;}
extern "C" int orbiscraft_platform_session_preference(bool){++platformWrites;return 0;}
extern "C" int orbiscraft_platform_session_forget(){++platformForgets;return 0;}
extern "C" int orbiscraft_platform_session_forget_client(const char*client){assert(std::string(client)=="c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb");++clientForgets;return 0;}
extern "C" void orbiscraft_handoff_clear(){++handoffClears;}
int lc_atomic(const char*,const char*){++atomicWrites;return 0;}
static std::string read(const std::string&p){std::ifstream f(p,std::ios::binary);std::stringstream s;s<<f.rdbuf();return s.str();}
static void write(const std::string&p,const std::string&v){std::ofstream f(p,std::ios::binary|std::ios::trunc);f<<v;assert(f.good());}
int main(int argc,char**argv){
 assert(argc==3);std::string root=argv[1];capability=root+"/private-personal.ini";std::string good=read(argv[2]);assert(!good.empty());
 LcStore store={};snprintf(store.root,sizeof(store.root),"%s",root.c_str());
 std::string publicFile=root+"/account-public.ini",vault=root+"/account.vault";
 write(publicFile,"permanent-settings-sentinel");write(vault,"encrypted-vault-fixture-sentinel");write(capability,good);
 LcUi ui;lc_account_load(ui,store);assert(ui.useOverride&&ui.privateDevelopment&&ui.rememberAccount);
 assert(ui.accountId=="00000000-0000-0000-0000-000000000000"&&ui.overrideId=="c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb"&&ui.overrideName=="Prism Launcher");
 assert(platformReads==0&&platformWrites==0&&platformForgets==0&&atomicWrites==0);
 assert(lc_account_save(ui,store)==EROFS);assert(lc_account_storage(store,true)==EACCES);assert(lc_account_signout(store)==0);
 assert(platformReads==0&&platformWrites==0&&platformForgets==0&&atomicWrites==0&&handoffClears==1&&clientForgets==1);
 assert(read(publicFile)=="permanent-settings-sentinel"&&read(vault)=="encrypted-vault-fixture-sentinel");
 write(capability,good+"memoryOnly=true\n");LcUi bad;lc_account_load(bad,store);assert(!bad.useOverride&&!bad.message.empty());
 assert(lc_account_save(bad,store)==EROFS&&lc_account_storage(store,false)==EACCES&&lc_account_signout(store)==EINVAL);
 assert(platformReads==0&&platformWrites==0&&platformForgets==0&&atomicWrites==0&&handoffClears==1&&clientForgets==1);
 assert(read(publicFile)=="permanent-settings-sentinel"&&read(vault)=="encrypted-vault-fixture-sentinel");
 assert(std::remove(capability.c_str())==0);write(publicFile,"publicClientId=00000000-0000-0000-0000-000000000000\napplicationName=AliLauncher\nprovider=own\n");
 LcUi own;lc_account_load(own,store);assert(!own.useOverride&&own.accountId=="00000000-0000-0000-0000-000000000000"&&platformReads>0);
 assert(lc_account_save(own,store)==0&&atomicWrites==1);assert(lc_account_storage(store,true)==0&&platformWrites==1);
 puts("PRIVATE_NATIVE_PC_PASS actualAccountAdapter=true privateNoGlobalSaveData=true privateNoGlobalConfigWrites=true privateSignoutOnlyForgetsSelectedClient=true malformedFailsClosed=true productionPathRetained=true physicalPs4=false");
}
