#include "shared_capability.h"
#include <errno.h>
#include <string.h>
#include <algorithm>
namespace account_shared {
struct Header {char magic[8];uint32_t version,length;int64_t created,expires;};
static_assert(sizeof(Header)==32,"Shared account frame ABI");
void erase(void*data,size_t bytes){volatile unsigned char*p=(volatile unsigned char*)data;while(bytes--)*p++=0;}
bool validName(const std::string&name){
 const std::string prefix="/orbiscraft-188-";
 if(name.size()!=prefix.size()+32||name.compare(0,prefix.size(),prefix))return false;
 for(size_t n=prefix.size();n<name.size();n++)if(!((name[n]>='0'&&name[n]<='9')||(name[n]>='a'&&name[n]<='f')))return false;
 return true;
}
static int mapped(const AccountSharedOps&o,int fd,void*&page){int c=o.validate(fd,pageBytes);if(c)return c;int result=o.map(fd,pageBytes,&page);return result?result:page?0:EIO;}
int discard(const AccountSharedOps&o,const std::string&name){
 if(!validName(name))return EINVAL;
 int fd=o.open(name.c_str(),false);if(fd<0)return -fd;
 void*page=nullptr;int code=mapped(o,fd,page);
 if(!code){code=o.unlink(name.c_str());erase(page,pageBytes);int c=o.unmap(page,pageBytes);if(!code)code=c;}
 int c=o.close(fd);return code?code:c;
}
int prepare(const AccountSharedOps&o,const std::vector<unsigned char>&payload,std::string&name){
 if(payload.empty()||payload.size()>maxPayload)return EINVAL;
 name.clear();unsigned char random[16]={};int code=o.random(random,sizeof(random));if(code)return code;
 const char*hex="0123456789abcdef";std::string candidate="/orbiscraft-188-";for(unsigned char b:random){candidate+=hex[b>>4];candidate+=hex[b&15];}erase(random,sizeof(random));
 int fd=o.open(candidate.c_str(),true);if(fd<0)return -fd;
 code=o.resize(fd,pageBytes);void*page=nullptr;if(!code)code=mapped(o,fd,page);
 if(!code){erase(page,pageBytes);int64_t now=o.now();Header h={{'O','A','C','1','8','8',0,0},1,(uint32_t)payload.size(),now,now+120};memcpy(page,&h,sizeof(h));memcpy((unsigned char*)page+sizeof(h),payload.data(),payload.size());code=o.unmap(page,pageBytes);}
 int c=o.close(fd);if(!code)code=c;
 // Re-open by name before releasing launcher resources; descriptors are never inherited.
 if(!code){fd=o.open(candidate.c_str(),false);if(fd<0)code=-fd;else{page=nullptr;code=mapped(o,fd,page);if(!code){Header h;memcpy(&h,page,sizeof(h));if(h.length!=payload.size()||memcmp((unsigned char*)page+sizeof(h),payload.data(),payload.size()))code=EPROTO;c=o.unmap(page,pageBytes);if(!code)code=c;}c=o.close(fd);if(!code)code=c;}}
 if(code){discard(o,candidate);o.unlink(candidate.c_str());return code;}
 name=candidate;return 0;
}
int receive(const AccountSharedOps&o,const std::string&name,std::vector<unsigned char>&payload){
 erase(payload.data(),payload.size());payload.clear();
 if(!validName(name))return EINVAL;
 int fd=o.open(name.c_str(),false);if(fd<0)return -fd;
 void*page=nullptr;int code=mapped(o,fd,page);
 if(!code){
  // Unlink before reading, so a replay cannot open this object by name.
  code=o.unlink(name.c_str());Header h={};memcpy(&h,page,sizeof(h));int64_t now=o.now();
  if(!code&&(memcmp(h.magic,"OAC188\0",7)||h.version!=1||!h.length||h.length>maxPayload||h.created>now||h.expires<now||h.expires-h.created!=120))code=EPROTO;
  if(!code){erase(payload.data(),payload.size());payload.assign((unsigned char*)page+sizeof(h),(unsigned char*)page+sizeof(h)+h.length);}
  erase(page,pageBytes);int c=o.unmap(page,pageBytes);if(!code)code=c;
 }
 int c=o.close(fd);if(!code)code=c;
 if(code){erase(payload.data(),payload.size());payload.clear();}
 return code;
}
}
