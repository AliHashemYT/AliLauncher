// AliLauncher — created and maintained by AliHashemYT. Private-personal recovery.
#include "ui.h"
#include "platform_session.h"
#include "nofollow.h"
#include <sys/stat.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <map>
#include <set>
#include <sstream>
#include <cctype>
extern "C" void orbiscraft_handoff_clear();
#ifdef ALILAUNCHER_PRIVATE_PERSONAL_HOST_REFERENCE
extern const char* alilauncher_private_personal_reference_path();
#endif
static const char* personalPath(){
#ifdef ALILAUNCHER_PRIVATE_PERSONAL_HOST_REFERENCE
 return alilauncher_private_personal_reference_path();
#else
 return "/app0/launcher/private-personal.ini";
#endif
}
static bool guid(std::string s){if(s.size()!=36)return false;for(size_t n=0;n<s.size();n++){if(n==8||n==13||n==18||n==23){if(s[n]!='-')return false;}else if(!std::isxdigit((unsigned char)s[n]))return false;}return s!="00000000-0000-0000-0000-000000000000";}
static std::string lower(std::string s){for(char&c:s)c=(char)std::tolower((unsigned char)c);return s;}
// 0 absent, 1 valid private capability, negative invalid/unreadable. A bad
// capability also blocks credential mutations rather than risking saved data.
static int personalState(LcUi* ui){
 struct stat st={};if(lstat(personalPath(),&st))return errno==ENOENT?0:-errno;
 if(!S_ISREG(st.st_mode)||st.st_size<1||st.st_size>2048)return -EINVAL;
 FILE*f=fopen(personalPath(),"rb");if(!f)return -errno;std::string text;char bytes[2049];size_t n=fread(bytes,1,sizeof(bytes),f);int bad=ferror(f);fclose(f);
 if(bad||n!=(size_t)st.st_size||n>2048)return -EIO;
 for(size_t i=0;i<n;i++)if((bytes[i]<32&&bytes[i]!='\r'&&bytes[i]!='\n')||(unsigned char)bytes[i]>126)return -EINVAL;
 text.assign(bytes,n);std::map<std::string,std::string> v;std::string line;std::istringstream in(text);
 const std::set<std::string> keys={"mode","nonDistributable","memoryOnly","storage","explicitlySelected","publicClientId","applicationName","privateDevelopment","provider","thirdPartyClientId","thirdPartyApplicationName","allowedClientId"};
 while(std::getline(in,line)){if(!line.empty()&&line.back()=='\r')line.pop_back();if(line.empty()||line[0]=='#')continue;size_t p=line.find('=');if(p==std::string::npos||p<1)return -EINVAL;auto key=line.substr(0,p);if(!keys.count(key)||v.count(key))return -EINVAL;v[key]=line.substr(p+1);}
 if(v.size()!=keys.size()||v["mode"]!="private-personal"||v["nonDistributable"]!="true"||v["memoryOnly"]!="false"||v["storage"]!="client-scoped-savedata"||v["explicitlySelected"]!="true"||v["privateDevelopment"]!="true"||v["provider"]!="override")return -EINVAL;
 if(!guid(v["publicClientId"])||!guid(v["thirdPartyClientId"])||!guid(v["allowedClientId"])||lower(v["thirdPartyClientId"])!=lower(v["allowedClientId"])||lower(v["publicClientId"])==lower(v["thirdPartyClientId"]))return -EINVAL;
 for(const char*name:{"applicationName","thirdPartyApplicationName"}){const auto&s=v[name];if(s.empty()||s.size()>96||s.front()==' '||s.back()==' ')return -EINVAL;}
 if(ui){ui->accountId=lower(v["publicClientId"]);ui->accountName=v["applicationName"];ui->overrideId=lower(v["thirdPartyClientId"]);ui->overrideName=v["thirdPartyApplicationName"];ui->privateDevelopment=true;ui->useOverride=true;ui->rememberAccount=true;}
 return 1;
}
static bool value(const std::string&s){if(s.size()>96)return false;for(unsigned char c:s)if(c<32||c=='='||c=='\x7f')return false;return true;}
static void readAccount(LcUi&u,const std::string&path){u.rememberAccount=orbiscraft_platform_session_enabled();struct stat st;if(lstat(path.c_str(),&st)||!S_ISREG(st.st_mode)||st.st_size>2048)return;FILE*f=fopen(path.c_str(),"rb");if(!f)return;char line[256];while(fgets(line,sizeof(line),f)){char*v=strchr(line,'=');if(!v)continue;*v++=0;v[strcspn(v,"\r\n")]=0;if(!strcmp(line,"publicClientId"))u.accountId=v;if(!strcmp(line,"applicationName"))u.accountName=v;if(!strcmp(line,"thirdPartyClientId"))u.overrideId=v;if(!strcmp(line,"thirdPartyApplicationName"))u.overrideName=v;if(!strcmp(line,"privateDevelopment"))u.privateDevelopment=!strcmp(v,"true");if(!strcmp(line,"provider"))u.useOverride=!strcmp(v,"override");}fclose(f);}
void lc_account_load(LcUi&u,const LcStore&s){
 int personal=personalState(&u);if(personal){if(personal<0)u.message="Private personal package configuration is invalid. Saved accounts are unchanged.";return;}
 u.rememberAccount=orbiscraft_platform_session_enabled();
 readAccount(u,std::string(s.root)+"/account-public.ini");
 // Known disabled registration is a deny-list entry, never a login default.
 if(u.accountId.empty()||u.useOverride||u.accountId=="c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb"){
  u.accountId.clear();u.accountName="AliLauncher";u.overrideId.clear();u.overrideName.clear();u.privateDevelopment=false;u.useOverride=false;
  readAccount(u,"/app0/launcher/account-default.ini");
 }
}
int lc_account_save(LcUi&u,const LcStore&s){if(personalState(nullptr))return EROFS;if(!value(u.accountId)||!value(u.accountName)||!value(u.overrideId)||!value(u.overrideName))return EINVAL;std::string body="publicClientId="+u.accountId+"\napplicationName="+u.accountName+"\nprivateDevelopment="+(u.privateDevelopment?"true":"false")+"\nprovider="+(u.useOverride?"override":"own")+"\nthirdPartyClientId="+u.overrideId+"\nthirdPartyApplicationName="+u.overrideName+"\n";return lc_atomic((std::string(s.root)+"/account-public.ini").c_str(),body.c_str());}
int lc_account_signout(const LcStore&s){LcUi privateUi;int personal=personalState(&privateUi);if(personal){if(personal<0)return EINVAL;int code=orbiscraft_platform_session_forget_client(privateUi.overrideId.c_str());if(!code)orbiscraft_handoff_clear();return code;}int code=orbiscraft_platform_session_forget();for(const char*suffix:{"",".previous",".pending"}){auto p=std::string(s.root)+"/account.vault"+suffix;struct stat st;if(lstat(p.c_str(),&st)){if(errno!=ENOENT&&!code)code=errno;continue;}if(!S_ISREG(st.st_mode)){code=EINVAL;continue;}if(unlink(p.c_str())&&!code)code=errno;}return code;}

int lc_account_storage(const LcStore&s,bool remember){if(personalState(nullptr))return EACCES;return orbiscraft_platform_session_preference(remember);}
