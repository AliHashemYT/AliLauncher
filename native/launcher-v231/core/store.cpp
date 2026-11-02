#include "store.h"
#include "standard_template_files.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <time.h>
#include <stdint.h>
#include <ctype.h>
#include <fcntl.h>
#include <unistd.h>
#include <dirent.h>
#include <sys/stat.h>
#include <string>
#include <vector>
#include <algorithm>
#include "host_posix.h"
#include "nofollow.h"
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif
static const char* dirs[]={"saves","mods","config","resourcepacks","shaderpacks","screenshots","logs"};
static bool ident(const char*s){size_t n=strlen(s);if(n<3||n>47||strncmp(s,"i-",2))return false;for(;*s;s++)if(!(*s>='a'&&*s<='z')&&!(*s>='0'&&*s<='9')&&*s!='-')return false;return true;}
static bool nameok(const char*s){size_t n=strlen(s);if(!n||n>48||s[0]==' ')return false;for(;*s;s++)if(!(*s>='a'&&*s<='z')&&!(*s>='A'&&*s<='Z')&&!(*s>='0'&&*s<='9')&&*s!=' '&&*s!='-'&&*s!='_'&&*s!='.')return false;return true;}
static bool versionok(const char*s){size_t n=strlen(s);if(!n||n>63)return false;for(;*s;s++)if((unsigned char)*s<32||*s=='/'||*s=='\\'||*s=='='||*s=='\x7f')return false;return true;}
static int bad(LcStore*s,int code,const char* message){snprintf(s->error,sizeof(s->error),"%s (code %d)",message,code);return code?code:EIO;}
static bool plain(const std::string&p,bool directory){struct stat st;return lstat(p.c_str(),&st)==0&&!S_ISLNK(st.st_mode)&&(directory?S_ISDIR(st.st_mode):S_ISREG(st.st_mode));}
static int directory(const std::string&p){if(mkdir(p.c_str(),0700)&&errno!=EEXIST)return errno;return plain(p,true)?0:EINVAL;}
static int parents(const char*root){std::string p=root;if(p.empty())return EINVAL;for(size_t i=1;i<=p.size();i++)if(i==p.size()||p[i]=='/'){std::string q=p.substr(0,i);if(q.empty()||q.back()==':')continue;int e=directory(q);if(e)return e;}return 0;}
static bool controlled(const char*root){std::string r=root;if(r.find("..")!=std::string::npos||r.find('\\')!=std::string::npos)return false;return r.size()<512&&r.back()!='/'&&(r[0]=='/'||(r.size()>3&&r[1]==':'&&r[2]=='/'));}
static std::string instance(LcStore*s,const char*id){return std::string(s->root)+"/instances/"+id;}
static int unlocked(LcStore*s){struct stat st;if(lstat((std::string(s->root)+"/active.lock").c_str(),&st)==0)return EBUSY;return errno==ENOENT?0:errno;}
int lc_atomic(const char*path,const char*body){
 std::string p=path,t=p+".pending",b=p+".previous";struct stat st;
 if(lstat(p.c_str(),&st)==0&&!S_ISREG(st.st_mode))return EINVAL;
 if(lstat(t.c_str(),&st)==0)return EEXIST;
 int fd=open(t.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);if(fd<0)return errno;
 size_t n=strlen(body),done=0;int e=0;
 while(done<n){ssize_t k=write(fd,body+done,n-done);if(k<=0){e=errno?errno:EIO;break;}done+=(size_t)k;}
 if(!e&&fsync(fd))e=errno;if(close(fd)&&!e)e=errno;if(e){unlink(t.c_str());return e;}
 bool old=lstat(p.c_str(),&st)==0;
 if(old){if(lstat(b.c_str(),&st)==0){if(!S_ISREG(st.st_mode)){unlink(t.c_str());return EINVAL;}if(unlink(b.c_str()))return errno;}if(rename(p.c_str(),b.c_str()))return errno;}
 if(rename(t.c_str(),p.c_str())){e=errno;if(old)rename(b.c_str(),p.c_str());return e;}
 return 0;
}
static int readmeta(const std::string&dir,LcInstance*out){
 std::string path=dir+"/instance.ini";if(!plain(path,false)){if(!plain(path+".previous",false))return EINVAL;path+=".previous";}
 FILE*f=fopen(path.c_str(),"rb");if(!f)return errno;*out={};char line[256];unsigned seen=0;int e=0;
 while(fgets(line,sizeof(line),f)){size_t n=strlen(line);if(!n||n>=sizeof(line)-1){e=EINVAL;break;}while(n&&(line[n-1]=='\r'||line[n-1]=='\n'))line[--n]=0;char*q=strchr(line,'=');if(!q){e=EINVAL;break;}*q++=0;unsigned bit=0;
  if(!strcmp(line,"id")){bit=1;snprintf(out->id,sizeof(out->id),"%s",q);if(!ident(q))e=EINVAL;}
  else if(!strcmp(line,"name")){bit=2;snprintf(out->name,sizeof(out->name),"%s",q);if(!nameok(q))e=EINVAL;}
  else if(!strcmp(line,"loader")){bit=4;snprintf(out->loader,sizeof(out->loader),"%s",q);if(strcmp(q,"vanilla")&&strcmp(q,"fabric")&&strcmp(q,"forge"))e=EINVAL;}
  else if(!strcmp(line,"heapMiB")){bit=8;out->heap=atoi(q);if(strcmp(q,"1536")&&strcmp(q,"2048"))e=EINVAL;}
  else if(!strcmp(line,"lastPlayed")){bit=16;char*end;out->lastPlayed=strtoll(q,&end,10);if(*end||out->lastPlayed<0)e=EINVAL;}
  else if(!strcmp(line,"minecraft")){bit=32;if(!versionok(q))e=EINVAL;else snprintf(out->minecraft,sizeof(out->minecraft),"%s",q);}
  else if(!strcmp(line,"schema")){bit=64;if(strcmp(q,"1")&&strcmp(q,"2"))e=EINVAL;}
  else if(!strcmp(line,"fabricLoader")){bit=128;if(*q&&!versionok(q))e=EINVAL;snprintf(out->fabricLoader,sizeof(out->fabricLoader),"%s",q);}
  else if(!strcmp(line,"forgeLoader")){bit=2048;if(*q&&!versionok(q))e=EINVAL;snprintf(out->forgeLoader,sizeof(out->forgeLoader),"%s",q);}
  else if(!strcmp(line,"template")){bit=256;if(strcmp(q,"vanilla")&&strcmp(q,"optimized")&&strcmp(q,"custom")&&strcmp(q,"modpack"))e=EINVAL;snprintf(out->preset,sizeof(out->preset),"%s",q);}
  else if(!strcmp(line,"gameMode")){bit=512;if(strcmp(q,"auto")&&strcmp(q,"demo"))e=EINVAL;snprintf(out->gameMode,sizeof(out->gameMode),"%s",q);}
  else if(!strcmp(line,"compatibility")){bit=1024;if(strcmp(q,"verified")&&strcmp(q,"experimental")&&strcmp(q,"unsupported"))e=EINVAL;snprintf(out->compatibility,sizeof(out->compatibility),"%s",q);}
  else{e=EINVAL;break;}if(seen&bit)e=EINVAL;seen|=bit;if(e)break;
 }if(ferror(f))e=EIO;fclose(f);if((seen&127)!=127)e=EINVAL;if(!*out->preset)strcpy(out->preset,!strcmp(out->loader,"vanilla")?"vanilla":"custom");if(!*out->gameMode)strcpy(out->gameMode,"demo");if(!*out->compatibility)strcpy(out->compatibility,strcmp(out->minecraft,"1.20.1")?"unsupported":strcmp(out->loader,"vanilla")?"experimental":"verified");return e;
}
static int savemeta(const std::string&path,const LcInstance&i){
 // Keep the exact 2.15 wire format for existing Vanilla/Fabric profiles so a
 // rollback can still read them. Only Forge introduces the optional new field.
 char b[1024];int n=snprintf(b,sizeof(b),"schema=2\nid=%s\nname=%s\nminecraft=%s\nloader=%s\nheapMiB=%d\nlastPlayed=%lld\nfabricLoader=%s\ntemplate=%s\ngameMode=%s\ncompatibility=%s\n",i.id,i.name,i.minecraft,i.loader,i.heap,(long long)i.lastPlayed,i.fabricLoader,i.preset,i.gameMode,i.compatibility);
 if(n<0||(size_t)n>=sizeof(b))return EOVERFLOW;
 if(!strcmp(i.loader,"forge")){int extra=snprintf(b+n,sizeof(b)-(size_t)n,"forgeLoader=%s\n",i.forgeLoader);if(extra<0||(size_t)extra>=sizeof(b)-(size_t)n)return EOVERFLOW;}
 return lc_atomic((path+"/instance.ini").c_str(),b);
}

