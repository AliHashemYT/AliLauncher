/* AliLauncher by AliHashemYT. Execute the ACTUAL SaveData transaction code
 * against injected mount calls and real regular files on PC. No PS4, real
 * credentials, encryption or no-follow security claim is made by this test. */
#define ALI_SCOPED_STORAGE_HOST_TEST 1
#include "platform_session.cpp"
#include <cassert>
#include <fstream>
#include <sstream>
static std::string fixtureRoot;static int mountCount,unmountCount,failedMount;
const char*ali_storage_host_root(){return fixtureRoot.c_str();}
int sceSysmoduleLoadModuleInternal(int){return 0;}
int sceSaveDataInitialize3(int){return 0;}
int sceUserServiceGetInitialUser(int32_t*u){*u=7;return 0;}
int sceSaveDataMount2(OrbisSaveDataMount2*q,OrbisSaveDataMountResult*r){
 assert(q->userId==7&&!strcmp(q->dirName->data,"ORBISACCOUNT1"));++mountCount;if(failedMount)return failedMount;strcpy(r->mountPathName,"/savedata0");return 0;
}
int sceSaveDataUmount(OrbisSaveDataMountPoint*p){assert(!strcmp(p->data,"/savedata0"));++unmountCount;return 0;}
int lc_atomic(const char*,const char*){return EACCES;}
static void file(const std::string&p,const char*s){std::ofstream f(p,std::ios::binary);f<<s;assert(f.good());}
static std::string contents(const std::string&p){std::ifstream f(p,std::ios::binary);std::stringstream s;s<<f.rdbuf();return s.str();}
int main(int argc,char**argv){
 assert(argc==2);fixtureRoot=argv[1];std::string own,prism,upper;
 assert(ali_account_client_slot("00000000-0000-0000-0000-000000000000",own));
 assert(ali_account_client_slot("c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb",prism));
 assert(ali_account_client_slot("C36A9FB6-4F2A-41FF-90BD-AE7CC92031EB",upper)&&upper==prism&&prism!=own);
 for(const char*bad:{"","../refresh-session","00000000-0000-0000-0000-000000000000","c36a9fb6/4f2a-41ff-90bd-ae7cc92031eb","c36a9fb6-4f2a-41ff-90bd-ae7cc92031eg"}){std::string slot;assert(!ali_account_client_slot(bad,slot)&&slot.empty());int n=mountCount;assert(orbiscraft_platform_session_forget_client(bad)==EINVAL&&mountCount==n);}
 file(fixtureRoot+"/refresh-session","LEGACY-OWN-SENTINEL");file(fixtureRoot+own,"OWN-SCOPED-SENTINEL");
 std::vector<unsigned char>bytes;assert(transaction(0,bytes,&prism)==0);assert(mountCount==unmountCount);
 assert(transaction(1,bytes,&prism)==0&&bytes.empty());
 bytes={'S','Y','N','T','H','E','T','I','C'};assert(transaction(2,bytes,&prism)==0);assert(contents(fixtureRoot+prism)=="SYNTHETIC");
 std::vector<unsigned char>read;assert(transaction(1,read,&prism)==0&&read==bytes);erase(read);
 bytes={'R','O','T','A','T','E','D'};assert(transaction(2,bytes,&prism)==0);assert(contents(fixtureRoot+prism)=="ROTATED");
 failedMount=60;assert(transaction(2,bytes,&prism)==60);failedMount=0;assert(contents(fixtureRoot+prism)=="ROTATED");
 assert(contents(fixtureRoot+"/refresh-session")=="LEGACY-OWN-SENTINEL"&&contents(fixtureRoot+own)=="OWN-SCOPED-SENTINEL");
 assert(orbiscraft_platform_session_forget_client("c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb")==0);
 assert(contents(fixtureRoot+prism).empty()&&contents(fixtureRoot+"/refresh-session")=="LEGACY-OWN-SENTINEL"&&contents(fixtureRoot+own)=="OWN-SCOPED-SENTINEL");
 assert(transaction(2,bytes,&prism)==ECANCELED&&contents(fixtureRoot+prism).empty()); // stale worker cannot recreate it
 signedOutClients.clear(); // model a NEW process, not a production reset API
 assert(transaction(2,bytes,&prism)==0);std::vector<unsigned char>huge(65537);assert(transaction(2,huge,&prism)==EINVAL&&contents(fixtureRoot+prism)=="ROTATED");
 assert(transaction(99,bytes,&prism)==EINVAL);
 puts("SCOPED_NATIVE_STORAGE_PC_PASS actualTransactions=true clientIsolation=true legacySlotPreserved=true restartRead=true rotation=true invalidPathNoMount=true failedMountPreserves=true scopedSignout=true encryptedSaveDataOnPs4NotProven=true");
}
