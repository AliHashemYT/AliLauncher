#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <initializer_list>
#include "reference_net.h"
#include "sun_nio_ch_SocketDispatcher.h"
#include "sun_nio_ch_FileDispatcherImpl.h"
namespace {
int checks,fail_op,fail_errno,closes,last_closed,accept_aborts,accept_calls;
int poll_result=1,poll_flags=POLLIN,poll_timeout,option_error,io_mode,setsock_calls;
enum Op { None,Socket,SetOption,Bind,Listen,Connect,Accept,Local,Remote,Shutdown,Poll,GetOption };
void check(bool value,const char* text){if(!value){fprintf(stderr,"FAIL %s checks=%d\n",text,checks);exit(30);}++checks;}
int error(int op){if(fail_op==op){errno=fail_errno;return -1;}return 0;}
void clear(){fail_op=0;fail_errno=0;closes=0;last_closed=-1;accept_aborts=0;accept_calls=0;option_error=0;poll_result=1;poll_flags=POLLIN;io_mode=0;setsock_calls=0;}
void thrown(JNIEnv* e,const char* type,int expected_errno=0){
 auto x=e->ExceptionOccurred();check(x!=nullptr,"actual pending exception");e->ExceptionClear();
 auto c=e->FindClass(type);check(c && e->IsInstanceOf(x,c),"actual exception category");
 if(expected_errno){auto m=e->GetMethodID(c,"getMessage","()Ljava/lang/String;");auto t=(jstring)e->CallObjectMethod(x,m);
  auto bytes=e->GetStringUTFChars(t,0);char wanted[40];snprintf(wanted,sizeof(wanted),"errno=%d",expected_errno);
  check(bytes && strstr(bytes,wanted),"precise original BSD errno");e->ReleaseStringUTFChars(t,bytes);e->DeleteLocalRef(t);}
 e->DeleteLocalRef(c);e->DeleteLocalRef(x);
}
void address(const sockaddr* p,unsigned length,int port=32123){
 check(length==16 && p && p->sa_family==AF_INET,"BSD sockaddr width and family");
 auto a=(const sockaddr_in*)p;check(a->sin_len==16 && ref_swap16(a->sin_port)==port && ref_swap32(a->sin_addr.s_addr)==0x7f000001,"length, network byte order, port and IPv4 bytes");
}
void fill(sockaddr* p,socklen_t* n){
 check(p && n && *n==sizeof(SOCKETADDRESS),"bounded socket address capacity");
 sockaddr_in a{};a.sin_len=16;a.sin_family=AF_INET;a.sin_port=ref_swap16(443);a.sin_addr.s_addr=ref_swap32(0x7f020304);
 memcpy(p,&a,sizeof(a));*n=sizeof(a);
}
int64_t transfer(void* p,size_t size){
 if(io_mode==1)return 0;
 if(io_mode>=2 && io_mode<=6){errno=io_mode==2?EAGAIN:io_mode==3?EINTR:io_mode==4?ECONNRESET:io_mode==5?EPIPE:EIO;return -1;}
 if(io_mode==7)return INT64_C(0x100000007);
 size_t n=size<3?size:3;if(p && n)memcpy(p,"tcp",n);return n;
}
void throw_type(JNIEnv* e,const char* type,const char* text){auto c=e->FindClass(type);if(c){e->ThrowNew(c,text);e->DeleteLocalRef(c);}}
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowByName(JNIEnv* e,const char* type,const char* text){throw_type(e,type,text);}
extern "C" JNIEXPORT void JNICALL JNU_ThrowNullPointerException(JNIEnv* e,const char* text){throw_type(e,"java/lang/NullPointerException",text);}
extern "C" JNIEXPORT void JNICALL JNU_ThrowOutOfMemoryError(JNIEnv* e,const char* text){throw_type(e,"java/lang/OutOfMemoryError",text);}
extern "C" JNIEXPORT void JNICALL JNU_ThrowByNameWithLastError(JNIEnv* e,const char* type,const char* text){
 int saved=errno;char message[220];snprintf(message,sizeof(message),"%s errno=%d",text?text:"",saved);throw_type(e,type,message);}
extern "C" JNIEXPORT void JNICALL JNU_ThrowByNameWithMessageAndLastError(JNIEnv* e,const char* type,const char* text){JNU_ThrowByNameWithLastError(e,type,text);}
extern "C" JNIEXPORT void JNICALL JNU_ThrowIOExceptionWithLastError(JNIEnv* e,const char* text){JNU_ThrowByNameWithLastError(e,"java/io/IOException",text);}
extern "C" jint ipv4_available(){return 1;}
extern "C" jint ipv6_available(){return 0;}
extern "C" jint reuseport_available(){return 0;}
extern "C" jint fdval(JNIEnv* e,jobject fd){auto c=e->GetObjectClass(fd);auto f=e->GetFieldID(c,"fd","I");int v=e->GetIntField(fd,f);e->DeleteLocalRef(c);return v;}
extern "C" void setfdval(JNIEnv* e,jobject fd,jint value){auto c=e->GetObjectClass(fd);auto f=e->GetFieldID(c,"fd","I");e->SetIntField(fd,f,value);e->DeleteLocalRef(c);}
extern "C" uint16_t ref_swap16(uint16_t v){return (uint16_t)((v>>8)|(v<<8));}
extern "C" uint32_t ref_swap32(uint32_t v){return ((v&0xff)<<24)|((v&0xff00)<<8)|((v>>8)&0xff00)|(v>>24);}
extern "C" int ref_socket(int domain,int type,int protocol){check(domain==AF_INET && type==SOCK_STREAM && protocol==0,"actual IPv4 stream creation");return error(Socket)<0?-1:70;}
extern "C" int ref_setsockopt(int fd,int level,int option,const void* p,socklen_t n){++setsock_calls;
 check(fd==70 && level==SOL_SOCKET && option==SO_REUSEADDR && n==4 && *(const int*)p==1,"server reuse option actual values");return error(SetOption);}
extern "C" int ref_close(int fd){++closes;last_closed=fd;errno=EBADF;return -1;}
extern "C" int ref_bind(int fd,const sockaddr* p,socklen_t n){check(fd==70,"bind descriptor");address(p,n);return error(Bind);}
extern "C" int ref_listen(int fd,int backlog){check(fd==70 && backlog==4,"listen arguments");return error(Listen);}
extern "C" int ref_connect(int fd,const sockaddr* p,socklen_t n){check(fd==70,"connect descriptor");address(p,n);return error(Connect);}
extern "C" int ref_accept(int fd,sockaddr* p,socklen_t* n){++accept_calls;check(fd==70,"accept descriptor");
 if(accept_aborts){--accept_aborts;errno=ECONNABORTED;return -1;}if(error(Accept)<0)return -1;fill(p,n);return 71;}
extern "C" int ref_getsockname(int fd,sockaddr* p,socklen_t* n){check(fd==70,"local descriptor");if(error(Local)<0)return -1;fill(p,n);return 0;}
extern "C" int ref_getpeername(int fd,sockaddr* p,socklen_t* n){check(fd==70,"remote descriptor");if(error(Remote)<0)return -1;fill(p,n);return 0;}
extern "C" int ref_getsockopt(int fd,int level,int option,void* p,socklen_t* n){
 check(fd==70 && level==SOL_SOCKET && option==SO_ERROR && n && *n==4,"connect socket error query");
 if(error(GetOption)<0)return -1;*(int*)p=option_error;*n=4;return 0;}
extern "C" int ref_shutdown(int fd,int how){check(fd==70 && (how==SHUT_RD||how==SHUT_WR||how==SHUT_RDWR),"shutdown direction");return error(Shutdown);}
extern "C" int ref_poll(pollfd* p,unsigned long n,int timeout){check(p && n==1 && p->fd==70,"single socket polling");poll_timeout=timeout;
 check(p->revents==0,"poll output preinitialized");if(error(Poll)<0)return -1;p->revents=(short)poll_flags;return poll_result;}
extern "C" int64_t ref_read(int fd,void* p,size_t n){check(fd==70,"read descriptor");return transfer(p,n);}
extern "C" int64_t ref_readv(int fd,const iovec* p,int n){check(fd==70 && n==1 && p && p->iov_len==5,"scatter read structure");return transfer(p->iov_base,p->iov_len);}
extern "C" int64_t ref_writev(int fd,const iovec* p,int n){check(fd==70 && n==1 && p && p->iov_len==5,"gather write structure");return transfer(nullptr,p->iov_len);}
int main(int argc,char** argv){
 check(argc==3,"JVM and source class paths");auto m=LoadLibraryA(argv[1]);check(m!=nullptr,"load actual JVM");
 auto create=(jint(JNICALL*)(JavaVM**,void**,void*))GetProcAddress(m,"JNI_CreateJavaVM");check(create!=nullptr,"JNI export");
 char option[4096];snprintf(option,sizeof(option),"--patch-module=java.base=%s",argv[2]);JavaVMOption opts[]={{option,nullptr}};
 JavaVMInitArgs args{};args.version=JNI_VERSION_1_8;args.nOptions=1;args.options=opts;JavaVM* vm=nullptr;JNIEnv* e=nullptr;
 check(create(&vm,(void**)&e,&args)==0,"real VM with exact source address bytes");
 Java_sun_nio_ch_Net_initIDs(e,0);check(!e->ExceptionCheck(),"actual old Net initializer and real address field caches");
 check(sizeof(sockaddr_in)==16 && sizeof(sockaddr_in6)==28 && sizeof(SOCKETADDRESS)==28 && offsetof(sockaddr_in,sin_family)==1,"extracted SDK address layout");
 auto inet=e->NewObject(ia4_class,ia4_ctrID);check(inet!=nullptr,"actual source Inet4Address");setInetAddress_addr(e,inet,0x7f000001);
 struct Guard {uint64_t before;SOCKETADDRESS sa;uint64_t after;} guard{};guard.before=guard.after=UINT64_C(0x1122334455667788);
 int size=0;check(NET_InetAddressToSockaddr(e,inet,32123,&guard.sa,&size,JNI_FALSE)==0,"real source address conversion");address(&guard.sa.sa,size);
 check(guard.before==guard.after && guard.before==UINT64_C(0x1122334455667788),"address output canaries");
 int port=0;auto round=NET_SockaddrToInetAddress(e,&guard.sa,&port);check(round && port==32123 && getInetAddress_addr(e,round)==0x7f000001,"actual roundtrip Java address");
 auto fc=e->FindClass("java/io/FileDescriptor");auto ctor=e->GetMethodID(fc,"<init>","()V");auto fd=e->NewObject(fc,ctor);setfdval(e,fd,70);
 clear();check(!Java_sun_nio_ch_Net_isIPv6Available0(e,0) && !Java_sun_nio_ch_Net_isReusePortAvailable0(e,0),"reuse existing availability policy");
 check(Java_sun_nio_ch_Net_socket0(e,0,JNI_FALSE,JNI_TRUE,JNI_FALSE,JNI_FALSE)==70 && closes==0,"client socket ownership");
 clear();check(Java_sun_nio_ch_Net_socket0(e,0,JNI_FALSE,JNI_TRUE,JNI_TRUE,JNI_FALSE)==70 && setsock_calls==1,"server reuse");
 clear();fail_op=Socket;fail_errno=EMFILE;check(Java_sun_nio_ch_Net_socket0(e,0,0,1,0,0)==-5 && closes==0,"failed create owns no descriptor");thrown(e,"java/net/SocketException",EMFILE);
 clear();fail_op=SetOption;fail_errno=EACCES;check(Java_sun_nio_ch_Net_socket0(e,0,0,1,1,0)==-1 && closes==1 && last_closed==70,"failed server option closes socket");thrown(e,"java/net/SocketException",EACCES);
 clear();Java_sun_nio_ch_Net_bind0(e,0,fd,0,0,inet,32123);check(!e->ExceptionCheck(),"actual bind conversion/forwarding");
 fail_op=Bind;fail_errno=EADDRINUSE;Java_sun_nio_ch_Net_bind0(e,0,fd,0,0,inet,32123);thrown(e,"java/net/BindException",EADDRINUSE);
 clear();Java_sun_nio_ch_Net_listen(e,0,fd,4);check(!e->ExceptionCheck(),"listen succeeds");fail_op=Listen;fail_errno=EIO;Java_sun_nio_ch_Net_listen(e,0,fd,4);thrown(e,"java/net/SocketException",EIO);
 clear();check(Java_sun_nio_ch_Net_connect0(e,0,0,fd,inet,32123)==1,"connect success");
 for(int err:{EINPROGRESS,EINTR,ECONNREFUSED,ETIMEDOUT,EHOSTUNREACH,EACCES}){
  fail_op=Connect;fail_errno=err;int v=Java_sun_nio_ch_Net_connect0(e,0,0,fd,inet,32123);
  if(err==EINPROGRESS||err==EINTR)check(v==(err==EINTR?-3:-2) && !e->ExceptionCheck(),"pending/interrupted connect");
  else {check(v==-5,"connect error status");thrown(e,err==EHOSTUNREACH?"java/net/NoRouteToHostException":err==EACCES?"java/net/BindException":"java/net/ConnectException",err);}
 }
 auto isa=e->FindClass("java/net/InetSocketAddress");auto out=e->NewObjectArray(1,isa,nullptr);auto accepted=e->NewObject(fc,ctor);
 clear();setfdval(e,accepted,-1);accept_aborts=2;check(Java_sun_nio_ch_Net_accept(e,0,fd,accepted,out)==1 && accept_calls==3 && fdval(e,accepted)==71,"aborted connections retried and actual fd published");
 auto peer=e->GetObjectArrayElement(out,0);auto getport=e->GetMethodID(isa,"getPort","()I");check(peer && e->CallIntMethod(peer,getport)==443,"real accepted InetSocketAddress");
 for(int err:{EAGAIN,EINTR,EIO}){clear();setfdval(e,accepted,-1);fail_op=Accept;fail_errno=err;int v=Java_sun_nio_ch_Net_accept(e,0,fd,accepted,out);
  check(v==(err==EAGAIN?-2:err==EINTR?-3:-5) && fdval(e,accepted)==-1 && closes==0,"failed accept does not publish or close unrelated fd");if(err==EIO)thrown(e,"java/io/IOException",err);}
 clear();setfdval(e,accepted,-1);auto empty=e->NewObjectArray(0,isa,nullptr);
 check(Java_sun_nio_ch_Net_accept(e,0,fd,accepted,empty)==-5 && closes==1 && last_closed==71,"address-array publication failure closes accepted fd once");thrown(e,"java/lang/ArrayIndexOutOfBoundsException");
 check(fdval(e,accepted)==-1,"failed accept retains unpublished descriptor");
 clear();check(Java_sun_nio_ch_Net_localPort(e,0,fd)==443 && Java_sun_nio_ch_Net_remotePort(e,0,fd)==443,"local/remote ports");
 auto local=Java_sun_nio_ch_Net_localInetAddress(e,0,fd);auto remote=Java_sun_nio_ch_Net_remoteInetAddress(e,0,fd);
 check(local && remote && getInetAddress_addr(e,local)==0x7f020304 && getInetAddress_addr(e,remote)==0x7f020304,"local/remote Java addresses");
 fail_op=Local;fail_errno=ECONNRESET;check(Java_sun_nio_ch_Net_localPort(e,0,fd)==0 && !e->ExceptionCheck(),"BSD reset local-port fallback");
 auto zero=Java_sun_nio_ch_Net_localInetAddress(e,0,fd);check(zero && getInetAddress_addr(e,zero)==0 && !e->ExceptionCheck(),"BSD reset wildcard fallback");
 fail_errno=EIO;check(Java_sun_nio_ch_Net_localPort(e,0,fd)==-1,"local hard failure");thrown(e,"java/net/SocketException",EIO);
 clear();fail_op=Remote;fail_errno=EIO;check(Java_sun_nio_ch_Net_remotePort(e,0,fd)==-5,"remote hard failure");thrown(e,"java/net/SocketException",EIO);
 for(int how:{0,1,2}){clear();Java_sun_nio_ch_Net_shutdown(e,0,fd,how);check(!e->ExceptionCheck(),"shutdown success");}
 fail_op=Shutdown;fail_errno=ENOTCONN;Java_sun_nio_ch_Net_shutdown(e,0,fd,1);check(!e->ExceptionCheck(),"shutdown not-connected tolerated");
 fail_errno=EIO;Java_sun_nio_ch_Net_shutdown(e,0,fd,1);thrown(e,"java/net/SocketException",EIO);
 for(jlong timeout:{jlong(-99),jlong(-1),jlong(0),jlong(999),jlong(INT64_C(2147483647)),jlong(INT64_MAX)}){
  clear();check(Java_sun_nio_ch_Net_poll(e,0,fd,POLLIN,timeout)==POLLIN,"poll event result");
  check(poll_timeout==(timeout< -1?-1:timeout>INT_MAX?INT_MAX:(int)timeout),"bounded poll timeout");
 }
 clear();fail_op=Poll;fail_errno=EINTR;check(Java_sun_nio_ch_Net_poll(e,0,fd,POLLIN,0)==0 && !e->ExceptionCheck(),"interrupted generic poll returns no readiness");
 fail_errno=EIO;check(Java_sun_nio_ch_Net_poll(e,0,fd,POLLIN,0)==-5,"poll hard error");thrown(e,"java/net/SocketException",EIO);
 clear();poll_flags=POLLOUT;check(Java_sun_nio_ch_Net_pollConnect(e,0,fd,0),"connect checks SO_ERROR");
 option_error=ECONNREFUSED;check(!Java_sun_nio_ch_Net_pollConnect(e,0,fd,0),"connect asynchronous refusal");thrown(e,"java/net/ConnectException",ECONNREFUSED);
 clear();poll_flags=POLLHUP;check(!Java_sun_nio_ch_Net_pollConnect(e,0,fd,0),"connect hangup rejected");thrown(e,"java/net/ConnectException",ENOTCONN);
 clear();fail_op=GetOption;fail_errno=EIO;check(!Java_sun_nio_ch_Net_pollConnect(e,0,fd,0),"socket error query failure");thrown(e,"java/net/SocketException",EIO);
 clear();poll_result=0;poll_flags=0;check(!Java_sun_nio_ch_Net_pollConnect(e,0,fd,0) && !e->ExceptionCheck(),"connect pending no success");
 clear();char buffer[7];iovec vec{buffer+1,5};
 for(int mode=0;mode<=6;++mode){io_mode=mode;memset(buffer,0xa5,sizeof(buffer));
  int read=Java_sun_nio_ch_SocketDispatcher_read0(e,0,fd,(jlong)(uintptr_t)(buffer+1),5);
  check(read==(mode==0?3:mode==1?-1:mode==2?-2:mode==3?-3:-5),"read partial EOF/errors");
  if(mode>=4)thrown(e,mode==4||mode==5?"sun/net/ConnectionResetException":"java/io/IOException",mode==6?EIO:0);
  check((unsigned char)buffer[0]==0xa5 && (unsigned char)buffer[6]==0xa5,"socket data output canaries");
  if(mode==0)check(!memcmp(buffer+1,"tcp",3),"socket payload copied");
  jlong got=Java_sun_nio_ch_SocketDispatcher_readv0(e,0,fd,(jlong)(uintptr_t)&vec,1);
  check(got==(mode==0?3:mode==1?-1:mode==2?-2:mode==3?-3:-5),"scatter read status");
  if(mode>=4)thrown(e,mode==4||mode==5?"sun/net/ConnectionResetException":"java/io/IOException",mode==6?EIO:0);
  got=Java_sun_nio_ch_FileDispatcherImpl_writev0(e,0,fd,(jlong)(uintptr_t)&vec,1);
  check(got==(mode==0?3:mode==1?0:mode==2?-2:mode==3?-3:-5),"gather write status");
  if(mode>=4)thrown(e,"java/io/IOException",mode==4?ECONNRESET:mode==5?EPIPE:EIO);
 }
 io_mode=7;check(Java_sun_nio_ch_FileDispatcherImpl_writev0(e,0,fd,(jlong)(uintptr_t)&vec,1)==INT64_C(0x100000007),"64-bit vector result preserved");
 check(!e->ExceptionCheck(),"no final JNI exception");check(vm->DestroyJavaVM()==0,"clean host VM destruction");
 printf("TCP_NATIVE_REFERENCE_PASS checks=%d create=0 destroy=0\n",checks);return 0;
}