static bool standardCandidate(const LcInstance&i){return !strcmp(i.minecraft,"1.20.1")&&!strcmp(i.loader,"fabric");}
static int persistedDefault(const LcStore*s){
 std::string path=std::string(s->root)+"/default-profile.ini";
 if(!plain(path,false)){if(!plain(path+".previous",false))return -1;path+=".previous";}
 FILE*f=fopen(path.c_str(),"rb");if(!f)return -1;char body[256]={};size_t n=fread(body,1,sizeof(body)-1,f);bool ok=!ferror(f)&&feof(f);fclose(f);
 if(!ok||memchr(body,0,n))return -1;
 const char*prefix="schema=1\nminecraft=1.20.1\nloader=fabric\nid=";
 size_t length=strlen(prefix);if(n<=length||strncmp(body,prefix,length)||body[n-1]!='\n')return -1;
 body[n-1]=0;const char*id=body+length;if(!ident(id))return -1;
 for(int k=0;k<s->count;k++)if(standardCandidate(s->items[k])&&!strcmp(s->items[k].id,id))return k;
 return -1;
}
int lc_default_index(const LcStore*s){
 // This exact existing profile is the user's physically tested baseline. Never
 // select a similarly named profile or rewrite its configuration/worlds.
 for(int k=0;k<s->count;k++)if(standardCandidate(s->items[k])&&!strcmp(s->items[k].id,"i-bench204-fo"))return k;
 int saved=persistedDefault(s);if(saved>=0)return saved;
 for(int k=0;k<s->count;k++)if(standardCandidate(s->items[k])&&plain(std::string(s->root)+"/instances/"+s->items[k].id+"/preset-orbiscraft-1.20.1.ini",false))return k;
 return -1;
}
int lc_save_default(LcStore*s){
 if(unlocked(s))return EBUSY;int k=lc_default_index(s);if(k<0)return ENOENT;
 char body[256];snprintf(body,sizeof(body),"schema=1\nminecraft=1.20.1\nloader=fabric\nid=%s\n",s->items[k].id);
 std::string path=std::string(s->root)+"/default-profile.ini";
 if(plain(path,false)){FILE*f=fopen(path.c_str(),"rb");if(f){char old[256]={};size_t n=fread(old,1,sizeof(old)-1,f);bool same=!ferror(f)&&feof(f)&&n==strlen(body)&&!memcmp(old,body,n);fclose(f);if(same)return 0;}}
 return lc_atomic(path.c_str(),body);
}
static void appearance(const std::string&path,LcInstance&v){
 v.cover[0]=v.group[0]=0;v.coverBuiltin=-1;FILE*f=fopen((path+"/appearance.ini").c_str(),"rb");if(!f)return;char line[512];int lines=0;
 while(lines++<16&&fgets(line,sizeof(line),f)){line[strcspn(line,"\r\n")]=0;if(!strncmp(line,"builtin=",8))v.coverBuiltin=std::max(0,std::min(5,atoi(line+8)));
  else if(!strncmp(line,"cover=",6)&&strlen(line+6)<64&&strchr(line+6,'/')==nullptr&&strchr(line+6,'\\')==nullptr&&strstr(line+6,"..")==nullptr){auto q=path+"/"+(line+6);if(plain(q,false))snprintf(v.cover,sizeof(v.cover),"%s",q.c_str());}
  else if(!strncmp(line,"group=",6)&&nameok(line+6))snprintf(v.group,sizeof(v.group),"%s",line+6);
 }fclose(f);
}
int lc_reload(LcStore*s){s->count=0;DIR*d=opendir((std::string(s->root)+"/instances").c_str());if(!d)return bad(s,errno,"Cannot read instances");struct dirent*x;
 while((x=readdir(d))){if(!ident(x->d_name))continue;auto path=instance(s,x->d_name);if(!plain(path,true))continue;LcInstance i;if(readmeta(path,&i)||strcmp(i.id,x->d_name)||!plain(path+"/game",true))continue;
  int mods=0;DIR*m=opendir((path+"/game/mods").c_str());if(m){struct dirent*y;while((y=readdir(m))){std::string n=y->d_name;if(n.size()>4&&n.substr(n.size()-4)==".jar"&&plain(path+"/game/mods/"+n,false))mods++;}closedir(m);}i.mods=mods;appearance(path,i);if(s->count<LC_INSTANCE_LIMIT)s->items[s->count++]=i;
 }closedir(d);int preferred=lc_default_index(s);if(preferred>=0){auto v=s->items[preferred];for(int k=preferred;k>0;k--)s->items[k]=s->items[k-1];s->items[0]=v;}return 0;}
