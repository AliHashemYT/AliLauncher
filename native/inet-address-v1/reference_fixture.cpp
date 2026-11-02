// Desktop-only injection; no host networking, no console capability claims.
#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include "reference_net.h"
#undef malloc
#undef gethostname
#undef getaddrinfo
#undef freeaddrinfo
#undef getnameinfo
#undef gai_strerror
#undef ntohl
#undef htonl
static int mode, calls, freed, hostname_calls, reverse_calls, bad;
extern "C" jint ipv6_available(void) { return 0; } // Existing explicit target policy.
extern "C" uint32_t ps4java_ref_ntohl(uint32_t n) { return ((n&255)<<24)|((n&65280)<<8)|((n>>8)&65280)|(n>>24); }
extern "C" void* ps4java_ref_malloc(size_t size) { return mode==4?nullptr:malloc(size); }
extern "C" int ps4java_ref_gethostname(char* out,size_t size) {
 ++hostname_calls; if(size!=1026)++bad;
 if(mode==1)return -1;
 snprintf(out,size,"ps4java.test");return 0;
}
extern "C" const char* ps4java_ref_gai_strerror(int n) { if(n!=-2)++bad;return "injected name failure"; }
extern "C" int ps4java_ref_getaddrinfo(const char* host,const char* service,const addrinfo* hints,addrinfo** result) {
 ++calls; if(!host||service||!hints||hints->ai_flags!=2||hints->ai_family!=2)++bad;
 *result=nullptr;if(mode==2)return -2;
 addrinfo* last=nullptr;
 for(int i=0;i<3;++i) {
  auto* row=static_cast<addrinfo*>(calloc(1,sizeof(addrinfo)));
  auto* address=static_cast<sockaddr_in*>(calloc(1,sizeof(sockaddr_in)));
  if(!row||!address)abort();address->len=16;address->sin_family=2;
  address->sin_addr.s_addr=ps4java_ref_ntohl(i==2?0xc0000208u:0xc0000207u);
  row->ai_family=2;row->ai_addrlen=16;row->ai_addr=reinterpret_cast<sockaddr*>(address);
  if(last)last->ai_next=row;else *result=row;last=row;
 }
 return 0;
}
extern "C" void ps4java_ref_freeaddrinfo(addrinfo* list) {
 ++freed;while(list){auto* next=list->ai_next;free(list->ai_addr);free(list);list=next;}
}
extern "C" int ps4java_ref_getnameinfo(const sockaddr* address,unsigned length,char* out,unsigned capacity,char* service,unsigned service_size,int flags) {
 ++reverse_calls;auto* a=reinterpret_cast<const sockaddr_in*>(address);
 if(length!=16||capacity!=1026||service||service_size||flags!=8||a->sin_family!=2||a->sin_addr.s_addr!=ps4java_ref_ntohl(0xc0000207u))++bad;
 if(mode==3)return -2;snprintf(out,capacity,"ps4java.test");return 0;
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowByName(JNIEnv* e,const char* name,const char* text) {
 jclass c=e->FindClass(name);if(c)e->ThrowNew(c,text?text:"");
}
extern "C" JNIEXPORT void JNICALL JNU_ThrowNullPointerException(JNIEnv* e,const char* text) {JNU_ThrowByName(e,"java/lang/NullPointerException",text);}
extern "C" JNIEXPORT void JNICALL JNU_ThrowOutOfMemoryError(JNIEnv* e,const char* text) {JNU_ThrowByName(e,"java/lang/OutOfMemoryError",text);}
extern "C" JNIEXPORT const char* JNICALL JNU_GetStringPlatformChars(JNIEnv* e,jstring s,jboolean* copy) {return e->GetStringUTFChars(s,copy);}
extern "C" JNIEXPORT void JNICALL JNU_ReleaseStringPlatformChars(JNIEnv* e,jstring s,const char* raw) {e->ReleaseStringUTFChars(s,raw);}
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv* e,const char* s) {return e->NewStringUTF(s);}
extern "C" JNIEXPORT jobject JNICALL JNU_NewObjectByName(JNIEnv* e,const char* name,const char* sig,...) {
 jclass c=e->FindClass(name);if(!c)return nullptr;jmethodID id=e->GetMethodID(c,"<init>",sig);if(!id)return nullptr;
 va_list args;va_start(args,sig);jobject value=e->NewObjectV(c,id,args);va_end(args);return value;
}
extern "C" {
 jboolean Java_java_net_InetAddressImplFactory_isIPv6Supported(JNIEnv*,jclass);
 jstring Java_java_net_Inet4AddressImpl_getLocalHostName(JNIEnv*,jobject);
 jobjectArray Java_java_net_Inet4AddressImpl_lookupAllHostAddr(JNIEnv*,jobject,jstring);
 jstring Java_java_net_Inet4AddressImpl_getHostByAddr(JNIEnv*,jobject,jbyteArray);
}
static void JNICALL missing_init(JNIEnv* e,jclass) {JNU_ThrowByName(e,"java/lang/UnsatisfiedLinkError","'void java.net.InetAddress.init()'");}
extern "C" JNIEXPORT void JNICALL Java_InetAddressReference_install(JNIEnv* e,jclass,jobjectArray classes,jboolean missing) {
 JNINativeMethod methods[7]={
  {const_cast<char*>("init"),const_cast<char*>("()V"),missing?(void*)missing_init:(void*)Java_java_net_InetAddress_init},
  {const_cast<char*>("init"),const_cast<char*>("()V"),(void*)Java_java_net_Inet4Address_init},
  {const_cast<char*>("init"),const_cast<char*>("()V"),(void*)Java_java_net_Inet6Address_init},
  {const_cast<char*>("isIPv6Supported"),const_cast<char*>("()Z"),(void*)Java_java_net_InetAddressImplFactory_isIPv6Supported},
  {const_cast<char*>("getLocalHostName"),const_cast<char*>("()Ljava/lang/String;"),(void*)Java_java_net_Inet4AddressImpl_getLocalHostName},
  {const_cast<char*>("lookupAllHostAddr"),const_cast<char*>("(Ljava/lang/String;)[Ljava/net/InetAddress;"),(void*)Java_java_net_Inet4AddressImpl_lookupAllHostAddr},
  {const_cast<char*>("getHostByAddr"),const_cast<char*>("([B)Ljava/lang/String;"),(void*)Java_java_net_Inet4AddressImpl_getHostByAddr}
 };
 for(int i=0;i<7;++i){int which=i<4?i:4;auto c=static_cast<jclass>(e->GetObjectArrayElement(classes,which));if(e->RegisterNatives(c,&methods[i],1)||e->ExceptionCheck())return;e->DeleteLocalRef(c);}
}
extern "C" JNIEXPORT jstring JNICALL Java_InetAddressReference_exercise(JNIEnv* e,jclass,jint which) {
 mode=which;calls=freed=hostname_calls=reverse_calls=bad=0;
 // Execute the same real bodies, including their null-host and native OOM
 // branches. Java consumes exceptions instead of replacing them with success.
 if(mode==5){Java_java_net_Inet4AddressImpl_lookupAllHostAddr(e,nullptr,nullptr);return nullptr;}
 jstring hostname=Java_java_net_Inet4AddressImpl_getLocalHostName(e,nullptr);
 if(!hostname||e->ExceptionCheck())return nullptr;
 jobjectArray list=Java_java_net_Inet4AddressImpl_lookupAllHostAddr(e,nullptr,hostname);
 if(!list||e->ExceptionCheck())return nullptr;
 jbyteArray addr=e->NewByteArray(4);jbyte value[4]={-64,0,2,7};e->SetByteArrayRegion(addr,0,4,value);
 jstring reverse=Java_java_net_Inet4AddressImpl_getHostByAddr(e,nullptr,addr);
 if(!reverse||e->ExceptionCheck())return nullptr;
 auto first=e->GetObjectArrayElement(list,0);auto c=e->GetObjectClass(first);
 auto method=e->GetMethodID(c,"getHostAddress","()Ljava/lang/String;");auto text=static_cast<jstring>(e->CallObjectMethod(first,method));
 const char* name=e->GetStringUTFChars(hostname,nullptr);const char* address=e->GetStringUTFChars(text,nullptr);
 char out[256];snprintf(out,sizeof(out),"%s|%s|%d|%d|%d|%d|%d|%d",name,address,(int)e->GetArrayLength(list),calls,freed,hostname_calls,reverse_calls,bad);
 e->ReleaseStringUTFChars(hostname,name);e->ReleaseStringUTFChars(text,address);return e->NewStringUTF(out);
}
extern "C" JNIEXPORT jint JNICALL Java_InetAddressReference_cleanupState(JNIEnv*,jclass) {return calls*100+freed*10+bad;}
