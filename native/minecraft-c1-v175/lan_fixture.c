#include "reference.h"
#include "declarations.h"
static unsigned checks,calls;static int fault,retry_once,last_option,last_len;static const char* thrown;
static void check(int ok,const char* why){++checks;if(!ok){fprintf(stderr,"FAIL %s (%u)\n",why,checks);exit(1);}}
jint fdval(JNIEnv* e,jobject f){(void)e;(void)f;return 77;}
void JNU_ThrowByName(JNIEnv* e,const char* type,const char* msg){(void)e;(void)msg;thrown=type;}
void JNU_ThrowByNameWithLastError(JNIEnv* e,const char* t,const char* m){JNU_ThrowByName(e,t,m);}
void JNU_ThrowByNameWithMessageAndLastError(JNIEnv* e,const char* t,const char* m){JNU_ThrowByName(e,t,m);}
jint handleSocketError(JNIEnv* e,jint error){errno=error;JNU_ThrowByName(e,"java/net/SocketException",NULL);return IOS_THROWN;}
jint convertReturnVal(JNIEnv* e,jint n,jboolean reading){(void)reading;return n>=0?n:errno==EAGAIN?IOS_UNAVAILABLE:errno==EINTR?IOS_INTERRUPTED:handleSocketError(e,errno);}
jlong convertLongReturnVal(JNIEnv* e,jlong n,jboolean r){return n>0?n:convertReturnVal(e,n,r);}
uint32_t ref_swap32(uint32_t v){return __builtin_bswap32(v);}
static int fail(void){if(fault){errno=fault;return 1;}return 0;}
int ref_connect(int fd,const struct sockaddr* a,socklen_t n){check(fd==77&&a->sa_len==n&&a->sa_family==AF_INET,"BSD disconnect sockaddr length/family");return fail()?-1:0;}
int ref_sendto(int fd,const void* p,size_t n,int flags,const struct sockaddr* a,socklen_t len){++calls;check(fd==77&&flags==0&&len==16&&a->sa_len==16&&a->sa_family==AF_INET,"BSD send sockaddr initialized");check(n<=MAX_PACKET_LEN&&n>=3&&!memcmp(p,"lan",3),"send payload/cap");return fail()?-1:(int)n;}
int ref_recvfrom(int fd,void* p,size_t n,int flags,struct sockaddr* a,socklen_t* len){++calls;check(fd==77&&flags==0&&n>=3&&n<=MAX_PACKET_LEN&&*len==sizeof(SOCKETADDRESS),"bounded receive capacity");if(retry_once){retry_once=0;errno=ECONNREFUSED;return -1;}if(fail())return -1;memcpy(p,"lan",3);struct sockaddr_in sa={0};sa.sin_len=16;sa.sin_family=AF_INET;memcpy(a,&sa,16);*len=16;return 3;}
int ref_recv(int fd,void* p,size_t n,int flags){(void)fd;(void)flags;if(fail())return -1;check(n>=3,"read capacity");memcpy(p,"udp",3);return 3;}
int ref_send(int fd,const void* p,size_t n,int flags){(void)fd;(void)p;(void)flags;return fail()?-1:(int)n;}
long long ref_recvmsg(int fd,struct msghdr* m,int f){(void)fd;(void)f;check(!m->msg_name&&!m->msg_control&&m->msg_iovlen<=IOV_MAX,"zero initialized readv msghdr");return fail()?-1:3;}
long long ref_sendmsg(int fd,const struct msghdr* m,int f){(void)fd;(void)f;check(!m->msg_name&&!m->msg_control&&m->msg_iovlen<=IOV_MAX,"zero initialized writev msghdr");return fail()?-1:3;}
int ref_setsockopt(int fd,int level,int option,const void* p,socklen_t n){(void)level;check(fd==77&&p&&n>0,"bounded multicast option");last_option=option;last_len=n;return fail()?-1:0;}
int ref_getsockopt(int fd,int level,int option,void* p,socklen_t* n){(void)level;(void)option;check(fd==77&&p&&*n==4,"interface option size");if(fail())return -1;*(uint32_t*)p=ref_swap32(0x7f000001);return 0;}
long long ref_readv(int fd,const struct iovec* v,int n){check(fd==77&&n>0&&n<=IOV_MAX&&v[0].iov_len==3,"BSD readv datagram vectors");return fail()?-1:3;}
long long ref_writev(int fd,const struct iovec* v,int n){check(fd==77&&n>0&&n<=IOV_MAX&&v[0].iov_len==3,"BSD writev datagram vectors");return fail()?-1:3;}
int main(void){
 check(Java_sun_nio_ch_NativeSocketAddress_AFINET(NULL,NULL)==2,"AF_INET2");check(Java_sun_nio_ch_NativeSocketAddress_AFINET6(NULL,NULL)==28,"AF_INET6_28");
 check(Java_sun_nio_ch_NativeSocketAddress_sizeofSockAddr4(NULL,NULL)==16,"IPv4 width");check(Java_sun_nio_ch_NativeSocketAddress_sizeofSockAddr6(NULL,NULL)==28,"IPv6 width");
 check(Java_sun_nio_ch_NativeSocketAddress_sizeofFamily(NULL,NULL)==1&&Java_sun_nio_ch_NativeSocketAddress_offsetFamily(NULL,NULL)==1,"BSD one-byte family after length");
 check(Java_sun_nio_ch_NativeSocketAddress_offsetSin4Port(NULL,NULL)==2&&Java_sun_nio_ch_NativeSocketAddress_offsetSin4Addr(NULL,NULL)==4,"IPv4 offsets");
 check(Java_sun_nio_ch_NativeSocketAddress_offsetSin6Port(NULL,NULL)==2&&Java_sun_nio_ch_NativeSocketAddress_offsetSin6Addr(NULL,NULL)==8&&Java_sun_nio_ch_NativeSocketAddress_offsetSin6ScopeId(NULL,NULL)==24&&Java_sun_nio_ch_NativeSocketAddress_offsetSin6FlowInfo(NULL,NULL)==4,"IPv6 offsets");
 char buffer[16]="lan";SOCKETADDRESS address={0};address.sa4.sin_family=AF_INET;
 jlong b=ptr_to_jlong(buffer),a=ptr_to_jlong(&address);
 check(Java_sun_nio_ch_DatagramChannelImpl_send0(NULL,NULL,NULL,b,3,a,16)==3&&address.sa.sa_len==0,"send copies target without mutating Java buffer");
 unsigned before=calls;thrown=NULL;check(Java_sun_nio_ch_DatagramChannelImpl_send0(NULL,NULL,NULL,b,3,a,15)==IOS_THROWN&&thrown&&calls==before,"invalid address rejected before syscall");
 for(int i=0;i<3;i++){fault=i==0?EAGAIN:i==1?EINTR:ECONNREFUSED;thrown=NULL;int r=Java_sun_nio_ch_DatagramChannelImpl_send0(NULL,NULL,NULL,b,3,a,16);check(r==(i==0?IOS_UNAVAILABLE:i==1?IOS_INTERRUPTED:IOS_THROWN),"send error category preserved");if(i==2)check(thrown&&strstr(thrown,"PortUnreachableException"),"connected UDP refusal");}
 fault=0;retry_once=1;check(Java_sun_nio_ch_DatagramChannelImpl_receive0(NULL,NULL,NULL,b,16,a,JNI_FALSE)==3&&!memcmp(buffer,"lan",3)&&address.sa.sa_len==16,"unconnected receive retries refusal then receives");
 fault=ECONNREFUSED;thrown=NULL;check(Java_sun_nio_ch_DatagramChannelImpl_receive0(NULL,NULL,NULL,b,16,a,JNI_TRUE)==IOS_THROWN&&thrown,"connected receive propagates refusal");
 fault=EADDRNOTAVAIL;thrown=NULL;Java_sun_nio_ch_DatagramChannelImpl_disconnect0(NULL,NULL,NULL,JNI_FALSE);check(!thrown,"BSD disconnect address-not-available accepted");fault=0;
 check(Java_sun_nio_ch_DatagramDispatcher_read0(NULL,NULL,NULL,b,16)==3&&!memcmp(buffer,"udp",3),"dispatcher receives payload");
 check(Java_sun_nio_ch_DatagramDispatcher_write0(NULL,NULL,NULL,b,3)==3,"dispatcher writes payload");
 struct iovec iov={buffer,3};check(Java_sun_nio_ch_DatagramDispatcher_readv0(NULL,NULL,NULL,ptr_to_jlong(&iov),1)==3,"vector receive");check(Java_sun_nio_ch_DatagramDispatcher_writev0(NULL,NULL,NULL,ptr_to_jlong(&iov),1)==3,"vector send");
 Java_sun_nio_ch_Net_setInterface4(NULL,NULL,NULL,0x7f000001);check(last_option==IP_MULTICAST_IF&&last_len==4,"IPv4 multicast interface");check(Java_sun_nio_ch_Net_getInterface4(NULL,NULL,NULL)==0x7f000001,"IPv4 interface byte order");
 check(Java_sun_nio_ch_Net_joinOrDrop4(NULL,NULL,JNI_TRUE,NULL,0xe00000fb,0,0)==0&&last_option==IP_ADD_MEMBERSHIP,"join IPv4 multicast");check(Java_sun_nio_ch_Net_joinOrDrop4(NULL,NULL,JNI_FALSE,NULL,0xe00000fb,0,0)==0&&last_option==IP_DROP_MEMBERSHIP,"leave IPv4 multicast");
 fault=EACCES;thrown=NULL;Java_sun_nio_ch_Net_setInterface4(NULL,NULL,NULL,0);check(thrown!=NULL,"multicast permission failure propagated");
 printf("LAN_REFERENCE_PASS checks=%u symbols=30 OS_injected=1 consoleTested=0\n",checks);return 0;
}
