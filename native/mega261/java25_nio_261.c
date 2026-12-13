/* AliLauncher by AliHashemYT. 2.61: Java 25 natives Minecraft 26.3 reaches that the registry lacked.
 *
 * 2.60 PS4 run j25-2945604320: "Create New World" threw
 *   UnsatisfiedLinkError: 'void sun.nio.ch.FileKey.init(java.io.FileDescriptor, long[])'
 * from DirectoryLock.create (FileChannel.tryLock -> FileLockTable -> FileKey.create). The world
 * screen then stayed on "Preparing for world creation".
 *
 * A scan of every native method in the packaged Java 25 image against the 2.53 registry found two
 * more file-system natives on paths Minecraft can take: UnixNativeDispatcher.fstat0 (attributes of an
 * open file) and UnixFileSystem.bufferedCopy0 (Files.copy). They are implemented here with the same
 * semantics as OpenJDK 25's unix sources (FileKey.c, UnixNativeDispatcher.c, UnixFileSystem.c).
 *
 * The kernel is called directly with the explicit 120-byte Orbis stat layout the Java 17 runtime has
 * used since 1.61 (native/openjdk/orbis_file_stat.h), inside guard words, because the SDK's struct stat
 * does not match the console's. No result is invented: every failure becomes the Java exception the
 * upstream code throws. */
#include <jni.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include "jni_util.h"
#include <stddef.h>

/* The Orbis stat layout from native/openjdk/orbis_file_stat.h (C++ there), restated in C with the same
 * size and offset checks. */
typedef struct { int64_t seconds, nanoseconds; } Ps4jvmNativeTimespec;
typedef struct {
   uint32_t device, inode;
   uint16_t mode, links;
   uint32_t uid, gid, rdevice;
   Ps4jvmNativeTimespec access, modified, changed;
   int64_t bytes, blocks;
   uint32_t block_size, flags, generation;
   int32_t spare;
   Ps4jvmNativeTimespec birth;
} Ps4jvmNativeStat;
_Static_assert(sizeof(Ps4jvmNativeStat) == 120, "native stat width");
_Static_assert(offsetof(Ps4jvmNativeStat, mode) == 8, "native mode offset");
_Static_assert(offsetof(Ps4jvmNativeStat, access) == 24, "native time offset");
_Static_assert(offsetof(Ps4jvmNativeStat, bytes) == 72, "native size offset");

extern int ali261_raw_fstat(int, Ps4jvmNativeStat *) __asm__("sceKernelFstat");
extern int64_t ali261_raw_read(int, void *, uint64_t) __asm__("sceKernelRead");
extern int64_t ali261_raw_write(int, const void *, uint64_t) __asm__("sceKernelWrite");

static const uint64_t ali261_guard = UINT64_C(0x5f3a91c2d07e4b68);

/* SCE kernel errors are 0x8002xxxx with the BSD errno in the low half. */
static int
ali261_errno(int64_t code)
{
   const uint32_t value = (uint32_t)code;
   if ((value & 0xffff0000u) == 0x80020000u && (value & 0xffffu) != 0)
      return (int)(value & 0xffffu);
   return EIO;
}

static int
ali261_fstat(int fd, Ps4jvmNativeStat *out)
{
   struct {
      uint64_t before;
      Ps4jvmNativeStat value;
      uint64_t after;
   } s;
   s.before = s.after = ali261_guard;
   memset(&s.value, 0, sizeof(s.value));
   const int code = ali261_raw_fstat(fd, &s.value);
   if (s.before != ali261_guard || s.after != ali261_guard)
      return EFAULT;
   if (code != 0)
      return ali261_errno(code);
   *out = s.value;
   return 0;
}

static void
ali261_unix_exception(JNIEnv *env, int error)
{
   jobject e = JNU_NewObjectByName(env, "sun/nio/fs/UnixException", "(I)V", (jint)error);
   if (e != NULL) {
      (*env)->Throw(env, (jthrowable)e);
      (*env)->DeleteLocalRef(env, e);
   }
}

