/* AliLauncher by AliHashemYT. 2.62: Java 25 natives for Minecraft 26.3, with the console's own ABI.
 *
 * 2.61 PS4 run j25-2876880369:
 *  - "Create New World": java.io.IOException: Invalid argument at UnixFileDispatcherImpl.lock0. The 2.46
 *    channel archive compiled OpenJDK's lock0 against the SDK's fcntl.h, whose struct flock has Linux
 *    field order and Linux lock types (F_RDLCK 0, F_WRLCK 1). The kernel is FreeBSD 9 (l_start, l_len,
 *    l_pid, l_type, l_whence, l_sysid; F_RDLCK 1, F_UNLCK 2, F_WRLCK 3), so every lock was EINVAL.
 *  - "Multiplayer": UnsatisfiedLinkError sun.nio.ch.Net.getInterface4 from LanServerDetection, and then
 *    every Esc threw NullPointerException in JoinMultiplayerScreen.removed (the screen never finished init).
 *
 * Predicted from the image scan and the 26.3 client jar, before they show up on the console:
 *  - LevelStorageAccess.checkForLowDiskSpace and MinecraftServer call FileStore.getUsableSpace. That needs
 *    BsdNativeDispatcher (mount table) and UnixNativeDispatcher.statvfs0; both were missing, and the
 *    resulting Errors pass through Minecraft's catch (Exception).
 *  - HttpUtil (server resource packs) sets file times: futimens0/utimensat0 were missing.
 *  - FileFixerUpper/CopyOnWriteFileSystem create hard links; DirectoryValidator reads symbolic links.
 *  - SocketOptionRegistry was generated with the SDK's Linux IP-level option numbers (IP_TOS 1,
 *    IP_MULTICAST_IF/TTL/LOOP 32/33/34, IPV6_TCLASS 67, IPV6_MULTICAST_IF/HOPS/LOOP 17/18/19). FreeBSD
 *    numbers them 3, 9/10/11, 61, 9/10/11. setIntOption0/getIntOption0 translate them here.
 *  - MappedMemoryUtils (FileChannel.map force/load) and DatagramDispatcher were missing too.
 *
 * Everything below declares the FreeBSD 9 structures and constants itself and calls the kernel's own
 * entry points. Failures become the exceptions OpenJDK's unix sources throw; nothing is faked. */
#include <jni.h>
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include "jni_util.h"

/* ---- Helpers from the linked Java 25 channel archive (IOUtil.c / Net.c / nio_util). ---- */
extern jint fdval(JNIEnv *env, jobject fdo);
extern jint convertReturnVal(JNIEnv *env, jint n, jboolean reading);
extern jlong convertLongReturnVal(JNIEnv *env, jlong n, jboolean reading);
extern jint handleSocketError(JNIEnv *env, jint errorValue);
/* net_util_md.c (linked): on BSD, SO_REUSEADDR on a datagram socket also sets SO_REUSEPORT, and SO_SNDBUF/
 * SO_RCVBUF are clamped. Upstream setIntOption0 uses it when mayNeedConversion is set. */
extern int NET_SetSockOpt(int fd, int level, int opt, const void *arg, int len);

/* sun.nio.ch.IOStatus */
#define ALI_IOS_UNAVAILABLE (-2)
#define ALI_IOS_INTERRUPTED (-3)
#define ALI_IOS_THROWN (-5)
/* sun.nio.ch.FileDispatcher */
#define ALI_NO_LOCK (-1)
#define ALI_INTERRUPTED (2)

/* ---- FreeBSD 9 amd64 ABI, declared here rather than taken from the SDK headers. ---- */
typedef struct { uint32_t s_addr; } AliInAddr;
typedef struct { int64_t l_start, l_len; int32_t l_pid; int16_t l_type, l_whence; int32_t l_sysid; } AliFlock;
_Static_assert(sizeof(AliFlock) == 32 && offsetof(AliFlock, l_type) == 20, "FreeBSD struct flock");
typedef struct { AliInAddr multiaddr, interface; } AliIpMreq;
typedef struct { AliInAddr multiaddr, sourceaddr, interface; } AliIpMreqSource; /* FreeBSD order */
typedef struct { int64_t tv_sec, tv_usec; } AliTimeval;
typedef struct { int32_t l_onoff, l_linger; } AliLinger;
typedef struct {
   uint32_t f_version, f_type;
   uint64_t f_flags, f_bsize, f_iosize, f_blocks, f_bfree;
   int64_t f_bavail;
   uint64_t f_files;
   int64_t f_ffree;
   uint64_t f_syncwrites, f_asyncwrites, f_syncreads, f_asyncreads, f_spare[10];
   uint32_t f_namemax, f_owner;
   int32_t f_fsid[2];
   char f_charspare[80], f_fstypename[16], f_mntfromname[88], f_mntonname[88];
} AliStatfs;
_Static_assert(sizeof(AliStatfs) == 472, "FreeBSD 9 struct statfs");
_Static_assert(offsetof(AliStatfs, f_mntonname) == 384, "FreeBSD 9 f_mntonname");
#define ALI_STATFS_VERSION 0x20030518u
#define ALI_MNT_RDONLY 0x1u

