// AliLauncher, created and maintained by AliHashemYT.
// 2.71, part of store.cpp: which Minecraft versions may start here, games of the generic Java 17 route, and what is
// known about the Sodium and controller mods the launcher looks after. Every file is read with a limit and must look
// exactly as agreed; anything else counts as "not there". Nothing in this file changes or removes a world, save or mod.
static const char*game25Versions="/data/ps4java/port25/content/versions";
static const char*generic17Files="/data/ps4java/launcher/v1/shared/generic17";
static bool lc_text(const std::string&path,size_t limit,std::string&body){ // a whole small text file, or false
 body.clear();if(!plain(path,false))return false;FILE*f=fopen(path.c_str(),"rb");if(!f)return false;
 std::vector<char>data(limit+1);const size_t n=fread(data.data(),1,data.size(),f);const bool ok=!ferror(f)&&n<=limit&&!memchr(data.data(),0,n);fclose(f);if(ok)body.assign(data.data(),n);return ok;
}
static bool lc_hex(const std::string&s,size_t n){if(s.size()!=n)return false;for(char c:s)if(!(c>='0'&&c<='9')&&!(c>='a'&&c<='f'))return false;return true;}
static std::vector<std::string> lc_lines(const std::string&body){std::vector<std::string>r;size_t at=0;while(at<body.size()){size_t end=body.find('\n',at);if(end==std::string::npos)end=body.size();std::string line=body.substr(at,end-at);if(!line.empty()&&line.back()=='\r')line.pop_back();r.push_back(line);at=end+1;}return r;}

/* ---- Versions of the Java 25 route (game25.bin) ---- */
// The id of the package's contract: an admission made for another package does not count.
extern "C" int lc_game25_contract(char out[65]){
 out[0]=0;std::string body;if(!lc_text("/app0/game25/contract.ini",80,body))return 0;const auto lines=lc_lines(body);
 if(lines.size()!=1||!lc_hex(lines[0],64))return 0;snprintf(out,65,"%s",lines[0].c_str());return 1;
}
// 1: admitted, 2: checked and refused (reason is filled), 0: not checked for this package, or the file is damaged.
static int lc_game25_admission(const char*version,std::string&reason){
 reason.clear();char contract[65];if(!version||!lc_game25_value(version)||!lc_game25_contract(contract))return 0;
 std::string body;if(!lc_text(std::string(game25Versions)+"/"+version+"/game25-admission.ini",512,body))return 0;const auto lines=lc_lines(body);if(lines.size()!=6)return 0;
 static const char*const keys[]={"schema=","version=","metadataSha1=","contractId=","verdict=","reason="};std::string value[6];
 for(int n=0;n<6;n++){if(lines[n].rfind(keys[n],0)!=0)return 0;value[n]=lines[n].substr(strlen(keys[n]));}
 if(value[0]!="1"||value[1]!=version||!lc_hex(value[2],40)||value[3]!=contract||value[5].size()>120)return 0;
 for(unsigned char c:value[5])if(c<32||c>126)return 0;
 if(value[4]=="same")return 1;if(value[4]!="no")return 0;reason=value[5];return 2;
}
extern "C" int lc_game25_allowed(const char*version){
 if(!version||!lc_game25_value(version))return 0;std::string reason;return lc_game25_listed(version)||lc_game25_admission(version,reason)==1;
}
static bool lc_release_number(const char*v,int out[4]){ // "26.4.1" only: no letters, so never a snapshot
 for(int n=0;n<4;n++)out[n]=0;for(int n=0;n<4;n++){if(!isdigit((unsigned char)*v))return false;char*end;const long k=strtol(v,&end,10);if(k>99999)return false;out[n]=int(k);if(!*end)return true;if(*end!='.')return false;v=end+1;}return false;
}
// The newest admitted release that is newer than everything in the package, for the New Game page.
extern "C" int lc_game25_newest(char out[33]){
 out[0]=0;int best[4]={},now[4];std::string body;if(!lc_text("/app0/game25/versions.ini",1024,body))return 0;
 for(const auto&line:lc_lines(body))if(lc_release_number(line.c_str(),now)&&std::lexicographical_compare(best,best+4,now,now+4))std::copy(now,now+4,best);
 DIR*d=opendir(game25Versions);if(!d)return 0;struct dirent*x;std::string reason;
 for(int seen=0;seen<2000&&(x=readdir(d));seen++)if(strlen(x->d_name)<33&&lc_game25_value(x->d_name)&&lc_release_number(x->d_name,now)&&std::lexicographical_compare(best,best+4,now,now+4)&&lc_game25_admission(x->d_name,reason)==1){std::copy(now,now+4,best);snprintf(out,33,"%s",x->d_name);}
 closedir(d);return out[0]!=0;
}