/* sun.nio.ch.FileKey: private static native void init(FileDescriptor fd, long[] finfo) */
JNIEXPORT void JNICALL
Java_sun_nio_ch_FileKey_init(JNIEnv *env, jclass cls, jobject fdo, jlongArray finfo)
{
   (void)cls;
   if (fdo == NULL || finfo == NULL) {
      JNU_ThrowNullPointerException(env, NULL);
      return;
   }
   jclass fdc = (*env)->GetObjectClass(env, fdo);
   jfieldID fdf = fdc ? (*env)->GetFieldID(env, fdc, "fd", "I") : NULL;
   if (fdf == NULL)
      return; /* NoSuchFieldError is pending */
   const int fd = (*env)->GetIntField(env, fdo, fdf);
   Ps4jvmNativeStat st;
   const int error = ali261_fstat(fd, &st);
   if (error != 0) {
      errno = error;
      JNU_ThrowIOExceptionWithLastError(env, "fstat failed");
      return;
   }
   const jlong values[2] = {(jlong)st.device, (jlong)st.inode};
   (*env)->SetLongArrayRegion(env, finfo, 0, 2, values);
}

/* sun.nio.fs.UnixNativeDispatcher: static native void fstat0(int fd, UnixFileAttributes attrs) */
JNIEXPORT void JNICALL
Java_sun_nio_fs_UnixNativeDispatcher_fstat0(JNIEnv *env, jclass cls, jint fd, jobject attrs)
{
   (void)cls;
   static const char *const names[] = {"st_mode", "st_ino", "st_dev", "st_rdev", "st_nlink", "st_uid", "st_gid",
                                       "st_size", "st_atime_sec", "st_atime_nsec", "st_mtime_sec", "st_mtime_nsec",
                                       "st_ctime_sec", "st_ctime_nsec"};
   static const char *const types[] = {"I", "J", "J", "J", "I", "I", "I", "J", "J", "J", "J", "J", "J", "J"};
   if (attrs == NULL) {
      JNU_ThrowNullPointerException(env, "UnixFileAttributes");
      return;
   }
   Ps4jvmNativeStat st;
   const int error = ali261_fstat(fd, &st);
   if (error != 0) {
      ali261_unix_exception(env, error);
      return;
   }
   const jlong values[14] = {st.mode, st.inode, st.device, st.rdevice, st.links, (jint)st.uid, (jint)st.gid,
                             st.bytes, st.access.seconds, st.access.nanoseconds, st.modified.seconds,
                             st.modified.nanoseconds, st.changed.seconds, st.changed.nanoseconds};
   jclass c = (*env)->GetObjectClass(env, attrs);
   for (unsigned i = 0; i < 14; i++) {
      jfieldID f = (*env)->GetFieldID(env, c, names[i], types[i]);
      if (f == NULL)
         return;
      if (types[i][0] == 'I')
         (*env)->SetIntField(env, attrs, f, (jint)values[i]);
      else
         (*env)->SetLongField(env, attrs, f, values[i]);
   }
}

/* sun.nio.fs.UnixFileSystem: static native void bufferedCopy0(int dst, int src, long address,
 * int transferSize, long cancelAddress) - a read/write loop, as upstream when no direct copy exists. */
JNIEXPORT void JNICALL
Java_sun_nio_fs_UnixFileSystem_bufferedCopy0(JNIEnv *env, jclass cls, jint dst, jint src, jlong address,
                                             jint transferSize, jlong cancelAddress)
{
   (void)cls;
   char *const buf = (char *)(uintptr_t)address;
   volatile jint *const cancel = (volatile jint *)(uintptr_t)cancelAddress;
   if (transferSize <= 0) {
      ali261_unix_exception(env, EINVAL);
      return;
   }
   for (;;) {
      int64_t n = ali261_raw_read(src, buf, (uint64_t)transferSize);
      if (n < 0) {
         const int e = ali261_errno(n);
         if (e == EINTR)
            continue;
         ali261_unix_exception(env, e);
         return;
      }
      if (n == 0)
         return;
      if (cancel != NULL && *cancel != 0) {
         ali261_unix_exception(env, ECANCELED);
         return;
      }
      int64_t off = 0;
      while (off < n) {
         const int64_t w = ali261_raw_write(dst, buf + off, (uint64_t)(n - off));
         if (w < 0) {
            const int e = ali261_errno(w);
            if (e == EINTR)
               continue;
            ali261_unix_exception(env, e);
            return;
         }
         off += w;
      }
   }
}