enum { ALI_F_SETLK = 12, ALI_F_SETLKW = 13, ALI_F_RDLCK = 1, ALI_F_UNLCK = 2, ALI_F_WRLCK = 3 };
enum { ALI_IPPROTO_IP = 0, ALI_IPPROTO_IPV6 = 41, ALI_SOL_SOCKET = 0xffff, ALI_SO_LINGER = 0x80 };
enum { ALI_IP_TOS = 3, ALI_IP_MULTICAST_IF = 9, ALI_IP_MULTICAST_TTL = 10, ALI_IP_MULTICAST_LOOP = 11,
       ALI_IP_ADD_MEMBERSHIP = 12, ALI_IP_DROP_MEMBERSHIP = 13, ALI_IP_ADD_SOURCE_MEMBERSHIP = 70,
       ALI_IP_DROP_SOURCE_MEMBERSHIP = 71, ALI_IP_BLOCK_SOURCE = 72, ALI_IP_UNBLOCK_SOURCE = 73 };
enum { ALI_AF_INET = 2, ALI_MSG_OOB = 1, ALI_AT_FDCWD = -100, ALI_MAX_PACKET = 65536, ALI_IOV_MAX = 1024 };

/* Kernel entry points. The POSIX-named ones (leading underscore, or libkernel-only) set errno; the
 * sceKernel ones return 0x8002xxxx with the errno in the low half. */
extern int ali262_fcntl(int, int, ...) __asm__("_fcntl");
extern int ali262_fstatfs(int, AliStatfs *) __asm__("_fstatfs");
extern int ali262_open(const char *, int, int) __asm__("sceKernelOpen");
extern int ali262_close(int) __asm__("sceKernelClose");
extern int ali262_msync(void *, unsigned long, int) __asm__("msync"); /* libkernel POSIX: -1 + errno */
extern int ali262_futimes(int, const AliTimeval *) __asm__("sceKernelFutimes");
extern int ali262_utimes(const char *, const AliTimeval *) __asm__("sceKernelUtimes");
extern long ali262_recvfrom(int, void *, unsigned long, int, void *, uint32_t *) __asm__("recvfrom");
extern long ali262_sendto(int, const void *, unsigned long, int, const void *, uint32_t) __asm__("sendto");
extern long ali262_recv(int, void *, unsigned long, int) __asm__("recv");
extern long ali262_send(int, const void *, unsigned long, int) __asm__("send");
extern long ali262_readv(int, const void *, int) __asm__("readv");
extern long ali262_writev(int, const void *, int) __asm__("writev");
extern int ali262_connect(int, const void *, uint32_t) __asm__("connect");
extern int ali262_setsockopt(int, int, int, const void *, uint32_t) __asm__("setsockopt");
extern int ali262_getsockopt(int, int, int, void *, uint32_t *) __asm__("getsockopt");
extern int ali262_dup2(int, int) __asm__("dup2");

static int
ali262_sce_errno(int code)
{
   const uint32_t value = (uint32_t)code;
   if ((value & 0xffff0000u) == 0x80020000u && (value & 0xffffu) != 0)
      return (int)(value & 0xffffu);
   return EIO;
}

static void
ali262_unix_exception(JNIEnv *env, int error)
{
   jobject e = JNU_NewObjectByName(env, "sun/nio/fs/UnixException", "(I)V", (jint)error);
   if (e != NULL) {
      (*env)->Throw(env, (jthrowable)e);
      (*env)->DeleteLocalRef(env, e);
   }
}

static uint32_t ali262_htonl(uint32_t v) { return __builtin_bswap32(v); }

/* =============================== File locks =============================== */

static int
ali262_flock(int fd, int cmd, int16_t type, jlong pos, jlong size)
{
   AliFlock fl;
   memset(&fl, 0, sizeof(fl));
   fl.l_start = pos;
   fl.l_len = size == (jlong)INT64_MAX ? 0 : size; /* Long.MAX_VALUE means "to end of file" */
   fl.l_type = type;
   fl.l_whence = 0; /* SEEK_SET */
   return ali262_fcntl(fd, cmd, &fl);
}

