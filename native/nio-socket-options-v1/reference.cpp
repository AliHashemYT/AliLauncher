#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <initializer_list>
#include "reference.h"
namespace {
int checks,get_calls,set_calls,fail_get,fail_set,error_code,last_level,last_option,last_length,last_value;
int configured=12345,linger_on=1,linger_seconds=19,socket_type=SOCK_STREAM;
void check(bool ok,const char* text){if(!ok){fprintf(stderr,"FAIL %s checks=%d\n",text,checks);exit(30);}++checks;}
void clear(){get_calls=set_calls=fail_get=fail_set=0;last_level=last_option=last_length=last_value=-1;error_code=EIO;configured=12345;linger_on=1;linger_seconds=19;socket_type=SOCK_STREAM;}
void pending(JNIEnv* e,int expected){
 auto error=e->ExceptionOccurred();check(error!=nullptr,"real pending JNI exception");e->ExceptionClear();
 auto cls=e->FindClass("java/net/SocketException");check(cls && e->IsInstanceOf(error,cls),"actual SocketException");
 auto method=e->GetMethodID(cls,"getMessage","()Ljava/lang/String;");auto text=(jstring)e->CallObjectMethod(error,method);auto bytes=e->GetStringUTFChars(text,nullptr);
 char wanted[32];snprintf(wanted,sizeof(wanted),"errno=%d",expected);check(bytes && strstr(bytes,wanted),"original BSD errno");
 e->ReleaseStringUTFChars(text,bytes);e->DeleteLocalRef(text);e->DeleteLocalRef(cls);e->DeleteLocalRef(error);
}
}
extern "C" jint fdval(JNIEnv* e,jobject fd){auto cls=e->GetObjectClass(fd);auto field=e->GetFieldID(cls,"fd","I");auto value=e->GetIntField(fd,field);e->DeleteLocalRef(cls);return value;}
extern "C" JNIEXPORT void JNICALL JNU_ThrowByNameWithLastError(JNIEnv* e,const char* name,const char* text){
 int saved=errno;char message[180];snprintf(message,sizeof(message),"%s errno=%d",text,saved);auto cls=e->FindClass(name);if(cls){e->ThrowNew(cls,message);e->DeleteLocalRef(cls);}
}
extern "C" int ref_getsockopt(int fd,int level,int opt,void* output,socklen_t* length){
 ++get_calls;check(fd==70 && output && length,"descriptor and bounded option output");
 unsigned need=(level==SOL_SOCKET && opt==SO_LINGER)?sizeof(linger):(level==IPPROTO_IP && (opt==IP_MULTICAST_TTL||opt==IP_MULTICAST_LOOP))?1:4;
 check(*length==need,"exact integer/byte/linger get width");
 if(get_calls==fail_get){errno=error_code;return -1;}
 if(need==sizeof(linger)){linger value{linger_on,linger_seconds};memcpy(output,&value,sizeof(value));}
 else if(need==1){unsigned char value=(unsigned char)configured;memcpy(output,&value,1);}
 else{int value=(level==SOL_SOCKET && opt==SO_TYPE)?socket_type:configured;memcpy(output,&value,4);}
 *length=need;return 0;
}
extern "C" int ref_setsockopt(int fd,int level,int opt,const void* input,socklen_t length){
 ++set_calls;check(fd==70 && input,"descriptor and actual option data");last_level=level;last_option=opt;last_length=length;
 unsigned need=(level==SOL_SOCKET && opt==SO_LINGER)?sizeof(linger):(level==IPPROTO_IP && (opt==IP_MULTICAST_TTL||opt==IP_MULTICAST_LOOP))?1:4;
 check(length==need,"exact integer/byte/linger set width");
 if(need==sizeof(linger)){linger value{};memcpy(&value,input,sizeof(value));last_value=value.l_linger;check(value.l_onoff==(value.l_linger==0?0:1)||value.l_onoff==1,"linger flag is bounded");configured=value.l_onoff;}
 else if(need==1){unsigned char value;memcpy(&value,input,1);last_value=value;}
 else memcpy(&last_value,input,4);
 if(set_calls==fail_set){errno=error_code;return -1;}return 0;
}
int main(int argc,char** argv){
 check(argc==2,"actual JVM DLL supplied");auto dll=LoadLibraryA(argv[1]);check(dll!=nullptr,"load host JVM");
 auto create=(jint(JNICALL*)(JavaVM**,void**,void*))GetProcAddress(dll,"JNI_CreateJavaVM");check(create!=nullptr,"actual JNI export");
 JavaVMInitArgs args{};args.version=JNI_VERSION_1_8;JavaVM* vm=nullptr;JNIEnv* e=nullptr;check(create(&vm,(void**)&e,&args)==0,"real host JVM startup");
 auto cls=e->FindClass("java/io/FileDescriptor");auto ctor=e->GetMethodID(cls,"<init>","()V");auto fd=e->NewObject(cls,ctor);auto field=e->GetFieldID(cls,"fd","I");e->SetIntField(fd,field,70);check(fdval(e,fd)==70,"real descriptor field");
 check(sizeof(socklen_t)==4 && sizeof(linger)==8 && offsetof(linger,l_linger)==4,"exact extracted SDK widths");
 for(jboolean conversion:{JNI_FALSE,JNI_TRUE}){
  clear();check(Java_sun_nio_ch_Net_getIntOption0(e,0,fd,conversion,IPPROTO_TCP,TCP_NODELAY)==configured && get_calls==1 && !e->ExceptionCheck(),"integer get and helper route");
  clear();configured=255;check(Java_sun_nio_ch_Net_getIntOption0(e,0,fd,conversion,IPPROTO_IP,IP_MULTICAST_TTL)==255,"byte get zero extension");
  clear();check(Java_sun_nio_ch_Net_getIntOption0(e,0,fd,conversion,SOL_SOCKET,SO_LINGER)==19,"enabled linger get");
  clear();linger_on=0;check(Java_sun_nio_ch_Net_getIntOption0(e,0,fd,conversion,SOL_SOCKET,SO_LINGER)==-1,"disabled linger get");
  clear();Java_sun_nio_ch_Net_setIntOption0(e,0,fd,conversion,IPPROTO_TCP,TCP_NODELAY,1,0);check(set_calls==1 && last_value==1 && !e->ExceptionCheck(),"integer set and helper route");
  clear();Java_sun_nio_ch_Net_setIntOption0(e,0,fd,conversion,IPPROTO_IP,IP_MULTICAST_LOOP,511,0);check(last_length==1 && last_value==255,"byte set follows source narrowing");
  for(int value:{0,7,-1}){clear();Java_sun_nio_ch_Net_setIntOption0(e,0,fd,conversion,SOL_SOCKET,SO_LINGER,value,0);check(last_length==8 && last_value==(value<0?0:value) && configured==(value<0?0:1),"linger set layout and off semantics");}
  for(int err:{EBADF,EINVAL,EACCES,EINTR,EIO}){clear();fail_get=1;error_code=err;check(Java_sun_nio_ch_Net_getIntOption0(e,0,fd,conversion,SOL_SOCKET,SO_KEEPALIVE)==-1,"failed get returns sentinel");pending(e,err);
   clear();fail_set=1;error_code=err;Java_sun_nio_ch_Net_setIntOption0(e,0,fd,conversion,IPPROTO_TCP,TCP_NODELAY,1,0);pending(e,err);}
 }
 for(int requested:{-1,0,512,1024,16384,65536,1000000}){
  clear();Java_sun_nio_ch_Net_setIntOption0(e,0,fd,JNI_TRUE,SOL_SOCKET,SO_RCVBUF,requested,0);check(last_value==(requested<1024?1024:requested>65536?65536:requested),"BSD receive floor and fallback cap");
  clear();Java_sun_nio_ch_Net_setIntOption0(e,0,fd,JNI_TRUE,SOL_SOCKET,SO_SNDBUF,requested,0);check(last_value==(requested>65536?65536:requested),"BSD send fallback cap");
 }
 clear();Java_sun_nio_ch_Net_setIntOption0(e,0,fd,JNI_TRUE,IPPROTO_IP,IP_TOS,255,0);check(last_value==254,"upstream ToS mask");
 clear();Java_sun_nio_ch_Net_setIntOption0(e,0,fd,JNI_TRUE,SOL_SOCKET,SO_REUSEADDR,1,0);check(get_calls==1 && set_calls==1 && last_option==SO_REUSEADDR,"stream reuse queries actual socket type");
 clear();socket_type=SOCK_DGRAM;Java_sun_nio_ch_Net_setIntOption0(e,0,fd,JNI_TRUE,SOL_SOCKET,SO_REUSEADDR,1,0);check(get_calls==1 && set_calls==2 && last_option==SO_REUSEADDR,"BSD datagram reuse adds reuseport before reuseaddr");
 clear();fail_get=1;error_code=EACCES;Java_sun_nio_ch_Net_setIntOption0(e,0,fd,JNI_TRUE,SOL_SOCKET,SO_REUSEADDR,1,0);check(set_calls==0,"failed type query performs no set");pending(e,EACCES);
 clear();socket_type=SOCK_DGRAM;fail_set=1;error_code=EIO;Java_sun_nio_ch_Net_setIntOption0(e,0,fd,JNI_TRUE,SOL_SOCKET,SO_REUSEADDR,1,0);check(set_calls==1 && last_option==SO_REUSEPORT,"failed prerequisite does not set reuseaddr");pending(e,EIO);
 struct Guard{uint64_t left;int value;uint64_t right;} guarded{0x12345678,1000000,0x87654321};
 clear();check(NET_SetSockOpt(70,SOL_SOCKET,SO_RCVBUF,&guarded.value,4)==0 && guarded.value==65536 && guarded.left==0x12345678 && guarded.right==0x87654321,"helper input mutation stays within guarded integer");
 clear();guarded.value=0;int length=4;check(NET_GetSockOpt(70,SOL_SOCKET,SO_RCVBUF,&guarded.value,&length)==0 && length==4 && guarded.value==configured && guarded.left==0x12345678 && guarded.right==0x87654321,"helper output canaries and returned length");
 check(!e->ExceptionCheck(),"no residual exception");check(vm->DestroyJavaVM()==0,"clean host JVM destruction");printf("SOCKET_OPTIONS_REFERENCE_PASS checks=%d create=0 destroy=0\n",checks);return 0;
}