int lc_init(LcStore*s,const char*root){*s={};if(!controlled(root))return bad(s,EINVAL,"Invalid instance root");snprintf(s->root,sizeof(s->root),"%s",root);int e=parents(root);if(!e)e=directory(std::string(root)+"/instances");if(!e)e=directory(std::string(root)+"/trash");return e?bad(s,e,"Cannot initialize storage"):lc_reload(s);}
static int newitem(LcStore*s,const char*name,const char*loader,int heap,LcInstance*out,std::string&stage){
 if(!nameok(name)||strcmp(loader,"vanilla")&&strcmp(loader,"fabric")&&strcmp(loader,"forge")||(heap!=1536&&heap!=2048)||s->count>=LC_INSTANCE_LIMIT)return EINVAL;
 if(unlocked(s))return EBUSY;static unsigned seq;*out={};snprintf(out->id,sizeof(out->id),"i-%llx-%x",(unsigned long long)time(NULL),++seq);snprintf(out->name,sizeof(out->name),"%s",name);snprintf(out->loader,sizeof(out->loader),"%s",loader);out->heap=heap;
 strcpy(out->minecraft,"1.20.1");strcpy(out->preset,!strcmp(loader,"vanilla")?"vanilla":"custom");strcpy(out->gameMode,"demo");strcpy(out->compatibility,!strcmp(loader,"vanilla")?"verified":!strcmp(loader,"fabric")?"experimental":"unsupported");if(!strcmp(loader,"fabric"))strcpy(out->fabricLoader,"0.16.14");stage=instance(s,out->id)+".staging";struct stat st;if(lstat(instance(s,out->id).c_str(),&st)==0)return EEXIST;
 int e=mkdir(stage.c_str(),0700)?errno:0;if(!e)e=directory(stage+"/game");return e;
}
static int commit(LcStore*s,const std::string&stage,LcInstance*out){int e=0;for(auto d:dirs)if(!e)e=directory(stage+"/game/"+d);if(!e)e=savemeta(stage,*out);if(!e&&rename(stage.c_str(),instance(s,out->id).c_str()))e=errno;if(e)return bad(s,e,"Incomplete instance kept in staging");lc_reload(s);return 0;}
int lc_create(LcStore*s,const char*name,const char*loader,int heap,LcInstance*out){std::string stage;int e=newitem(s,name,loader,heap,out,stage);return e?bad(s,e,"Cannot create instance"):commit(s,stage,out);}
static int tree(const std::string&src,const std::string&dst,int depth,uint64_t&files,uint64_t&bytes,void(*progress)(uint64_t,uint64_t)){
 if(depth>32||!plain(src,true))return EINVAL;int e=directory(dst);if(e)return e;DIR*d=opendir(src.c_str());if(!d)return errno;dirent*x;char*buf=(char*)malloc(65536);if(!buf){closedir(d);return ENOMEM;}
 while(!e&&(x=readdir(d))){const char*n=x->d_name;if(!strcmp(n,".")||!strcmp(n,"..")||!strcmp(n,"session.lock"))continue;if(strchr(n,'/')||strchr(n,'\\')||strchr(n,':')){e=EINVAL;break;}
  std::string a=src+"/"+n,b=dst+"/"+n;struct stat st;if(lstat(a.c_str(),&st)||S_ISLNK(st.st_mode)){e=EINVAL;break;}
  if(S_ISDIR(st.st_mode)){e=tree(a,b,depth+1,files,bytes,progress);continue;}
  if(!S_ISREG(st.st_mode)||st.st_size<0||++files>30000||bytes+(uint64_t)st.st_size>UINT64_C(16)*1024*1024*1024){e=EFBIG;break;}
  int in=open(a.c_str(),O_RDONLY|O_NOFOLLOW),out=-1;if(in<0){e=errno;break;}out=open(b.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);if(out<0){e=errno;close(in);break;}ssize_t got;uint64_t before=bytes;
  while((got=read(in,buf,65536))>0){ssize_t done=0;while(done<got){ssize_t k=write(out,buf+done,(size_t)(got-done));if(k<=0){e=errno?errno:EIO;break;}done+=k;}if(e)break;bytes+=(uint64_t)got;if(progress)progress(files,bytes);}
  if(got<0&&!e)e=errno;if(!e&&bytes-before!=(uint64_t)st.st_size)e=EIO;if(!e&&fsync(out))e=errno;close(in);if(close(out)&&!e)e=errno;
 }free(buf);closedir(d);return e;
}
int lc_clone(LcStore*s,const LcInstance*source,const char*name,LcInstance*out,void(*progress)(uint64_t,uint64_t)){
 if(!ident(source->id)||!plain(instance(s,source->id),true))return bad(s,EINVAL,"Invalid clone source");LcInstance current;if(readmeta(instance(s,source->id),&current))return bad(s,EINVAL,"Invalid source metadata");
 std::string stage;int e=newitem(s,name,current.loader,current.heap,out,stage);if(!e){strcpy(out->minecraft,current.minecraft);strcpy(out->fabricLoader,current.fabricLoader);strcpy(out->forgeLoader,current.forgeLoader);strcpy(out->preset,current.preset);strcpy(out->gameMode,current.gameMode);strcpy(out->compatibility,current.compatibility);}uint64_t files=0,bytes=0;if(!e)e=tree(instance(s,source->id)+"/game",stage+"/game",0,files,bytes,progress);if(!e){std::string sourcePath=instance(s,source->id);LcInstance art=current;appearance(sourcePath,art);std::vector<std::string> artFiles={"appearance.ini"};if(art.cover[0])artFiles.push_back(std::string(art.cover).substr(sourcePath.size()+1));for(const auto&artName:artFiles){const char*name=artName.c_str();std::string a=sourcePath+"/"+name,b=stage+"/"+name;if(plain(a,false)){int in=open(a.c_str(),O_RDONLY|O_NOFOLLOW),dest=open(b.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);if(in<0||dest<0)e=EIO;else{char buf[4096];ssize_t n;while(!e&&(n=read(in,buf,sizeof(buf)))>0){ssize_t at=0;while(at<n){ssize_t k=write(dest,buf+at,n-at);if(k<=0){e=EIO;break;}at+=k;}}if(n<0)e=EIO;if(!e&&fsync(dest))e=errno;}if(in>=0)close(in);if(dest>=0)close(dest);}}}if(e)return bad(s,e,"Clone stopped; original unchanged");return commit(s,stage,out);
}
int lc_rename(LcStore*s,const LcInstance*i,const char*name){if(unlocked(s)||!ident(i->id)||!nameok(name))return bad(s,EINVAL,"Cannot rename active/invalid instance");LcInstance v;if(readmeta(instance(s,i->id),&v))return EINVAL;snprintf(v.name,sizeof(v.name),"%s",name);int e=savemeta(instance(s,i->id),v);lc_reload(s);return e;}
int lc_memory(LcStore*s,const LcInstance*i,int heap){if(unlocked(s)||!ident(i->id)||(heap!=1536&&heap!=2048))return EINVAL;LcInstance v;if(readmeta(instance(s,i->id),&v))return EINVAL;v.heap=heap;int e=savemeta(instance(s,i->id),v);lc_reload(s);return e;}
int lc_trash(LcStore*s,const LcInstance*i){if(unlocked(s)||!ident(i->id))return EBUSY;std::string a=instance(s,i->id),b=std::string(s->root)+"/trash/"+i->id;if(!plain(a,true))return EINVAL;struct stat st;if(lstat(b.c_str(),&st)==0)return EEXIST;int e=rename(a.c_str(),b.c_str())?errno:0;lc_reload(s);return e;}
int lc_legacy189_ready(int forge){
 const char*path="/app0/launcher/legacy189-ready.ini";if(!plain(path,false))return 0;
 FILE*f=fopen(path,"rb");if(!f)return 0;char body[1025]={};size_t length=fread(body,1,sizeof(body)-1,f);bool valid=!ferror(f)&&feof(f);fclose(f);if(!valid||length>=1024||memchr(body,0,length))return 0;
 bool schema=false,version=false,status=false,native=false,forgeApi=false;unsigned seen=0;char*save=nullptr;
 for(char*line=strtok_r(body,"\n",&save);line;line=strtok_r(nullptr,"\n",&save)){size_t n=strlen(line);if(n&&line[n-1]=='\r')line[n-1]=0;char*value=strchr(line,'=');if(!value)return 0;*value++=0;unsigned bit=0;
  if(!strcmp(line,"schema")){bit=1;schema=!strcmp(value,"1");}else if(!strcmp(line,"version")){bit=2;version=!strcmp(value,"1.8.9");}else if(!strcmp(line,"status")){bit=4;status=!strcmp(value,"experimental");}else if(!strcmp(line,"nativeApi")){bit=8;native=!strcmp(value,"true");}else if(!strcmp(line,"forge")){bit=16;forgeApi=!strcmp(value,"true");}
  if(bit&&(seen&bit))return 0;seen|=bit;
 }
 return schema&&version&&status&&native&&(!forge||forgeApi);
}
int lc_launch_supported(const LcInstance*i){
 if(!strcmp(i->minecraft,"1.20.1"))return !strcmp(i->loader,"vanilla")?0:!strcmp(i->loader,"fabric")&&plain("/app0/runtime/fabric/ready.ini",false)?0:ENOTSUP;
 if(!strcmp(i->minecraft,"1.8.9")&&(!strcmp(i->loader,"vanilla")||!strcmp(i->loader,"forge")))return (!strcmp(i->loader,"vanilla")||!strcmp(i->forgeLoader,"11.15.1.2318"))&&lc_legacy189_ready(!strcmp(i->loader,"forge"))?0:ENOTSUP;
 return ENOTSUP;
}
int lc_select(LcStore*s,const LcInstance*i,int /* legacyRecoveryFlag */){
 if(unlocked(s)||!ident(i->id)||!plain(instance(s,i->id),true))return EBUSY;LcInstance v;if(readmeta(instance(s,i->id),&v))return EINVAL;
 if(lc_launch_supported(&v))return bad(s,ENOTSUP,!strcmp(v.minecraft,"1.8.9")?"Experimental 1.8.9 native/loader capability is not ready in this package":"Selected version/loader has no supported Orbis runtime yet");
 char body[128];snprintf(body,sizeof(body),"id=%s\nsafe=0\n",v.id);int e=lc_atomic((std::string(s->root)+"/selected.ini").c_str(),body);if(e)return e;
 int lock=open((std::string(s->root)+"/active.lock").c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);if(lock<0)return errno;bool lockOk=write(lock,body,strlen(body))==(ssize_t)strlen(body)&&!fsync(lock);int lockClose=close(lock);if(!lockOk||lockClose){lc_release(s);return EIO;}
 v.lastPlayed=time(NULL);e=savemeta(instance(s,v.id),v);if(e)lc_release(s);return e;
}
int lc_release(LcStore*s){auto path=std::string(s->root)+"/active.lock";if(unlink(path.c_str())&&errno!=ENOENT)return errno;return 0;}
int lc_version(LcStore*s,const LcInstance*i,const char*version,const char*loader,const char*loaderVersion){
 if(unlocked(s)||!ident(i->id)||!versionok(version)||(strcmp(loader,"vanilla")&&strcmp(loader,"fabric")&&strcmp(loader,"forge"))||(*loaderVersion&&!versionok(loaderVersion)))return EINVAL;
 LcInstance v;if(readmeta(instance(s,i->id),&v))return EINVAL;strcpy(v.minecraft,version);snprintf(v.loader,sizeof(v.loader),"%s",loader);v.fabricLoader[0]=0;v.forgeLoader[0]=0;
 if(!strcmp(loader,"fabric"))snprintf(v.fabricLoader,sizeof(v.fabricLoader),"%s",loaderVersion);if(!strcmp(loader,"forge"))snprintf(v.forgeLoader,sizeof(v.forgeLoader),"%s",loaderVersion);
 strcpy(v.compatibility,!strcmp(version,"1.20.1")?(!strcmp(loader,"vanilla")?"verified":!strcmp(loader,"fabric")?"experimental":"unsupported"):!strcmp(version,"1.8.9")&&strcmp(loader,"fabric")?"experimental":"unsupported");
 int e=savemeta(instance(s,v.id),v);lc_reload(s);return e;
}
int lc_restore(LcStore*s,const char*id){if(unlocked(s)||!ident(id))return EINVAL;auto a=std::string(s->root)+"/trash/"+id,b=instance(s,id);if(!plain(a,true))return EINVAL;struct stat st;if(!lstat(b.c_str(),&st))return EEXIST;int e=rename(a.c_str(),b.c_str())?errno:0;if(!e)lc_reload(s);return e;}
int lc_mode(LcStore*s,const LcInstance*i,const char*mode){if(unlocked(s)||strcmp(mode,"auto")&&strcmp(mode,"demo"))return EINVAL;LcInstance v;if(readmeta(instance(s,i->id),&v))return EINVAL;snprintf(v.gameMode,sizeof(v.gameMode),"%s",mode);int e=savemeta(instance(s,v.id),v);lc_reload(s);return e;}