/* static native int lock0(FileDescriptor fd, boolean blocking, long pos, long size, boolean shared) */
JNIEXPORT jint JNICALL
Java_sun_nio_ch_UnixFileDispatcherImpl_lock0(JNIEnv *env, jclass cls, jobject fdo, jboolean block, jlong pos,
                                             jlong size, jboolean shared)
{
   (void)cls;
   const int fd = fdval(env, fdo);
   const int cmd = block ? ALI_F_SETLKW : ALI_F_SETLK;
   if (ali262_flock(fd, cmd, shared ? ALI_F_RDLCK : ALI_F_WRLCK, pos, size) < 0) {
      if (cmd == ALI_F_SETLK && (errno == EAGAIN || errno == EACCES))
         return ALI_NO_LOCK;
      if (errno == EINTR)
         return ALI_INTERRUPTED;
      JNU_ThrowIOExceptionWithLastError(env, "Lock failed");
   }
   return 0;
}

/* static native void release0(FileDescriptor fd, long pos, long size) */
JNIEXPORT void JNICALL
Java_sun_nio_ch_UnixFileDispatcherImpl_release0(JNIEnv *env, jclass cls, jobject fdo, jlong pos, jlong size)
{
   (void)cls;
   if (ali262_flock(fdval(env, fdo), ALI_F_SETLK, ALI_F_UNLCK, pos, size) < 0)
      JNU_ThrowIOExceptionWithLastError(env, "Release failed");
}

/* ======================= Socket options (translation) ====================== */

/* Java's SocketOptionRegistry carries Linux numbers for IP/IPv6-level options. */
static int
ali262_option(int level, int opt)
{
   if (level == ALI_IPPROTO_IP) {
      switch (opt) {
      case 1: return ALI_IP_TOS;
      case 32: return ALI_IP_MULTICAST_IF;
      case 33: return ALI_IP_MULTICAST_TTL;
      case 34: return ALI_IP_MULTICAST_LOOP;
      }
   } else if (level == ALI_IPPROTO_IPV6) {
      switch (opt) {
      case 67: return 61; /* IPV6_TCLASS */
      case 17: return 9;  /* IPV6_MULTICAST_IF */
      case 18: return 10; /* IPV6_MULTICAST_HOPS */
      case 19: return 11; /* IPV6_MULTICAST_LOOP */
      case 26: return 27; /* IPV6_V6ONLY */
      }
   }
   return opt;
}

static int
ali262_byte_option(int level, int opt)
{
   return level == ALI_IPPROTO_IP && (opt == ALI_IP_MULTICAST_TTL || opt == ALI_IP_MULTICAST_LOOP);
}

