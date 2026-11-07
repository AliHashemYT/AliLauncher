// AliLauncher — created and maintained by AliHashemYT.
// Independent checked adapter to publicly described USB storage entry points.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>
struct AliUsbMountApi251 {int (*init)(void*);int (*devices)(uint32_t*,uint32_t*);int (*map)(uint32_t,const char*,int,int,char*,int*);};
struct AliUsbMountResult251 {int initCode,listCode;unsigned count;struct Device{uint32_t id;int mapCode,status,validationCode;char path[128];}devices[8];};
static bool ali_usb_mount_path251(const char*p){
 if(!p)return false;size_t n=strnlen(p,128);if(n>=128)return false;
 return (n==5&&!memcmp(p,"/usb",4)&&p[4]>='0'&&p[4]<='7')||(n==9&&!memcmp(p,"/mnt/usb",8)&&p[8]>='0'&&p[8]<='7');
}
static AliUsbMountResult251 ali_usb_mount251(AliUsbMountApi251 api,void(*stage)(const char*,uint32_t,int)=nullptr){
 AliUsbMountResult251 r={};if(!api.init||!api.devices||!api.map){r.initCode=ENOSYS;return r;}
 if(stage)stage("storage-init-begin",0,0);r.initCode=api.init(nullptr);if(stage)stage("storage-init-return",0,r.initCode);
 // Device enumeration still runs if the module reports already initialized;
 // the actual result, not a guessed success code, determines the next stage.
 const uint64_t guard=UINT64_C(0x25128aac6de073b9);
 struct{uint64_t before;uint32_t ids[8];uint64_t after;}list={guard,{},guard};
 struct{uint64_t before;uint32_t count,pad;uint64_t after;}count={guard,8,0,guard};
 if(stage)stage("storage-list-begin",0,0);r.listCode=api.devices(list.ids,&count.count);if(stage)stage("storage-list-return",count.count,r.listCode);
 if(list.before!=guard||list.after!=guard||count.before!=guard||count.after!=guard||count.pad){r.listCode=EFAULT;return r;}
 if(r.listCode)return r;if(count.count>8){r.listCode=EOVERFLOW;return r;}
 r.count=count.count;
 for(unsigned i=0;i<r.count;i++){
  auto&d=r.devices[i];d.id=list.ids[i];d.status=-1;
  bool repeated=false;for(unsigned j=0;j<i;j++)if(list.ids[j]==d.id)repeated=true;
  // Device IDs are opaque values supplied by the storage module, not mount
  // indexes. Restrict the returned mount path, never guess the ID range.
  if(repeated){d.validationCode=EINVAL;continue;}
  struct{uint64_t before;char path[128];uint64_t after;}mapped={guard,{},guard};
  struct{uint64_t before;int value,pad;uint64_t after;}status={guard,-1,0,guard};
  // Map storage into the application's view, not a raw-device mount/format.
  if(stage)stage("storage-map-begin",d.id,0);d.mapCode=api.map(d.id,"",0,0,mapped.path,&status.value);d.status=status.value;if(stage)stage("storage-map-return",d.id,d.mapCode);
  if(mapped.before!=guard||mapped.after!=guard||status.before!=guard||status.after!=guard||status.pad){d.validationCode=EFAULT;continue;}
  if(!d.mapCode&&!d.status){if(!ali_usb_mount_path251(mapped.path)){d.validationCode=EPROTO;continue;}memcpy(d.path,mapped.path,sizeof(d.path));}
 }
 return r;
}
