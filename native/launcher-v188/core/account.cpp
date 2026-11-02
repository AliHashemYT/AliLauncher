#include "ui.h"
#include "nofollow.h"
#include <sys/stat.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
static bool value(const std::string&s){if(s.size()>96)return false;for(unsigned char c:s)if(c<32||c=='='||c=='\x7f')return false;return true;}
void lc_account_load(LcUi&u,const LcStore&s){FILE*pref=fopen((std::string(s.root)+"/account-storage.ini").c_str(),"rb");if(pref){char storage[64]={};if(fgets(storage,sizeof(storage),pref))u.rememberAccount=!strcmp(storage,"mode=password-vault\n");fclose(pref);}std::string path=std::string(s.root)+"/account-public.ini";struct stat st;if(lstat(path.c_str(),&st)||!S_ISREG(st.st_mode)||st.st_size>2048)return;FILE*f=fopen(path.c_str(),"rb");if(!f)return;char line[256];while(fgets(line,sizeof(line),f)){char*v=strchr(line,'=');if(!v)continue;*v++=0;v[strcspn(v,"\r\n")]=0;if(!strcmp(line,"publicClientId"))u.accountId=v;if(!strcmp(line,"applicationName"))u.accountName=v;if(!strcmp(line,"thirdPartyClientId"))u.overrideId=v;if(!strcmp(line,"thirdPartyApplicationName"))u.overrideName=v;if(!strcmp(line,"privateDevelopment"))u.privateDevelopment=!strcmp(v,"true");if(!strcmp(line,"provider"))u.useOverride=!strcmp(v,"override");}fclose(f);}
int lc_account_save(LcUi&u,const LcStore&s){if(!value(u.accountId)||!value(u.accountName)||!value(u.overrideId)||!value(u.overrideName))return EINVAL;std::string body="publicClientId="+u.accountId+"\napplicationName="+u.accountName+"\nprivateDevelopment="+(u.privateDevelopment?"true":"false")+"\nprovider="+(u.useOverride?"override":"own")+"\nthirdPartyClientId="+u.overrideId+"\nthirdPartyApplicationName="+u.overrideName+"\n";return lc_atomic((std::string(s.root)+"/account-public.ini").c_str(),body.c_str());}
int lc_account_signout(const LcStore&s){int code=lc_account_storage(s,false);for(const char*suffix:{"",".previous",".pending"}){auto p=std::string(s.root)+"/account.vault"+suffix;struct stat st;if(lstat(p.c_str(),&st)){if(errno!=ENOENT&&!code)code=errno;continue;}if(!S_ISREG(st.st_mode)){code=EINVAL;continue;}if(unlink(p.c_str())&&!code)code=errno;}return code;}

int lc_account_storage(const LcStore&s,bool remember){return lc_atomic((std::string(s.root)+"/account-storage.ini").c_str(),remember?"mode=password-vault\n":"mode=memory\n");}
