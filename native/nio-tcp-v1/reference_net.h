/* Desktop-only syscall seam. Production includes public OpenOrbis headers. */
#ifndef PS4JAVA_TCP_REFERENCE_NET_H
#define PS4JAVA_TCP_REFERENCE_NET_H
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <limits.h>
#include <errno.h>
#include "jni.h"
#include "jni_util.h"
#include "jlong.h"
#include "target_socket_types.h"
#include "sun_nio_ch_Net.h"
#ifdef __cplusplus
extern "C" {
#endif
extern jclass ia_class,iac_class,ia4_class,ia6_class;
extern jfieldID ia_holderID,iac_addressID,iac_familyID,iac_hostNameID,iac_origHostNameID,ia_preferIPv6AddressID;
extern jfieldID ia6_holder6ID,ia6_ipaddressID,ia6_scopeidID,ia6_scopeidsetID,ia6_scopeifnameID;
extern jmethodID ia4_ctrID,ia6_ctrID;
void Java_java_net_InetAddress_init(JNIEnv*,jclass);
void Java_java_net_Inet4Address_init(JNIEnv*,jclass);
void Java_java_net_Inet6Address_init(JNIEnv*,jclass);
void initInetAddressIDs(JNIEnv*);
void setInetAddress_addr(JNIEnv*,jobject,int);
void setInetAddress_family(JNIEnv*,jobject,int);
void setInetAddress_hostName(JNIEnv*,jobject,jobject);
int getInetAddress_addr(JNIEnv*,jobject);
int getInetAddress_family(JNIEnv*,jobject);
unsigned int getInet6Address_scopeid(JNIEnv*,jobject);
jboolean setInet6Address_scopeid(JNIEnv*,jobject,int);
jboolean getInet6Address_ipaddress(JNIEnv*,jobject,char*);
jboolean setInet6Address_ipaddress(JNIEnv*,jobject,char*);
jint ipv4_available(void);
jint ipv6_available(void);
jint reuseport_available(void);
int NET_IsIPv4Mapped(jbyte*);
int NET_IPv4MappedToIPv4(jbyte*);
JNIEXPORT int JNICALL NET_InetAddressToSockaddr(JNIEnv*,jobject,int,SOCKETADDRESS*,int*,jboolean);
JNIEXPORT jobject JNICALL NET_SockaddrToInetAddress(JNIEnv*,SOCKETADDRESS*,int*);
JNIEXPORT jint JNICALL NET_GetPortFromSockaddr(SOCKETADDRESS*);
int NET_Bind(int,SOCKETADDRESS*,int);
jint fdval(JNIEnv*,jobject);
void setfdval(JNIEnv*,jobject,jint);
jint convertReturnVal(JNIEnv*,jint,jboolean);
jlong convertLongReturnVal(JNIEnv*,jlong,jboolean);
jint handleSocketError(JNIEnv*,jint);
int ref_socket(int,int,int);
int ref_setsockopt(int,int,int,const void*,socklen_t);
int ref_close(int);
int ref_bind(int,const struct sockaddr*,socklen_t);
int ref_listen(int,int);
int ref_connect(int,const struct sockaddr*,socklen_t);
int ref_accept(int,struct sockaddr*,socklen_t*);
int ref_getsockname(int,struct sockaddr*,socklen_t*);
int ref_getpeername(int,struct sockaddr*,socklen_t*);
int ref_getsockopt(int,int,int,void*,socklen_t*);
int ref_shutdown(int,int);
int ref_poll(struct pollfd*,unsigned long,int);
int64_t ref_read(int,void*,size_t);
int64_t ref_readv(int,const struct iovec*,int);
int64_t ref_writev(int,const struct iovec*,int);
uint16_t ref_swap16(uint16_t);
uint32_t ref_swap32(uint32_t);
#define socket ref_socket
#define setsockopt ref_setsockopt
#define close ref_close
#define bind ref_bind
#define listen ref_listen
#define connect ref_connect
#define accept ref_accept
#define getsockname ref_getsockname
#define getpeername ref_getpeername
#define getsockopt ref_getsockopt
#define shutdown ref_shutdown
#define poll ref_poll
#define read ref_read
#define readv ref_readv
#define writev ref_writev
#define ntohs ref_swap16
#define htons ref_swap16
#define ntohl ref_swap32
#define htonl ref_swap32
#define bzero(ptr,n) memset((ptr),0,(n))
#ifdef __cplusplus
}
#endif
#endif

