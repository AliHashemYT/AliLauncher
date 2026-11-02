// AliLauncher — created and maintained by AliHashemYT.
// Application-local configuration only. Never changes the PS4 system DNS.
#include "dns_config.h"
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <string.h>

static bool address(const char* text) {
    unsigned first=0;const char* start=text;
    for(int part=0;part<4;++part){
        const char* begin=text;unsigned value=0;
        while(*text>='0'&&*text<='9'){
            value=value*10+unsigned(*text++-'0');if(text-begin>3||value>255)return false;
        }
        if(text==begin||(text-begin>1&&*begin=='0'))return false;
        if(part==0)first=value;
        if(part<3){if(*text++!='.')return false;}else if(*text)return false;
    }
    return text-start<16&&first!=0&&first!=127&&first<224;
}
int ali_dns_parse(const char* text,size_t bytes,AliDnsConfig* result){
    if(!text||!result||bytes>512||memchr(text,0,bytes))return EINVAL;
    AliDnsConfig config={true,{0},{0}};char data[513];memcpy(data,text,bytes);data[bytes]=0;
    unsigned seen=0;char* line=data;
    while(line<data+bytes){
        char* end=strchr(line,'\n');char* next=end?end+1:data+bytes;if(end)*end=0;
        size_t length=strlen(line);if(length&&line[length-1]=='\r')line[--length]=0;
        if(length&&*line!='#'){
            char* value=strchr(line,'=');if(!value)return EINVAL;*value++=0;unsigned bit;
            if(!strcmp(line,"mode")){bit=1;if(strcmp(value,"system")&&strcmp(value,"custom"))return EINVAL;config.system=!strcmp(value,"system");}
            else if(!strcmp(line,"primary")){bit=2;if(strlen(value)>=sizeof config.primary)return EINVAL;strcpy(config.primary,value);}
            else if(!strcmp(line,"secondary")){bit=4;if(strlen(value)>=sizeof config.secondary)return EINVAL;strcpy(config.secondary,value);}
            else return EINVAL;
            if(seen&bit)return EINVAL;seen|=bit;
        }
        line=next;
    }
    if(!(seen&1))return EINVAL;
    if(config.system){if(*config.primary||*config.secondary)return EINVAL;}
    else if(!address(config.primary)||(*config.secondary&&(!address(config.secondary)||!strcmp(config.primary,config.secondary))))return EINVAL;
    *result=config;return 0;
}
#ifndef ALI_DNS_PARSE_ONLY
int ali_dns_read(const char* path,AliDnsConfig* result){
    struct stat info;if(lstat(path,&info))return errno;
    if(!S_ISREG(info.st_mode)||info.st_size<1||info.st_size>512)return EINVAL;
    int fd=open(path,O_RDONLY|O_NOFOLLOW);if(fd<0)return errno;
    if(fstat(fd,&info)||!S_ISREG(info.st_mode)){close(fd);return EINVAL;}
    char data[513];size_t used=0;int code=0;
    while(used<sizeof data){ssize_t n=read(fd,data+used,sizeof data-used);if(n<0){if(errno==EINTR)continue;code=errno;break;}if(!n)break;used+=size_t(n);}
    if(close(fd)&&!code)code=errno;
    return code?code:ali_dns_parse(data,used,result);
}
#endif
