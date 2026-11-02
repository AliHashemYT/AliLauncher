// AliLauncher — created and maintained by AliHashemYT. Dev2.32 registration defaults.
#include "ui.h"
#include "platform_session.h"
#include "nofollow.h"
#include <sys/stat.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
static bool value(const std::string&s){if(s.size()>96)return false;for(unsigned char c:s)if(c<32||c=='='||c=='\x7f')return false;return true;}
static void readAccount(LcUi&u,const std::string&path){u.rememberAccount=orbiscraft_platform_session_enabled();struct stat st;if(lstat(path.c_str(),&st)||!S_ISREG(st.st_mode)||st.st_size>2048)return;FILE*f=fopen(path.c_str(),"rb");if(!f)return;char line[256];while(fgets(line,sizeof(line),f)){char*v=strchr(line,'=');if(!v)continue;*v++=0;v[strcspn(v,"\r\n")]=0;if(!strcmp(line,"publicClientId"))u.accountId=v;if(!strcmp(line,"applicationName"))u.accountName=v;if(!strcmp(line,"thirdPartyClientId"))u.overrideId=v;if(!strcmp(line,"thirdPartyApplicationName"))u.overrideName=v;if(!strcmp(line,"privateDevelopment"))u.privateDevelopment=!strcmp(v,"true");if(!strcmp(line,"provider"))u.useOverride=!strcmp(v,"override");}fclose(f);}
void lc_account_load(LcUi&u,const LcStore&s){
 u.rememberAccount=orbiscraft_platform_session_enabled();
 readAccount(u,std::string(s.root)+"/account-public.ini");
 // Known disabled registration is a deny-list entry, never a login default.
 if(u.accountId.empty()||u.useOverride||u.accountId=="c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb"){
  u.accountId.clear();u.accountName="AliLauncher";u.overrideId.clear();u.overrideName.clear();u.privateDevelopment=false;u.useOverride=false;
  readAccount(u,"/app0/launcher/account-default.ini");
 }
}
int lc_account_save(LcUi&u,const LcStore&s){if(!value(u.accountId)||!value(u.accountName)||!value(u.overrideId)||!value(u.overrideName))return EINVAL;std::string body="publicClientId="+u.accountId+"\napplicationName="+u.accountName+"\nprivateDevelopment="+(u.privateDevelopment?"true":"false")+"\nprovider="+(u.useOverride?"override":"own")+"\nthirdPartyClientId="+u.overrideId+"\nthirdPartyApplicationName="+u.overrideName+"\n";return lc_atomic((std::string(s.root)+"/account-public.ini").c_str(),body.c_str());}
int lc_account_signout(const LcStore&s){int code=orbiscraft_platform_session_forget();for(const char*suffix:{"",".previous",".pending"}){auto p=std::string(s.root)+"/account.vault"+suffix;struct stat st;if(lstat(p.c_str(),&st)){if(errno!=ENOENT&&!code)code=errno;continue;}if(!S_ISREG(st.st_mode)){code=EINVAL;continue;}if(unlink(p.c_str())&&!code)code=errno;}return code;}

int lc_account_storage(const LcStore&s,bool remember){return orbiscraft_platform_session_preference(remember);}