static const char*foRoot="/app0/runtime/fabric/fabulously-optimized-5.2.8";

static const char*standardRoot="/app0/launcher/templates/fabric-1.20.1-standard";
static int overlayStandard(const std::string&stage){
 // Trusted, packaged, generated whitelist. No live benchmark tree is read here.
 // The stage belongs to this NEW instance; existing instances are never targets.
 for(const char*relative:lc_standard_files){
  std::string rel=relative;if(rel!="options.txt"&&rel.rfind("config/",0)!=0)return EINVAL;
  if(rel.find("..")!=std::string::npos||rel.find('\\')!=std::string::npos||rel.find(':')!=std::string::npos)return EINVAL;
  std::string source=std::string(standardRoot)+"/"+rel,dest=stage+"/game/"+rel;
  if(!plain(source,false))return EINVAL;int fd=open(source.c_str(),O_RDONLY|O_NOFOLLOW);if(fd<0)return errno;
  std::string text;char block[4096];ssize_t n;int e=0;
  while((n=read(fd,block,sizeof(block)))>0){text.append(block,(size_t)n);if(text.size()>65536){e=EFBIG;break;}}
  if(n<0&&!e)e=errno;if(close(fd)&&!e)e=errno;if(e)return e;
  if(text.find('\0')!=std::string::npos)return EINVAL;
  e=lc_atomic(dest.c_str(),text.c_str());if(e)return e;
 }
 return 0;
}
static int createFo(LcStore*s,const char*name,LcInstance*out,void(*progress)(uint64_t,uint64_t)){
 std::string stage;int c=newitem(s,name,"fabric",2048,out,stage);if(c)return bad(s,c,"Cannot create Fabulously Optimized profile");
 strcpy(out->preset,"modpack");strcpy(out->gameMode,"auto");strcpy(out->compatibility,"experimental");
 uint64_t files=0,bytes=0;c=tree(foRoot,stage+"/game",0,files,bytes,progress);
 if(c)return bad(s,c,"Pack preparation stopped; existing profiles unchanged");
 c=overlayStandard(stage);if(c)return bad(s,c,"Standard configuration preparation failed; existing profiles unchanged");
 c=lc_atomic((stage+"/preset-fo-5.2.8.ini").c_str(),"schema=1\npack=Fabulously Optimized\nversion=5.2.8\nupstreamLoader=0.14.22\norbisLoader=0.16.14\nphysicalPS4Verified=false\n");
 if(!c)c=lc_atomic((stage+"/preset-orbiscraft-1.20.1.ini").c_str(),"schema=1\nminecraft=1.20.1\nloader=fabric\nbaselineInstance=i-bench204-fo\nbaselineBuild=2.14\ncleanInstance=true\nbenchmarkPlayerDataCopied=false\n");
 return c?c:commit(s,stage,out);
}
int lc_seed_optimized(LcStore*s,void(*progress)(uint64_t,uint64_t)){
 if(lc_default_index(s)>=0)return lc_save_default(s);
 if(unlocked(s))return EBUSY;LcInstance out;int e=createFo(s,"OrbisCraft Optimized",&out,progress);return e?e:lc_save_default(s);
}
int lc_create_template(LcStore*s,const char*name,int kind,LcInstance*out){
 if(kind>=3&&kind<=7)return lc_create_legacy189(s,name,kind-3,out);
 if(kind<0||kind>2)return EINVAL;
 if(kind==1)return createFo(s,name,out,nullptr);
 return lc_create(s,name,kind?"fabric":"vanilla",kind?2048:1536,out);
}

