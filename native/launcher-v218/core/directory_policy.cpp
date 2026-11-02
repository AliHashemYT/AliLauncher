#include "directory_policy.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>
static char directory[256]="/data/ps4java/launcher/v1";
static char selected[48]={};
extern "C" const char* orbiscraft_java_directory(void){return directory;}
extern "C" int orbiscraft_directory_select(const char*id){
 if(!id||strncmp(id,"i-",2))return EINVAL;
 const size_t n=strnlen(id,48);if(n<3||n>47)return EINVAL;
 for(size_t i=2;i<n;i++)if(!((id[i]>='a'&&id[i]<='z')||(id[i]>='0'&&id[i]<='9')||id[i]=='-'))return EINVAL;
 if(selected[0])return strcmp(id,selected)?EBUSY:0;
 char next[sizeof(directory)];int length=snprintf(next,sizeof(next),"/data/ps4java/launcher/v1/instances/%s/game",id);
 if(length<0||static_cast<size_t>(length)>=sizeof(next))return ENAMETOOLONG;
 memcpy(directory,next,length+1);memcpy(selected,id,n+1);return 0;
}
