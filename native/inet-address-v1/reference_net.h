// Desktop-only OS injection for executing the unchanged pinned C bodies.
// Never compiled into a console archive. These are test structures, not an
// assertion that the host Windows networking ABI matches Orbis.
#ifndef PS4JAVA_INET_REFERENCE_NET_H
#define PS4JAVA_INET_REFERENCE_NET_H
#include "jni.h"
#include "jni_util.h"
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#define NI_MAXHOST 1025
#define AF_INET 2
#define AI_CANONNAME 2
#define NI_NAMEREQD 8
struct sockaddr { unsigned char len, family; char data[14]; };
struct in_addr { uint32_t s_addr; };
struct sockaddr_in { unsigned char len, sin_family; uint16_t port; struct in_addr sin_addr; char zero[8]; };
struct addrinfo { int ai_flags,ai_family,ai_socktype,ai_protocol; unsigned ai_addrlen; struct sockaddr* ai_addr; char* ai_canonname; struct addrinfo* ai_next; };
#ifdef __cplusplus
extern "C" {
#endif
int ps4java_ref_gethostname(char*,size_t);
int ps4java_ref_getaddrinfo(const char*,const char*,const struct addrinfo*,struct addrinfo**);
void ps4java_ref_freeaddrinfo(struct addrinfo*);
int ps4java_ref_getnameinfo(const struct sockaddr*,unsigned,char*,unsigned,char*,unsigned,int);
const char* ps4java_ref_gai_strerror(int);
void* ps4java_ref_malloc(size_t);
uint32_t ps4java_ref_ntohl(uint32_t);
#define gethostname ps4java_ref_gethostname
#define getaddrinfo ps4java_ref_getaddrinfo
#define freeaddrinfo ps4java_ref_freeaddrinfo
#define getnameinfo ps4java_ref_getnameinfo
#define gai_strerror ps4java_ref_gai_strerror
#define malloc ps4java_ref_malloc
#define ntohl ps4java_ref_ntohl
#define htonl ps4java_ref_ntohl
extern jclass ia_class, iac_class, ia4_class, ia6_class;
extern jfieldID ia_holderID,iac_addressID,iac_familyID,iac_hostNameID,iac_origHostNameID,ia_preferIPv6AddressID;
extern jmethodID ia4_ctrID;
void initInetAddressIDs(JNIEnv*);
void setInetAddress_addr(JNIEnv*,jobject,int);
void setInetAddress_hostName(JNIEnv*,jobject,jobject);
void NET_ThrowUnknownHostExceptionWithGaiError(JNIEnv*,const char*,int);
jint ipv6_available(void);
void Java_java_net_InetAddress_init(JNIEnv*,jclass);
void Java_java_net_Inet4Address_init(JNIEnv*,jclass);
void Java_java_net_Inet6Address_init(JNIEnv*,jclass);
#ifdef __cplusplus
}
#endif
#endif
