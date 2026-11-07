// AliLauncher — created and maintained by AliHashemYT.
// Execute the actual checked map policy with hostile ABI-boundary fixtures.
#include "../../runtime-next251/usb_mount_policy.h"
#include <stdio.h>
#include <stdlib.h>
#include <initializer_list>
static unsigned checks,maps;static int mode;
static void check(bool ok){++checks;if(!ok){fprintf(stderr,"USB map check %u failed\n",checks);exit(1);}}
static int init(void*p){check(!p);return mode==1?-123:0;}
static int devices(uint32_t*ids,uint32_t*count){check(*count==8);ids[0]=0xf0000012;*count=1;
 if(mode==2)return -99;if(mode==3)*count=9;if(mode==4)ids[8]=42;if(mode==5)count[1]=42;
 if(mode==6){ids[1]=ids[0];*count=2;}return 0;}
static int map(uint32_t id,const char*sub,int flags,int unk,char*out,int*status){++maps;check(id==0xf0000012&&!sub[0]&&!flags&&!unk);*status=0;
 strcpy(out,"/usb0");if(mode==7)return -88;if(mode==8)*status=3;if(mode==9)strcpy(out,"/data/secret");
 if(mode==10)memset(out,'x',128);if(mode==11)out[128]=42;if(mode==12)status[1]=42;return 0;}
int main(){AliUsbMountApi251 api={init,devices,map};
 for(mode=0;mode<=12;mode++){maps=0;auto r=ali_usb_mount251(api);
  if(mode<=1)check(r.count==1&&r.devices[0].id==0xf0000012&&maps==1&&!r.devices[0].validationCode&&!strcmp(r.devices[0].path,"/usb0")&&r.initCode==(mode==1?-123:0));
  if(mode==2)check(r.listCode==-99&&!maps);
  if(mode==3)check(r.listCode==EOVERFLOW&&!maps);
  if(mode==4||mode==5)check(r.listCode==EFAULT&&!maps);
  if(mode==6)check(r.count==2&&maps==1&&r.devices[1].validationCode==EINVAL);
  if(mode==7)check(r.devices[0].mapCode==-88&&!r.devices[0].path[0]);
  if(mode==8)check(r.devices[0].status==3&&!r.devices[0].path[0]);
  if(mode==9||mode==10)check(r.devices[0].validationCode==EPROTO&&!r.devices[0].path[0]);
  if(mode==11||mode==12)check(r.devices[0].validationCode==EFAULT&&!r.devices[0].path[0]);
 }
 for(int n=0;n<8;n++){char p[16];snprintf(p,sizeof(p),"/usb%d",n);check(ali_usb_mount_path251(p));snprintf(p,sizeof(p),"/mnt/usb%d",n);check(ali_usb_mount_path251(p));}
 for(auto p:{"/usb8","/usb0/../data","/mnt/usb0/","/usb00","/data","/usb0\\x"})check(!ali_usb_mount_path251(p));
 auto missing=ali_usb_mount251({});check(missing.initCode==ENOSYS&&!missing.count);
 printf("{\"checks\":%u,\"status\":\"PC_storage_ABI_policy_passed_not_PS4\"}\n",checks);
}
