/* AliLauncher — created and maintained by AliHashemYT.
 * 2.63 game25.bin: any version listed for the generic Java 25 + SDL3 route. The instance's own
 * version (instance.ini) must equal its port25-instance.ini marker, so an instance whose version
 * was changed is refused; the world folder is never migrated or opened by another version.
 * Derived from the 2.36 26.3 transaction; the exported ali263_* names stay for the linked main.
 * Use the launcher's real dirent+stat no-follow seam: Java25 deliberately has
 * no raw lstat provider. Keep errors and symlink checks; do not alias lstat. */
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <string>
#include "nofollow.h"
static char game_directory[512],selected_id[48],selected_version[40];
static bool transaction_claimed;
static unsigned transaction_phase;
#ifndef ALI263_TRANSACTION_ROOT
#define ALI263_TRANSACTION_ROOT "/data/ps4java/launcher/v1"
#endif
static const char* launch_root=ALI263_TRANSACTION_ROOT;
extern "C" unsigned ali263_transaction_phase(){return transaction_phase;}
static int regular_text(const char* path,char* text,size_t cap){
    int fd=open(path,O_RDONLY|O_NOFOLLOW);if(fd<0)return errno;
    struct stat st={};int code=fstat(fd,&st)?errno:!S_ISREG(st.st_mode)||st.st_size<1||st.st_size>=(off_t)cap?EINVAL:0;
    size_t done=0;while(!code&&done<(size_t)st.st_size){ssize_t n=read(fd,text+done,(size_t)st.st_size-done);if(n<0&&errno==EINTR)continue;if(n<=0){code=n<0?errno:EIO;break;}done+=(size_t)n;}
    if(!code)text[done]=0;int c=close(fd);return code?code:c?errno:0;
}
static bool property(const char*text,const char* key,const char* value){char wanted[160];snprintf(wanted,sizeof(wanted),"%s=%s",key,value);size_t n=strlen(wanted),k=strlen(key);bool found=false;for(const char*p=text;*p;){const char*end=strchr(p,'\n');size_t size=end?size_t(end-p):strlen(p);if(size&&p[size-1]=='\r')--size;if(size>k&&p[k]=='='&&!memcmp(p,key,k)){if(found||size!=n||memcmp(p,wanted,n))return false;found=true;}if(!end)break;p=end+1;}return found;}
static bool value_of(const char*text,const char*key,char*out,size_t cap){size_t k=strlen(key);bool found=false;for(const char*p=text;*p;){const char*end=strchr(p,'\n');size_t size=end?size_t(end-p):strlen(p);if(size&&p[size-1]=='\r')--size;if(size>k&&p[k]=='='&&!memcmp(p,key,k)){if(found||size-k-1>=cap)return false;memcpy(out,p+k+1,size-k-1);out[size-k-1]=0;found=true;}if(!end)break;p=end+1;}return found;}
static bool version_ok(const char*v){size_t n=strlen(v);if(n<1||n>32||v[0]<'0'||v[0]>'9'||strstr(v,".."))return false;for(;*v;++v)if(!((*v>='a'&&*v<='z')||(*v>='A'&&*v<='Z')||(*v>='0'&&*v<='9')||*v=='.'||*v=='_'||*v=='-'))return false;return true;}
static int directory_safe(const char* path){
    struct stat st={};if(lstat(path,&st))return errno>0?errno:EIO;
    return S_ISLNK(st.st_mode)?ELOOP:S_ISDIR(st.st_mode)?0:ENOTDIR;
}
extern "C" int ali263_select_transaction(){
    transaction_claimed=false;game_directory[0]=selected_id[0]=selected_version[0]=0;transaction_phase=1;
    char path[640],ticket[128]={},selected[128]={},active[128]={},meta[2048]={};
    snprintf(path,sizeof(path),"%s/launch.ticket",launch_root);int code=regular_text(path,ticket,sizeof(ticket));if(code)return code;
    transaction_phase=2;
    if(sscanf(ticket,"id=%47s",selected_id)!=1||strncmp(selected_id,"i-",2)||strlen(selected_id)<3)return EINVAL;
    for(const char*p=selected_id;*p;++p)if(!((*p>='a'&&*p<='z')||(*p>='0'&&*p<='9')||*p=='-'))return EINVAL;
    transaction_phase=3;snprintf(path,sizeof(path),"%s/selected.ini",launch_root);code=regular_text(path,selected,sizeof(selected));if(code)return code;
    transaction_phase=4;snprintf(path,sizeof(path),"%s/active.lock",launch_root);code=regular_text(path,active,sizeof(active));if(code)return code;
    if(!property(selected,"id",selected_id)||!property(active,"id",selected_id))return EACCES;
    transaction_phase=5;snprintf(path,sizeof(path),"%s/instances",launch_root);if((code=directory_safe(path)))return code;
    transaction_phase=6;snprintf(path,sizeof(path),"%s/instances/%s",launch_root,selected_id);if((code=directory_safe(path)))return code;
    transaction_phase=7;snprintf(path,sizeof(path),"%s/instances/%s/instance.ini",launch_root,selected_id);code=regular_text(path,meta,sizeof(meta));if(code)return code;
    if(!property(meta,"id",selected_id)||!value_of(meta,"minecraft",selected_version,sizeof(selected_version))||!version_ok(selected_version)||!property(meta,"loader","vanilla")){selected_version[0]=0;return ENOTSUP;}
    transaction_phase=8;snprintf(path,sizeof(path),"%s/instances/%s/port25-instance.ini",launch_root,selected_id);code=regular_text(path,meta,sizeof(meta));if(code){selected_version[0]=0;return code;}
    if(!property(meta,"schema","1")||!property(meta,"minecraft",selected_version)||!property(meta,"nativeJava","25")||!property(meta,"freshProfile","true")){selected_version[0]=0;return EACCES;}
    transaction_phase=9;snprintf(game_directory,sizeof(game_directory),"%s/instances/%s/game",launch_root,selected_id);if((code=directory_safe(game_directory)))return code;
    transaction_phase=10;snprintf(path,sizeof(path),"%s/launch.ticket",launch_root);if(unlink(path))return errno;
    transaction_claimed=true;transaction_phase=11;return 0;
}
extern "C" const char* ali263_game_directory(){return game_directory;}
extern "C" const char* ali25_selected_version(){return transaction_claimed?selected_version:"";}
extern "C" int ali263_finish_transaction(int result){
    if(!transaction_claimed||!selected_id[0])return EINVAL;
    char path[640],active[128]={};snprintf(path,sizeof(path),"%s/active.lock",launch_root);int code=regular_text(path,active,sizeof(active));
    if(code!=ENOENT&&code)return code;
    if(!code){if(!property(active,"id",selected_id))return EACCES;if(unlink(path))return errno;}
    if(result){snprintf(path,sizeof(path),"%s/last-game-error.ini",launch_root);int fd=open(path,O_CREAT|O_TRUNC|O_WRONLY|O_NOFOLLOW,0600);if(fd<0)return errno;char text[80];int n=snprintf(text,sizeof(text),"code=%d\n",result);bool ok=write(fd,text,(size_t)n)==n&&!fsync(fd);int c=close(fd);if(!ok||c)return EIO;}
    transaction_claimed=false;return 0;
}