static const char*legacyNames[]={"Minecraft 1.8.9 Vanilla","Minecraft 1.8.9 Forge","Minecraft 1.8.9 Optimized","Minecraft 1.8.9 Forge Custom"};
static const char*legacyIds[]={"i-legacy189-vanilla","i-legacy189-forge","i-legacy189-optimized","i-legacy189-forge-custom"};
static int createLegacy(LcStore*s,const char*name,int kind,LcInstance*out,const char*fixedId){
 if(kind<0||kind>4)return EINVAL;std::string stage;int e=newitem(s,name,(kind==1||kind==3||kind==4)?"forge":"vanilla",1536,out,stage);if(e)return bad(s,e,"Cannot create isolated 1.8.9 profile");
 if(fixedId){if(!ident(fixedId)||plain(instance(s,fixedId),true))return EEXIST;snprintf(out->id,sizeof(out->id),"%s",fixedId);}
 strcpy(out->minecraft,"1.8.9");strcpy(out->preset,(kind==2||kind==4)?"optimized":kind==3?"custom":"vanilla");strcpy(out->gameMode,"auto");strcpy(out->compatibility,"experimental");out->fabricLoader[0]=0;if(!strcmp(out->loader,"forge"))strcpy(out->forgeLoader,"11.15.1.2318");
 if(!e)e=directory(stage+"/game/config");char info[512];snprintf(info,sizeof(info),"schema=1\nminecraft=1.8.9\ntarget=%s\nphysicalPS4Verified=false\noptifineInstalled=false\noptifineUserImportOnly=true\nbenchmarkPlayerDataCopied=false\n",kind==0?"vanilla":kind==1?"forge":(kind==2||kind==4)?"optimized":"forge-custom");
 if(!e)e=lc_atomic((stage+"/game/config/orbiscraft-legacy189.ini").c_str(),info);if(!e)e=lc_atomic((stage+"/preset-legacy189.ini").c_str(),info);return e?bad(s,e,"1.8.9 profile preparation failed; originals unchanged"):commit(s,stage,out);
}
int lc_create_legacy189(LcStore*s,const char*name,int kind,LcInstance*out){return createLegacy(s,name,kind,out,nullptr);}
static int seedLegacyController(LcStore*s){
 if(!lc_legacy189_ready(1))return 0;auto marker=std::string(s->root)+"/legacy189-controller-seeded.ini";if(plain(marker,false))return 0;
 auto path=instance(s,"i-legacy189-controller");struct stat st;if(!lstat(path.c_str(),&st)){LcInstance v;if(!plain(path,true)||readmeta(path,&v)||strcmp(v.minecraft,"1.8.9")||strcmp(v.loader,"forge")||strcmp(v.preset,"optimized"))return bad(s,EEXIST,"Controller profile ID already belongs to another instance");}
 else{if(errno!=ENOENT)return errno;if(s->count>=LC_INSTANCE_LIMIT)return ENOSPC;LcInstance v;int e=createLegacy(s,"Minecraft 1.8.9 Controller",4,&v,"i-legacy189-controller");if(e)return e;}
 return lc_atomic(marker.c_str(),"schema=1\nminecraft=1.8.9\ncontroller=JoypadSplitscreenMod\noptifine=M5\nworldsCopied=false\nphysicalPS4Verified=false\n");
}
int lc_seed_legacy189(LcStore*s){
 if(!lc_legacy189_ready())return 0;if(unlocked(s))return EBUSY;auto marker=std::string(s->root)+"/legacy189-seeded.ini";if(plain(marker,false))return seedLegacyController(s);
 int missing=0;for(auto id:legacyIds){struct stat st;if(lstat(instance(s,id).c_str(),&st)){if(errno!=ENOENT)return errno;missing++;}}if(s->count+missing>LC_INSTANCE_LIMIT)return bad(s,ENOSPC,"Not enough instance slots for 1.8.9 starters");
 for(int kind=0;kind<4;kind++){auto path=instance(s,legacyIds[kind]);struct stat st;if(!lstat(path.c_str(),&st)){LcInstance existing;if(!plain(path,true)||readmeta(path,&existing)||strcmp(existing.minecraft,"1.8.9")||strcmp(existing.loader,kind==1||kind==3?"forge":"vanilla"))return bad(s,EEXIST,"1.8.9 starter ID already belongs to another profile");continue;}if(errno!=ENOENT)return errno;LcInstance out;int e=createLegacy(s,legacyNames[kind],kind,&out,legacyIds[kind]);if(e)return e;}
 int e=lc_atomic(marker.c_str(),"schema=1\nminecraft=1.8.9\ncleanStarters=4\nworldsCopied=false\nexistingDefaultChanged=false\n");return e?e:seedLegacyController(s);
}
