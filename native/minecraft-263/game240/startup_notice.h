/* AliLauncher — created and maintained by AliHashemYT.
 * Bounded process-outcome notice. Native exit status is never changed or
 * confused with a verified title/gameplay result. No account data is stored.
 */
#pragma once
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <limits.h>
struct Ali240Notice {
    int code=0; unsigned phase=0,submitted=0,acknowledged=0;
    bool presentationEvidence=false;
};
inline bool ali240_number(const char* s,int* value,bool sign) {
    bool negative=*s=='-';if(negative){if(!sign)return false;++s;}
    if(!*s)return false;uint64_t n=0;
    for(;*s;++s){if(*s<'0'||*s>'9')return false;n=n*10+unsigned(*s-'0');if(n>uint64_t(INT_MAX)+unsigned(negative))return false;}
    *value=negative?(n==uint64_t(INT_MAX)+1?INT_MIN:-int(n)):int(n);return true;
}
inline bool ali240_read_notice(FILE* file,Ali240Notice* out) {
    if(!file||!out)return false;char bytes[256]={};size_t n=fread(bytes,1,sizeof(bytes)-1,file);
    if(ferror(file)||fgetc(file)!=EOF||memchr(bytes,0,n))return false;
    Ali240Notice v;unsigned fields=0;int schema=0;
    char* next=bytes;
    while(*next){char* line=next;char* end=strchr(line,'\n');if(end){*end=0;next=end+1;}else next=line+strlen(line);
        size_t count=strlen(line);if(count&&line[count-1]=='\r')line[count-1]=0;
        char* eq=strchr(line,'=');if(!eq)return false;*eq++=0;unsigned bit=0;int number=0;
        if(!strcmp(line,"code")){bit=1;if(!ali240_number(eq,&number,true))return false;v.code=number;}
        else if(!strcmp(line,"phase")){bit=2;if(!ali240_number(eq,&number,false)||number>10000)return false;v.phase=unsigned(number);}
        else if(!strcmp(line,"schema")){bit=4;if(!ali240_number(eq,&schema,false)||schema!=2)return false;}
        else if(!strcmp(line,"submitted")){bit=8;if(!ali240_number(eq,&number,false))return false;v.submitted=unsigned(number);}
        else if(!strcmp(line,"acknowledged")){bit=16;if(!ali240_number(eq,&number,false))return false;v.acknowledged=unsigned(number);}
        else return false;
        if(fields&bit)return false;fields|=bit;
    }
    if(fields==3)v.presentationEvidence=false;
    else if(fields==31&&schema==2&&v.acknowledged<=v.submitted)v.presentationEvidence=true;
    else return false;
    *out=v;return true;
}
inline int ali240_write_notice(char* text,size_t capacity,const Ali240Notice& v) {
    return snprintf(text,capacity,"code=%d\nphase=%u\nschema=2\nsubmitted=%u\nacknowledged=%u\n",v.code,v.phase,v.submitted,v.acknowledged);
}
inline bool ali240_notice_text(const Ali240Notice& v,char* text,size_t capacity) {
    if(v.code)snprintf(text,capacity,"Minecraft 26.3 stopped (code %d, startup gate %u). Native logs retained; existing worlds unchanged.",v.code,v.phase);
    else if(v.presentationEvidence&&!v.acknowledged)snprintf(text,capacity,"Minecraft 26.3 closed before its first displayed frame (native exit 0, startup gate %u). See retained graphics logs; existing worlds unchanged.",v.phase);
    else {if(capacity)text[0]=0;return false;}
    return true;
}
