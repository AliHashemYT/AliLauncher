/* AliLauncher — created and maintained by AliHashemYT.
 * Fresh26.3 process: validate its own selected transaction before touching a
 * directory. Never select, migrate or open a legacy Minecraft world. */
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
static char game_directory[512],selected_id[48];
static bool transaction_claimed;
#ifndef ALI263_TRANSACTION_ROOT
#define ALI263_TRANSACTION_ROOT "/data/ps4java/launcher/v1"
#endif
static const char* launch_root=ALI263_TRANSACTION_ROOT;
static int regular_text(const char* path,char* text,size_t cap){
    int fd=open(path,O_RDONLY|O_NOFOLLOW);if(fd<0)return errno;
    struct stat st={};int code=fstat(fd,&st)?errno:!S_ISREG(st.st_mode)||st.st_size<1||st.st_size>=(off_t)cap?EINVAL:0;
    size_t done=0;while(!code&&done<(size_t)st.st_size){ssize_t n=read(fd,text+done,(size_t)st.st_size-done);if(n<0&&errno==EINTR)continue;if(n<=0){code=n<0?errno:EIO;break;}done+=(size_t)n;}
    if(!code)text[done]=0;int c=close(fd);return code?code:c?errno:0;
}
static bool property(const char*text,const char* key,const char* value){char wanted[160];snprintf(wanted,sizeof(wanted),"%s=%s",key,value);size_t n=strlen(wanted),k=strlen(key);bool found=false;for(const char*p=text;*p;){const char*end=strchr(p,'\n');size_t size=end?size_t(end-p):strlen(p);if(size&&p[size-1]=='\r')--size;if(size>k&&p[k]=='='&&!memcmp(p,key,k)){if(found||size!=n||memcmp(p,wanted,n))return false;found=true;}if(!end)break;p=end+1;}return found;}
static bool directory_safe(const char* path){struct stat st={};return !lstat(path,&st)&&S_ISDIR(st.st_mode)&&!S_ISLNK(st.st_mode);}
extern "C" int ali263_select_transaction(){
    transaction_claimed=false;game_directory[0]=selected_id[0]=0;
    char path[640],ticket[128]={},selected[128]={},active[128]={},meta[2048]={};
    snprintf(path,sizeof(path),"%s/launch.ticket",launch_root);int code=regular_text(path,ticket,sizeof(ticket));if(code)return code;
    if(sscanf(ticket,"id=%47s",selected_id)!=1||strncmp(selected_id,"i-",2)||strlen(selected_id)<3)return EINVAL;
    for(const char*p=selected_id;*p;++p)if(!((*p>='a'&&*p<='z')||(*p>='0'&&*p<='9')||*p=='-'))return EINVAL;
    snprintf(path,sizeof(path),"%s/selected.ini",launch_root);code=regular_text(path,selected,sizeof(selected));if(code)return code;
    snprintf(path,sizeof(path),"%s/active.lock",launch_root);code=regular_text(path,active,sizeof(active));if(code)return code;
    if(!property(selected,"id",selected_id)||!property(active,"id",selected_id))return EACCES;
    snprintf(path,sizeof(path),"%s/instances",launch_root);if(!directory_safe(path))return EINVAL;
    snprintf(path,sizeof(path),"%s/instances/%s",launch_root,selected_id);if(!directory_safe(path))return EINVAL;
    snprintf(path,sizeof(path),"%s/instances/%s/instance.ini",launch_root,selected_id);code=regular_text(path,meta,sizeof(meta));if(code)return code;
    if(!property(meta,"id",selected_id)||!property(meta,"minecraft","26.3")||!property(meta,"loader","vanilla"))return ENOTSUP;
    snprintf(path,sizeof(path),"%s/instances/%s/port263-instance.ini",launch_root,selected_id);code=regular_text(path,meta,sizeof(meta));if(code)return code;
    if(!property(meta,"schema","1")||!property(meta,"minecraft","26.3")||!property(meta,"nativeJava","25")||!property(meta,"freshProfile","true"))return EACCES;
    snprintf(game_directory,sizeof(game_directory),"%s/instances/%s/game",launch_root,selected_id);if(!directory_safe(game_directory))return EINVAL;
    snprintf(path,sizeof(path),"%s/launch.ticket",launch_root);if(unlink(path))return errno;transaction_claimed=true;return 0;
}
extern "C" const char* ali263_game_directory(){return game_directory;}
extern "C" int ali263_finish_transaction(int result){
    if(!transaction_claimed||!selected_id[0])return EINVAL;
    char path[640],active[128]={};snprintf(path,sizeof(path),"%s/active.lock",launch_root);int code=regular_text(path,active,sizeof(active));
    if(code!=ENOENT&&code)return code;
    if(!code){if(!property(active,"id",selected_id))return EACCES;if(unlink(path))return errno;}
    if(result){snprintf(path,sizeof(path),"%s/last-game-error.ini",launch_root);int fd=open(path,O_CREAT|O_TRUNC|O_WRONLY|O_NOFOLLOW,0600);if(fd<0)return errno;char text[80];int n=snprintf(text,sizeof(text),"code=%d\n",result);bool ok=write(fd,text,(size_t)n)==n&&!fsync(fd);int c=close(fd);if(!ok||c)return EIO;}
    transaction_claimed=false;return 0;
}
