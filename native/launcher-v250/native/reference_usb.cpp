// AliLauncher — created and maintained by AliHashemYT. Injected kernel boundary.
#include "usb_probe.h"
#include <stdio.h>
#include <stdlib.h>
static unsigned checks,opens,reads,closes;static int failureOpen,failureRead,failureClose,ambient,mode,retry;
static void check(bool ok){++checks;if(!ok){fprintf(stderr,"Native USB reference check %u failed\n",checks);exit(1);}}
static int open_(const char*p,int flags,uint32_t perms){++opens;check(p&&flags==(0x20000|0x100000|0x100)&&!perms);if(retry&&opens==1)return (int)0x80020004u;return failureOpen?failureOpen:31;}
static int read_(int fd,char*buffer,int n){++reads;check(fd==31&&n==4096);if(failureRead)return failureRead;if(mode==0)return 0;
 unsigned char good[16]={1,0,0,0,16,0,4,3,'a','b','c',0};memcpy(buffer,good,16);
 if(mode==2)buffer[4]=15;if(mode==3)buffer[7]=250;if(mode==4)buffer[11]='x';if(mode==5)buffer[9]='/';
 if(mode==6){buffer[4096]=0;return 4096;}if(mode==7)return 4097;return 16;}
static int close_(int fd){++closes;check(fd==31);return failureClose;}
static int error_(){return ambient;}
static void reset(){opens=reads=closes=0;failureOpen=failureRead=failureClose=ambient=mode=retry=0;}
int main(){AliUsb250Api api={open_,read_,close_,error_};
 reset();auto r=ali_usb250_probe("/usb0",api);check(r.accessible&&r.entries==0&&opens==1&&reads==1&&closes==1);
 reset();mode=1;r=ali_usb250_probe("/mnt/usb7",api);check(r.accessible&&r.entries==1);
 for(int n=2;n<=5;n++){reset();mode=n;r=ali_usb250_probe("/usb1",api);check(!r.accessible&&r.readCode==EPROTO&&closes==1);}
 for(int n=6;n<=7;n++){reset();mode=n;r=ali_usb250_probe("/usb2",api);check(!r.accessible&&r.readCode==EFAULT&&closes==1);}
 reset();failureOpen=(int)0x80020002u;r=ali_usb250_probe("/usb3",api);check(!r.accessible&&r.openCode==2&&reads==0&&closes==0);
 reset();failureOpen=-1;ambient=EACCES;r=ali_usb250_probe("/usb4",api);check(!r.accessible&&r.openCode==EACCES);
 reset();failureRead=(int)0x80020005u;r=ali_usb250_probe("/usb5",api);check(!r.accessible&&r.readCode==5&&closes==1);
 reset();failureClose=(int)0x80020009u;r=ali_usb250_probe("/usb6",api);check(!r.accessible&&r.closeCode==9);
 reset();retry=1;r=ali_usb250_probe("/usb0",api);check(r.accessible&&opens==2&&closes==1);
 reset();failureOpen=(int)0x80020004u;r=ali_usb250_probe("/usb0",api);check(!r.accessible&&opens==4&&closes==0);
 reset();r=ali_usb250_probe(nullptr,api);check(r.openCode==EINVAL&&opens==0);
 check(ali_usb250_error(-38,0)==EIO);check(ali_usb250_error(-1,0)==EIO);
 printf("{\"checks\":%u,\"status\":\"PC_kernel_boundary_fixture_passed_not_PS4\"}\n",checks);
}
