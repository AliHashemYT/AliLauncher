// AliLauncher — created and maintained by AliHashemYT.
// Original kernel-bound USB diagnostics. Desktop fixtures are not console proof.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>

struct AliUsb251Api {int (*open)(const char*,int,uint32_t);int (*read)(int,char*,int);int (*close)(int);int (*error)();};
struct AliUsb251Result {int openCode,readCode,closeCode;unsigned entries;bool accessible;unsigned childEntries;};
static int ali_usb251_error(int code,int ambient){
 uint32_t c=(uint32_t)code;
 if((c&0xffff0000u)==0x80020000u&&(c&0xffffu))return int(c&0xffffu);
 if(code==-1&&ambient>0&&ambient<4096)return ambient;
 return EIO;
}
static int ali_usb251_records(const unsigned char*data,size_t bytes,unsigned*entries,unsigned*children){
 *entries=0;
 *children=0;
 for(size_t at=0;at<bytes;){
  if(bytes-at<8)return EPROTO;
  uint32_t inode;uint16_t size;memcpy(&inode,data+at,4);memcpy(&size,data+at+4,2);
  unsigned names=data[at+7];
  if(size<8||(size&3)||size>bytes-at)return EPROTO;
  if(inode){
   if(!names||names+9u>size||data[at+8+names]!=0)return EPROTO;
   for(unsigned i=0;i<names;i++)if(!data[at+8+i]||data[at+8+i]=='/')return EPROTO;
   ++*entries;
   if(!((names==1&&data[at+8]=='.')||(names==2&&data[at+8]=='.'&&data[at+9]=='.')))++*children;
  }
  at+=size;
 }
 return 0;
}
static AliUsb251Result ali_usb251_probe(const char*path,AliUsb251Api api){
 AliUsb251Result r={};
 if(!path||path[0]!='/'||!api.open||!api.read||!api.close||!api.error){r.openCode=EINVAL;return r;}
 // Bound directory-descriptor calls use the actual public BSD flags checked
 // by the target translation unit, never desktop flag values.
 int fd=-1;
 for(unsigned n=0;n<4;n++){fd=api.open(path,0x20000|0x100000|0x100,0);if(fd>=0)break;r.openCode=ali_usb251_error(fd,api.error());if(r.openCode!=EINTR)break;}
 if(fd<0)return r;
 r.openCode=0;
 struct {uint64_t before;unsigned char data[4096];uint64_t after;} buffer={};
 const uint64_t guard=UINT64_C(0x250b73912a87e90d);buffer.before=buffer.after=guard;
 // An initial batch containing only "." and ".." is not end-of-directory.
 // Empty media and an app placeholder are distinguishable only if the
 // storage service confirms the mount or an actual child is available.
 for(unsigned page=0;page<128;++page){
  int bytes=-1;
  for(unsigned attempt=0;attempt<4;++attempt){
   bytes=api.read(fd,(char*)buffer.data,sizeof(buffer.data));
   if(bytes>=0)break;
   r.readCode=ali_usb251_error(bytes,api.error());
   if(r.readCode!=EINTR)break;
  }
  if(bytes<0)break;
  r.readCode=0;
  if(size_t(bytes)>sizeof(buffer.data)||buffer.before!=guard||buffer.after!=guard){r.readCode=EFAULT;break;}
  if(!bytes)break;
  unsigned entries=0,children=0;
  r.readCode=ali_usb251_records(buffer.data,size_t(bytes),&entries,&children);
  if(r.readCode)break;
  r.entries+=entries;r.childEntries+=children;
  if(children)break;
  if(page==127)r.readCode=EOVERFLOW;
 }
 int closed=api.close(fd);if(closed)r.closeCode=ali_usb251_error(closed,api.error());
 r.accessible=!r.openCode&&!r.readCode&&!r.closeCode;
 return r;
}