JNIEXPORT void JNICALL
Java_sun_nio_ch_Net_setIntOption0(JNIEnv *env, jclass clazz, jobject fdo, jboolean mayNeedConversion, jint level,
                                  jint opt, jint arg, jboolean isIPv6)
{
   (void)clazz; (void)isIPv6;
   const int native = ali262_option(level, opt);
   unsigned char carg = (unsigned char)arg;
   AliLinger linger;
   const void *parg = &arg;
   uint32_t arglen = sizeof(arg);
   if (ali262_byte_option(level, native)) {
      parg = &carg;
      arglen = sizeof(carg);
   } else if (level == ALI_SOL_SOCKET && native == ALI_SO_LINGER) {
      linger.l_onoff = arg >= 0;
      linger.l_linger = arg >= 0 ? arg : 0;
      parg = &linger;
      arglen = sizeof(linger);
   }
   const int fd = fdval(env, fdo);
   const int n = mayNeedConversion ? NET_SetSockOpt(fd, level, native, parg, (int)arglen)
                                   : ali262_setsockopt(fd, level, native, parg, arglen);
   if (n < 0)
      JNU_ThrowByNameWithLastError(env, "java/net/SocketException", "sun.nio.ch.Net.setIntOption");
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_Net_getIntOption0(JNIEnv *env, jclass clazz, jobject fdo, jboolean mayNeedConversion, jint level,
                                  jint opt)
{
   (void)clazz; (void)mayNeedConversion;
   const int native = ali262_option(level, opt);
   int result = 0;
   unsigned char carg = 0;
   AliLinger linger = {0, 0};
   void *arg = &result;
   uint32_t arglen = sizeof(result);
   if (ali262_byte_option(level, native)) {
      arg = &carg;
      arglen = sizeof(carg);
   } else if (level == ALI_SOL_SOCKET && native == ALI_SO_LINGER) {
      arg = &linger;
      arglen = sizeof(linger);
   }
   if (ali262_getsockopt(fdval(env, fdo), level, native, arg, &arglen) < 0) {
      JNU_ThrowByNameWithLastError(env, "java/net/SocketException", "sun.nio.ch.Net.getIntOption");
      return -1;
   }
   if (ali262_byte_option(level, native))
      return arglen == sizeof(int) ? result : (jint)carg; /* the kernel may answer with an int */
   if (level == ALI_SOL_SOCKET && native == ALI_SO_LINGER)
      return linger.l_onoff ? (jint)linger.l_linger : -1;
   return result;
}

/* ================================ Multicast ================================ */

JNIEXPORT jint JNICALL
Java_sun_nio_ch_Net_joinOrDrop4(JNIEnv *env, jclass cls, jboolean join, jobject fdo, jint group, jint interf,
                                jint source)
{
   (void)cls;
   AliIpMreq mreq;
   AliIpMreqSource mreq_source;
   const void *optval;
   uint32_t optlen;
   int opt;
   if (source == 0) {
      mreq.multiaddr.s_addr = ali262_htonl((uint32_t)group);
      mreq.interface.s_addr = ali262_htonl((uint32_t)interf);
      opt = join ? ALI_IP_ADD_MEMBERSHIP : ALI_IP_DROP_MEMBERSHIP;
      optval = &mreq;
      optlen = sizeof(mreq);
   } else {
      mreq_source.multiaddr.s_addr = ali262_htonl((uint32_t)group);
      mreq_source.sourceaddr.s_addr = ali262_htonl((uint32_t)source);
      mreq_source.interface.s_addr = ali262_htonl((uint32_t)interf);
      opt = join ? ALI_IP_ADD_SOURCE_MEMBERSHIP : ALI_IP_DROP_SOURCE_MEMBERSHIP;
      optval = &mreq_source;
      optlen = sizeof(mreq_source);
   }
   if (ali262_setsockopt(fdval(env, fdo), ALI_IPPROTO_IP, opt, optval, optlen) < 0) {
      if (join && (errno == ENOPROTOOPT || errno == EOPNOTSUPP))
         return ALI_IOS_UNAVAILABLE;
      handleSocketError(env, errno);
   }
   return 0;
}

/* Upstream BSD builds have no IPv4 exclude-mode filtering either. */
JNIEXPORT jint JNICALL
Java_sun_nio_ch_Net_blockOrUnblock4(JNIEnv *env, jclass cls, jboolean block, jobject fdo, jint group,
                                    jint interf, jint source)
{
   (void)env; (void)cls; (void)block; (void)fdo; (void)group; (void)interf; (void)source;
   return ALI_IOS_UNAVAILABLE;
}

JNIEXPORT void JNICALL
Java_sun_nio_ch_Net_setInterface4(JNIEnv *env, jclass cls, jobject fdo, jint interf)
{
   (void)cls;
   AliInAddr in;
   in.s_addr = ali262_htonl((uint32_t)interf);
   if (ali262_setsockopt(fdval(env, fdo), ALI_IPPROTO_IP, ALI_IP_MULTICAST_IF, &in, sizeof(in)) < 0)
      handleSocketError(env, errno);
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_Net_getInterface4(JNIEnv *env, jclass cls, jobject fdo)
{
   (void)cls;
   AliInAddr in = {0};
   uint32_t arglen = sizeof(in);
   if (ali262_getsockopt(fdval(env, fdo), ALI_IPPROTO_IP, ALI_IP_MULTICAST_IF, &in, &arglen) < 0) {
      handleSocketError(env, errno);
      return -1;
   }
   return (jint)ali262_htonl(in.s_addr);
}

/* This runtime is built without IPv6 (DONT_ENABLE_IPV6, Net.isIPv6Available0 is false), so Java never
 * selects the IPv6 variants; if reached anyway they fail as an unsupported socket operation. */
static void
ali262_no_ipv6(JNIEnv *env)
{
   JNU_ThrowByName(env, "java/net/SocketException", "IPv6 is not available on this console runtime");
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_Net_joinOrDrop6(JNIEnv *env, jclass c, jboolean j, jobject f, jbyteArray g, jint i, jbyteArray s)
{
   (void)c; (void)j; (void)f; (void)g; (void)i; (void)s;
   ali262_no_ipv6(env);
   return ALI_IOS_THROWN;
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_Net_blockOrUnblock6(JNIEnv *env, jclass c, jboolean b, jobject f, jbyteArray g, jint i, jbyteArray s)
{
   (void)env; (void)c; (void)b; (void)f; (void)g; (void)i; (void)s;
   return ALI_IOS_UNAVAILABLE;
}

JNIEXPORT void JNICALL
Java_sun_nio_ch_Net_setInterface6(JNIEnv *env, jclass c, jobject f, jint i)
{
   (void)c; (void)f; (void)i;
   ali262_no_ipv6(env);
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_Net_getInterface6(JNIEnv *env, jclass c, jobject f)
{
   (void)c; (void)f;
   ali262_no_ipv6(env);
   return -1;
}

/* ================================ Datagrams ================================ */

JNIEXPORT void JNICALL
Java_sun_nio_ch_DatagramChannelImpl_disconnect0(JNIEnv *env, jclass clazz, jobject fdo, jboolean isIPv6)
{
   (void)clazz;
   unsigned char sa[28];
   memset(sa, 0, sizeof(sa));
   const uint32_t len = isIPv6 ? 28 : 16;
   sa[0] = (unsigned char)len;
   sa[1] = isIPv6 ? 28 : ALI_AF_INET; /* AF_INET6 is 28 on FreeBSD */
   int rv = ali262_connect(fdval(env, fdo), sa, len);
   if (rv < 0 && errno == EADDRNOTAVAIL) /* what BSD answers for this "disconnect"; upstream ignores it */
      rv = errno = 0;
   if (rv < 0)
      handleSocketError(env, errno);
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_DatagramChannelImpl_receive0(JNIEnv *env, jclass clazz, jobject fdo, jlong bufAddress, jint len,
                                             jlong senderAddress, jboolean connected)
{
   (void)clazz;
   const int fd = fdval(env, fdo);
   void *buf = (void *)(uintptr_t)bufAddress;
   void *sa = (void *)(uintptr_t)senderAddress;
   if (len > ALI_MAX_PACKET)
      len = ALI_MAX_PACKET;
   for (;;) {
      uint32_t sa_len = 28; /* the Java side allocates room for a sockaddr_in6 */
      const long n = ali262_recvfrom(fd, buf, (unsigned long)len, 0, sa, &sa_len);
      if (n >= 0)
         return (jint)n;
      if (errno == EAGAIN)
         return ALI_IOS_UNAVAILABLE;
      if (errno == EINTR)
         return ALI_IOS_INTERRUPTED;
      if (errno == ECONNREFUSED) {
         if (!connected)
            continue;
         JNU_ThrowByName(env, "java/net/PortUnreachableException", 0);
         return ALI_IOS_THROWN;
      }
      return handleSocketError(env, errno);
   }
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_DatagramChannelImpl_send0(JNIEnv *env, jclass clazz, jobject fdo, jlong bufAddress, jint len,
                                          jlong targetAddress, jint targetAddressLen)
{
   (void)clazz;
   if (len > ALI_MAX_PACKET)
      len = ALI_MAX_PACKET;
   if (targetAddressLen != 16 && targetAddressLen != 28) {
      JNU_ThrowByName(env, "java/net/SocketException", "Invalid native datagram address size");
      return ALI_IOS_THROWN;
   }
   /* Java encodes the family at offset 1 and leaves sa_len 0; give the kernel a complete BSD sockaddr. */
   unsigned char sa[28];
   memcpy(sa, (const void *)(uintptr_t)targetAddress, (size_t)targetAddressLen);
   sa[0] = (unsigned char)targetAddressLen;
   const long n = ali262_sendto(fdval(env, fdo), (const void *)(uintptr_t)bufAddress, (unsigned long)len, 0, sa,
                                (uint32_t)targetAddressLen);
   if (n >= 0)
      return (jint)n;
   if (errno == EAGAIN)
      return ALI_IOS_UNAVAILABLE;
   if (errno == EINTR)
      return ALI_IOS_INTERRUPTED;
   if (errno == ECONNREFUSED) {
      JNU_ThrowByName(env, "java/net/PortUnreachableException", 0);
      return ALI_IOS_THROWN;
   }
   return handleSocketError(env, errno);
}

static jint
ali262_refused(JNIEnv *env)
{
   JNU_ThrowByName(env, "java/net/PortUnreachableException", 0);
   return ALI_IOS_THROWN;
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_DatagramDispatcher_read0(JNIEnv *env, jclass clazz, jobject fdo, jlong address, jint len)
{
   (void)clazz;
   const long n = ali262_recv(fdval(env, fdo), (void *)(uintptr_t)address, (unsigned long)len, 0);
   if (n < 0 && errno == ECONNREFUSED)
      return ali262_refused(env);
   return convertReturnVal(env, (jint)n, JNI_TRUE);
}

/* readv/writev on the connected datagram socket: the same iovec ABI the TCP dispatcher uses, and no SDK
 * msghdr (Linux padding) is involved. */
JNIEXPORT jlong JNICALL
Java_sun_nio_ch_DatagramDispatcher_readv0(JNIEnv *env, jclass clazz, jobject fdo, jlong address, jint len)
{
   (void)clazz;
   if (len > ALI_IOV_MAX)
      len = ALI_IOV_MAX;
   const long n = ali262_readv(fdval(env, fdo), (const void *)(uintptr_t)address, len);
   if (n < 0 && errno == ECONNREFUSED)
      return ali262_refused(env);
   return convertLongReturnVal(env, (jlong)n, JNI_TRUE);
}

JNIEXPORT jint JNICALL
Java_sun_nio_ch_DatagramDispatcher_write0(JNIEnv *env, jclass clazz, jobject fdo, jlong address, jint len)
{
   (void)clazz;
   const long n = ali262_send(fdval(env, fdo), (const void *)(uintptr_t)address, (unsigned long)len, 0);
   if (n < 0 && errno == ECONNREFUSED)
      return ali262_refused(env);
   return convertReturnVal(env, (jint)n, JNI_FALSE);
}

JNIEXPORT jlong JNICALL
Java_sun_nio_ch_DatagramDispatcher_writev0(JNIEnv *env, jclass clazz, jobject fdo, jlong address, jint len)
{
   (void)clazz;
   if (len > ALI_IOV_MAX)
      len = ALI_IOV_MAX;
   const long n = ali262_writev(fdval(env, fdo), (const void *)(uintptr_t)address, len);
   if (n < 0 && errno == ECONNREFUSED)
      return ali262_refused(env);
   return convertLongReturnVal(env, (jlong)n, JNI_FALSE);
}

JNIEXPORT void JNICALL
Java_sun_nio_ch_DatagramDispatcher_dup0(JNIEnv *env, jclass clazz, jobject fdo1, jobject fdo2)
{
   (void)clazz;
   if (ali262_dup2(fdval(env, fdo1), fdval(env, fdo2)) < 0)
      JNU_ThrowIOExceptionWithLastError(env, "dup2 failed");
}

/* ============================ File stores (df) ============================= */

static int
ali262_statfs(const char *path, AliStatfs *out)
{
   const int fd = ali262_open(path, 0 /* O_RDONLY */, 0);
   if (fd < 0)
      return ali262_sce_errno(fd);
   struct {
      uint64_t before;
      AliStatfs value;
      uint64_t after;
   } s;
   s.before = s.after = UINT64_C(0x3c19e5a07b2d4f86);
   memset(&s.value, 0, sizeof(s.value));
   const int rc = ali262_fstatfs(fd, &s.value);
   const int error = errno;
   ali262_close(fd);
   if (s.before != UINT64_C(0x3c19e5a07b2d4f86) || s.after != UINT64_C(0x3c19e5a07b2d4f86))
      return EFAULT;
   if (rc != 0)
      return error ? error : EIO;
   if (s.value.f_version != ALI_STATFS_VERSION)
      return EPROTO; /* a layout this file does not know: report it, never guess numbers */
   s.value.f_mntonname[87] = s.value.f_mntfromname[87] = s.value.f_fstypename[15] = 0;
   *out = s.value;
   return 0;
}

/* static native void statvfs0(long pathAddress, UnixFileStoreAttributes attrs) */
JNIEXPORT void JNICALL
Java_sun_nio_fs_UnixNativeDispatcher_statvfs0(JNIEnv *env, jclass cls, jlong pathAddress, jobject attrs)
{
   (void)cls;
   AliStatfs st;
   const int error = ali262_statfs((const char *)(uintptr_t)pathAddress, &st);
   if (error) {
      ali262_unix_exception(env, error);
      return;
   }
   static const char *const names[] = {"f_frsize", "f_blocks", "f_bfree", "f_bavail"};
   const jlong values[] = {(jlong)st.f_bsize, (jlong)st.f_blocks, (jlong)st.f_bfree,
                           st.f_bavail < 0 ? 0 : (jlong)st.f_bavail};
   jclass c = (*env)->GetObjectClass(env, attrs);
   for (unsigned i = 0; i < 4; i++) {
      jfieldID f = (*env)->GetFieldID(env, c, names[i], "J");
      if (f == NULL)
         return;
      (*env)->SetLongField(env, attrs, f, values[i]);
   }
}

/* BsdNativeDispatcher. The console's libkernel has no getfsstat, so the table is the set of distinct
 * mounts behind the directories a game can use, each read with fstatfs. A path whose mount is not listed
 * makes Files.getFileStore throw IOException("Mount point not found"), which callers handle. */
typedef struct {
   unsigned count, pos;
   struct { char from[88], on[88], type[16]; int readonly; } rows[16];
} AliMounts;
static jfieldID ali262_entry_name, ali262_entry_dir, ali262_entry_fstype, ali262_entry_opts;

JNIEXPORT void JNICALL
Java_sun_nio_fs_BsdNativeDispatcher_initIDs(JNIEnv *env, jclass cls)
{
   (void)cls;
   jclass c = (*env)->FindClass(env, "sun/nio/fs/UnixMountEntry");
   if (c == NULL)
      return;
   ali262_entry_name = (*env)->GetFieldID(env, c, "name", "[B");
   ali262_entry_dir = ali262_entry_name ? (*env)->GetFieldID(env, c, "dir", "[B") : NULL;
   ali262_entry_fstype = ali262_entry_dir ? (*env)->GetFieldID(env, c, "fstype", "[B") : NULL;
   ali262_entry_opts = ali262_entry_fstype ? (*env)->GetFieldID(env, c, "opts", "[B") : NULL;
}

JNIEXPORT jlong JNICALL
Java_sun_nio_fs_BsdNativeDispatcher_getfsstat(JNIEnv *env, jclass cls)
{
   (void)cls;
   static const char *const roots[] = {"/", "/data", "/data/ps4java", "/user", "/user/data", "/app0",
                                       "/system", "/system_data", "/mnt/usb0", "/mnt/usb1", "/preinst"};
   AliMounts *m = (AliMounts *)calloc(1, sizeof(AliMounts));
   if (m == NULL) {
      ali262_unix_exception(env, ENOMEM);
      return 0;
   }
   for (unsigned r = 0; r < sizeof(roots) / sizeof(roots[0]) && m->count < 16; r++) {
      AliStatfs st;
      if (ali262_statfs(roots[r], &st) || st.f_mntonname[0] != '/')
         continue;
      unsigned i = 0;
      while (i < m->count && strcmp(m->rows[i].on, st.f_mntonname) != 0)
         i++;
      if (i < m->count)
         continue;
      memcpy(m->rows[i].from, st.f_mntfromname, 88);
      memcpy(m->rows[i].on, st.f_mntonname, 88);
      memcpy(m->rows[i].type, st.f_fstypename, 16);
      m->rows[i].readonly = (st.f_flags & ALI_MNT_RDONLY) != 0;
      m->count++;
   }
   return (jlong)(uintptr_t)m;
}

static int
ali262_set_bytes(JNIEnv *env, jobject entry, jfieldID field, const char *text)
{
   const jsize len = (jsize)strlen(text);
   jbyteArray bytes = (*env)->NewByteArray(env, len);
   if (bytes == NULL)
      return -1;
   (*env)->SetByteArrayRegion(env, bytes, 0, len, (const jbyte *)text);
   (*env)->SetObjectField(env, entry, field, bytes);
   (*env)->DeleteLocalRef(env, bytes);
   return 0;
}

JNIEXPORT jint JNICALL
Java_sun_nio_fs_BsdNativeDispatcher_fsstatEntry(JNIEnv *env, jclass cls, jlong value, jobject entry)
{
   (void)cls;
   AliMounts *m = (AliMounts *)(uintptr_t)value;
   if (m == NULL || m->pos >= m->count || ali262_entry_opts == NULL)
      return -1;
   const unsigned i = m->pos++;
   if (ali262_set_bytes(env, entry, ali262_entry_name, m->rows[i].from) ||
       ali262_set_bytes(env, entry, ali262_entry_dir, m->rows[i].on) ||
       ali262_set_bytes(env, entry, ali262_entry_fstype, m->rows[i].type) ||
       ali262_set_bytes(env, entry, ali262_entry_opts, m->rows[i].readonly ? "ro" : ""))
      return -1;
   return 0;
}

JNIEXPORT void JNICALL
Java_sun_nio_fs_BsdNativeDispatcher_endfsstat(JNIEnv *env, jclass cls, jlong value)
{
   (void)env; (void)cls;
   free((void *)(uintptr_t)value);
}

/* ================================ File times =============================== */

static void
ali262_timevals(AliTimeval tv[2], jlong accessNanos, jlong modifiedNanos)
{
   const jlong in[2] = {accessNanos, modifiedNanos};
   for (int i = 0; i < 2; i++) {
      jlong s = in[i] / 1000000000, ns = in[i] % 1000000000;
      if (ns < 0) {
         ns += 1000000000;
         s -= 1;
      }
      tv[i].tv_sec = s;
      tv[i].tv_usec = ns / 1000;
   }
}

/* FreeBSD 9 has no futimens/utimensat; futimes/utimes take microseconds, which is what FAT/exFAT/UFS on
 * the console store anyway. */
JNIEXPORT void JNICALL
Java_sun_nio_fs_UnixNativeDispatcher_futimens0(JNIEnv *env, jclass cls, jint fd, jlong accessTime,
                                               jlong modificationTime)
{
   (void)cls;
   AliTimeval tv[2];
   ali262_timevals(tv, accessTime, modificationTime);
   const int rc = ali262_futimes(fd, tv);
   if (rc != 0)
      ali262_unix_exception(env, ali262_sce_errno(rc));
}

JNIEXPORT void JNICALL
Java_sun_nio_fs_UnixNativeDispatcher_utimensat0(JNIEnv *env, jclass cls, jint fd, jlong pathAddress,
                                                jlong accessTime, jlong modificationTime, jint flags)
{
   (void)cls; (void)flags; /* there are no symbolic links on the console's writable file systems */
   const char *path = (const char *)(uintptr_t)pathAddress;
   if (fd != ALI_AT_FDCWD && path[0] != '/') {
      ali262_unix_exception(env, ENOTSUP);
      return;
   }
   AliTimeval tv[2];
   ali262_timevals(tv, accessTime, modificationTime);
   const int rc = ali262_utimes(path, tv);
   if (rc != 0)
      ali262_unix_exception(env, ali262_sce_errno(rc));
}

/* ====================== Links (not offered by the kernel) ================== */
/* The application kernel interface exports no link/symlink/readlink (the SDK libc versions are ENOSYS
 * stubs). Answer with the same errno as a UnixException, which Java turns into an IOException:
 * Minecraft's file fixer then copies instead of linking. */
JNIEXPORT void JNICALL
Java_sun_nio_fs_UnixNativeDispatcher_link0(JNIEnv *env, jclass cls, jlong existing, jlong created)
{
   (void)cls; (void)existing; (void)created;
   ali262_unix_exception(env, ENOSYS);
}

JNIEXPORT void JNICALL
Java_sun_nio_fs_UnixNativeDispatcher_symlink0(JNIEnv *env, jclass cls, jlong target, jlong link)
{
   (void)cls; (void)target; (void)link;
   ali262_unix_exception(env, ENOSYS);
}

JNIEXPORT jbyteArray JNICALL
Java_sun_nio_fs_UnixNativeDispatcher_readlink0(JNIEnv *env, jclass cls, jlong path)
{
   (void)cls; (void)path;
   ali262_unix_exception(env, ENOSYS);
   return NULL;
}

/* ============================ Mapped byte buffers ========================== */

JNIEXPORT void JNICALL
Java_java_nio_MappedMemoryUtils_registerNatives(JNIEnv *env, jclass cls)
{
   (void)env; (void)cls;
}

/* The console has no mincore for application processes; report resident, as upstream does where the
 * query is unavailable, and let load0 fault the pages in by touching them. */
JNIEXPORT jboolean JNICALL
Java_java_nio_MappedMemoryUtils_isLoaded0(JNIEnv *env, jclass cls, jlong address, jlong len, jlong numPages)
{
   (void)env; (void)cls; (void)address; (void)len; (void)numPages;
   return JNI_TRUE;
}

JNIEXPORT void JNICALL
Java_java_nio_MappedMemoryUtils_load0(JNIEnv *env, jclass cls, jlong address, jlong len)
{
   (void)env; (void)cls;
   volatile const unsigned char *p = (volatile const unsigned char *)(uintptr_t)address;
   unsigned sum = 0;
   for (jlong off = 0; off < len; off += 4096)
      sum += p[off];
   (void)sum;
}

JNIEXPORT void JNICALL
Java_java_nio_MappedMemoryUtils_unload0(JNIEnv *env, jclass cls, jlong address, jlong len)
{
   (void)env; (void)cls; (void)address; (void)len;
}

/* As upstream (unix MappedMemoryUtils.c): msync the range. The descriptor Java passes here is the invalid one
 * from duplicateForMapping and must not be used. FreeBSD MS_SYNC is 0 (the SDK header has the Linux value). */
JNIEXPORT void JNICALL
Java_java_nio_MappedMemoryUtils_force0(JNIEnv *env, jclass cls, jobject fdo, jlong address, jlong len)
{
   (void)cls; (void)fdo;
   if (ali262_msync((void *)(uintptr_t)address, (unsigned long)len, 0) != 0)
      JNU_ThrowIOExceptionWithLastError(env, "msync with parameter MS_SYNC failed");
}