/* ---- The generic Java 17 route (game-c2.bin) ---- */
// 1 when the package offers the version there. A line that is not exactly as agreed is skipped.
extern "C" int lc_generic17_listed(const char*version,int*fabric,int*experimental){
 if(fabric)*fabric=0;if(experimental)*experimental=0;if(!version||!lc_game25_value(version)||!strcmp(version,"1.20.1")||!strcmp(version,"1.8.9"))return 0;
 std::string body;if(!lc_text("/app0/runtime/generic17/versions.ini",8192,body))return 0;
 for(const auto&line:lc_lines(body)){
  if(line.empty()||line[0]=='#')continue;std::vector<std::string>part;size_t at=0;for(;;){const size_t end=line.find(' ',at);part.push_back(line.substr(at,end==std::string::npos?end:end-at));if(end==std::string::npos)break;at=end+1;}
  if(part.size()!=5||part[0]!=version||(part[1]!="stable"&&part[1]!="experimental")||!lc_hex(part[2],40)||part[3].empty()||part[3].size()>32||part[3].find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")!=std::string::npos||(part[4]!="fabric"&&part[4]!="vanilla"))continue;
  if(fabric)*fabric=part[4]=="fabric";if(experimental)*experimental=part[1]=="experimental";return 1;
 }return 0;
}
static std::string lc_generic17_body(const char*version){return std::string("schema=1\nminecraft=")+version+"\nnativeJava=17\nfreshProfile=true\n";}
// 0 and the version with a valid port17-instance.ini; ENOENT without one; EPROTO for a damaged one.
extern "C" int lc_generic17_marker(const char*id,char*version,size_t cap){
 if(!id||!ident(id)||!version||cap<33)return EINVAL;version[0]=0;const std::string path=std::string("/data/ps4java/launcher/v1/instances/")+id+"/port17-instance.ini";
 struct stat st={};if(lstat(path.c_str(),&st))return errno==ENOENT?ENOENT:EPROTO;std::string body;if(!lc_text(path,256,body))return EPROTO;
 const auto lines=lc_lines(body);if(lines.size()!=4||lines[1].rfind("minecraft=",0)!=0)return EPROTO;const std::string v=lines[1].substr(10);
 if(v.size()>32||!lc_game25_value(v.c_str())||body!=lc_generic17_body(v.c_str()))return EPROTO;snprintf(version,cap,"%s",v.c_str());return 0;
}
extern "C" int lc_generic17_instance(const LcInstance*i){char v[40];return lc_generic17_marker(i->id,v,sizeof(v))!=ENOENT;}
static bool lc_generic17_installed(const char*version){ // ready.ini is written last, after every file was checked
 const std::string dir=std::string(generic17Files)+"/"+version;std::string body;return lc_text(dir+"/ready.ini",128,body)&&body==std::string("schema=1\nversion=")+version+"\n"&&plain(dir+"/client.jar",false);
}
extern "C" int lc_create_generic17(LcStore*s,const char*name,const char*version,LcInstance*out){
 if(!lc_generic17_listed(version,nullptr,nullptr))return bad(s,ENOTSUP,"This version is not offered by this AliLauncher package");
 std::string stage;int e=newitem(s,name,"vanilla",2048,out,stage);if(e)return bad(s,e,"Cannot create instance");
 snprintf(out->minecraft,sizeof(out->minecraft),"%s",version);strcpy(out->gameMode,"auto");strcpy(out->compatibility,"experimental");
 e=lc_atomic((stage+"/port17-instance.ini").c_str(),lc_generic17_body(version).c_str());
 if(e)return bad(s,e,"Incomplete instance kept in staging");return commit(s,stage,out);
}

/* ---- Every game ---- */
/* Why a game made for one version cannot start, or nullptr when that is not the reason. */
static const char* lc_game25_reason(const LcInstance*i){
 static char text[200];char v[40];if(!ident(i->id))return nullptr;
 const int old=lc_generic17_marker(i->id,v,sizeof(v));
 if(old!=ENOENT){
  if(old)snprintf(text,sizeof(text),"This game's version file is damaged. Its worlds are safe.");
  else if(strcmp(v,i->minecraft)||strcmp(i->loader,"vanilla"))snprintf(text,sizeof(text),"This game was made for Minecraft %s. Its worlds stay with that version.",v);
  else if(!lc_generic17_listed(v,nullptr,nullptr))snprintf(text,sizeof(text),"Minecraft %s is not in this AliLauncher version. Your worlds are safe.",v);
  else if(!plain("/app0/game-c2.bin",false))snprintf(text,sizeof(text),"A part of AliLauncher is missing. Install it again. Your worlds are safe.");
  else snprintf(text,sizeof(text),"Files of Minecraft %s are missing. Open Options for this game and choose Fix game files.",v);
  return text;
 }
 const int m=lc_game25_marker(i->id,v,sizeof(v));if(m==ENOENT)return nullptr;std::string why;
 if(m)snprintf(text,sizeof(text),"This game's version file is damaged. Its worlds are safe.");
 else if(strcmp(v,i->minecraft)||strcmp(i->loader,"vanilla"))snprintf(text,sizeof(text),"This game was made for Minecraft %s. Its worlds stay with that version.",v);
 else if(!lc_game25_allowed(v)){
  if(lc_game25_admission(v,why)==2)snprintf(text,sizeof(text),"Minecraft %s cannot start yet. %s",v,why.c_str());
  else snprintf(text,sizeof(text),"Minecraft %s must be checked again. Connect to the internet and wait a minute.",v);
 }
 else if(!plain("/app0/game25.bin",false)||!plain("/app0/game25/ready.ini",false)||!plain("/app0/game25/boot.jar",false))snprintf(text,sizeof(text),"A part of AliLauncher is missing. Install it again. Your worlds are safe.");
 else if(lc_game25_listed(v))snprintf(text,sizeof(text),"Minecraft %s files are not installed yet; restart the launcher online to finish the verified download",v);
 else snprintf(text,sizeof(text),"Files of Minecraft %s are missing. Open Options for this game and choose Fix game files.",v);
 return text;
}
/* A game made for one version keeps it: its worlds were written by that version. */
static const char* lc_version_locked(const LcInstance*i,const char*version,const char*loader){
 static char text[200];char v[40];
 for(int route=0;route<2;route++){const int m=route?lc_generic17_marker(i->id,v,sizeof(v)):lc_game25_marker(i->id,v,sizeof(v));if(m==ENOENT)continue;
  if(m||strcmp(version,v)||strcmp(loader,"vanilla")){snprintf(text,sizeof(text),"This game was made for Minecraft %s. Make a new game for another version.",m?"another Java":v);return text;}return nullptr;}
 struct stat st={};const std::string old=std::string("/data/ps4java/launcher/v1/instances/")+i->id+"/port263-instance.ini";
 if(!lstat(old.c_str(),&st)&&(strcmp(version,"26.3")||strcmp(loader,"vanilla"))){snprintf(text,sizeof(text),"This game was made for Minecraft 26.3. Make a new game for another version.");return text;}
 return nullptr;
}
int lc_launch_supported(const LcInstance*i){
 {char marker[40];const int m=ident(i->id)?lc_generic17_marker(i->id,marker,sizeof(marker)):ENOENT;if(m!=ENOENT){char both[40];
  if(m||strcmp(marker,i->minecraft)||strcmp(i->loader,"vanilla")||lc_game25_marker(i->id,both,sizeof(both))!=ENOENT||!lc_generic17_listed(marker,nullptr,nullptr))return ENOTSUP;
  return plain("/app0/game-c2.bin",false)&&lc_generic17_installed(marker)?0:ENOTSUP;}}
 {char marker[40];int m=ident(i->id)?lc_game25_marker(i->id,marker,sizeof(marker)):EINVAL;if(m!=ENOENT){
  if(m||strcmp(marker,i->minecraft)||strcmp(i->loader,"vanilla")||!lc_game25_allowed(i->minecraft))return ENOTSUP;
  return plain("/app0/game25.bin",false)&&plain("/app0/game25/ready.ini",false)&&plain("/app0/game25/boot.jar",false)&&
         plain(std::string(game25Versions)+"/"+i->minecraft+"/game25-receipt.ini",false)?0:ENOTSUP;}}
 if(!strcmp(i->minecraft,"26.3")&&!strcmp(i->loader,"vanilla"))return plain("/app0/game263/ready.ini",false)&&plain("/app0/game263.bin",false)&&ident(i->id)&&plain(std::string("/data/ps4java/launcher/v1/instances/")+i->id+"/port263-instance.ini",false)?0:ENOTSUP;
 if(!strcmp(i->minecraft,"1.20.1"))return !strcmp(i->loader,"vanilla")?0:!strcmp(i->loader,"fabric")&&plain("/app0/runtime/fabric/ready.ini",false)?0:ENOTSUP;
 if(!strcmp(i->minecraft,"1.8.9")&&(!strcmp(i->loader,"vanilla")||!strcmp(i->loader,"forge")))return (!strcmp(i->loader,"vanilla")||!strcmp(i->forgeLoader,"11.15.1.2318"))&&lc_legacy189_ready(!strcmp(i->loader,"forge"))?0:ENOTSUP;
 return ENOTSUP;
}
// What the screens need to know about a game, read once per reload.
static void lc_details(const std::string&dir,LcInstance&i){
 char v[40];struct stat st={};i.route=0;i.fabric=0;i.ready=1;i.modsMode=LC_MODS_NONE;i.modsCheck=0;i.modsMissing[0]=0;i.plainGame=0;
 const int old=lc_generic17_marker(i.id,v,sizeof(v));if(!old&&!strcmp(v,i.minecraft)){i.route=17;lc_generic17_listed(v,&i.fabric,nullptr);}
 const int now=lc_game25_marker(i.id,v,sizeof(v));if(!i.route&&!now&&!strcmp(v,i.minecraft)){i.route=25;i.fabric=1;}
 if(old!=ENOENT||now!=ENOENT)i.ready=lc_launch_supported(&i)==0;
 else if(!lstat((dir+"/port263-instance.ini").c_str(),&st)&&S_ISREG(st.st_mode))i.route=263;
 if(i.route!=17&&i.route!=25)return;
 i.plainGame=plain(dir+"/game/alilauncher-vanilla.txt",false);std::string body;if(!lc_text(dir+"/auto-mods.ini",65536,body))return;bool schema=false,same=false;int mode=LC_MODS_NONE;
 for(const auto&line:lc_lines(body)){const size_t at=line.find('=');if(at==std::string::npos||line[0]=='#'||line[0]=='!')continue;const std::string key=line.substr(0,at),value=line.substr(at+1);
  if(key=="schema")schema=value=="1";else if(key=="minecraft")same=value==i.minecraft;else if(key=="mode")mode=value=="auto"?LC_MODS_AUTO:value=="keep"?LC_MODS_KEEP:value=="off"?LC_MODS_OFF:LC_MODS_NONE;
  else if(key=="lastCheck"){char*end;const long long t=strtoll(value.c_str(),&end,10);i.modsCheck=*end||t<0?0:t;}
  else if(key=="missing"&&(value.empty()||value=="sodium"||value=="controller"||value=="sodium,controller"||value=="controller,sodium"))snprintf(i.modsMissing,sizeof(i.modsMissing),"%s",value.c_str());}
 if(schema&&same)i.modsMode=mode;else{i.modsCheck=0;i.modsMissing[0]=0;}
}

/* ---- 1.20.1: Sodium and the controller mod, and only what they need (front/smooth1201.py) ---- */
static const char*smoothRoot="/app0/runtime/fabric/smooth-1.20.1";
static int createSmooth(LcStore*s,const char*name,LcInstance*out,void(*progress)(uint64_t,uint64_t)){
 std::string stage;int c=newitem(s,name,"fabric",2048,out,stage);if(c)return bad(s,c,"Cannot create instance");
 strcpy(out->preset,"modpack");strcpy(out->gameMode,"auto");strcpy(out->compatibility,"experimental");
 uint64_t files=0,bytes=0;c=tree(smoothRoot,stage+"/game",0,files,bytes,progress);if(!c&&!files)c=ENOENT;
 if(c)return bad(s,c,"Pack preparation stopped; existing profiles unchanged");
 c=lc_atomic((stage+"/preset-smooth-1.20.1.ini").c_str(),"schema=1\nminecraft=1.20.1\nmods=sodium,controlify\norbisLoader=0.16.14\nphysicalPS4Verified=false\n");
 if(!c)c=lc_atomic((stage+"/preset-orbiscraft-1.20.1.ini").c_str(),"schema=1\nminecraft=1.20.1\nloader=fabric\ncleanInstance=true\nbenchmarkPlayerDataCopied=false\n"); // lc_default_index looks for this name
 return c?bad(s,c,"Pack preparation stopped; existing profiles unchanged"):commit(s,stage,out);
}
int lc_seed_optimized(LcStore*s,void(*progress)(uint64_t,uint64_t)){
 if(lc_default_index(s)>=0)return lc_save_default(s);
 if(unlocked(s))return EBUSY;LcInstance out;int e=createSmooth(s,"OrbisCraft Optimized",&out,progress);return e?e:lc_save_default(s);
}
/* 2.69: a fresh 26.3 game (game263.bin), complete or not at all, like lc_create_game25. */
static int create263(LcStore*s,const char*name,LcInstance*out){
 std::string stage;int e=newitem(s,name,"vanilla",1536,out,stage);if(e)return bad(s,e,"Cannot create instance");
 strcpy(out->minecraft,"26.3");strcpy(out->gameMode,"auto");strcpy(out->compatibility,"experimental");
 e=lc_atomic((stage+"/port263-instance.ini").c_str(),"schema=1\nminecraft=26.3\nnativeJava=25\nfreshProfile=true\n");
 if(e)return bad(s,e,"Incomplete instance kept in staging");return commit(s,stage,out);
}
/* Kind 10: any version the launcher can start, named by "version". Only after its files are installed. */
static int createVersion(LcStore*s,const char*name,const char*version,LcInstance*out){
 if(!version||!lc_game25_value(version))return bad(s,EINVAL,"Invalid version");
 if(lc_generic17_listed(version,nullptr,nullptr))return lc_generic17_installed(version)?lc_create_generic17(s,name,version,out):bad(s,ENOENT,"The files of this version are not installed yet");
 if(!lc_game25_allowed(version))return bad(s,ENOTSUP,"This version is not offered by this AliLauncher package");
 if(!plain(std::string(game25Versions)+"/"+version+"/game25-receipt.ini",false))return bad(s,ENOENT,"The files of this version are not installed yet");
 return lc_create_game25(s,name,version,out);
}
