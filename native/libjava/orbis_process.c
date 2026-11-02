/* Original Orbis ProcessHandle adapter. Process enumeration and foreign-process
 * metadata have no verified ABI and fail explicitly. Optional Info fields stay
 * unavailable rather than borrowing Linux /proc or guessing kinfo_proc layouts.
 * This source is not evidence of Java/JNI execution or process creation support.
 */
#include "jni.h"
#include "jni_util.h"
#include "ProcessHandleImpl_unix.h"
#include <errno.h>
#include <unistd.h>
_Static_assert(sizeof(pid_t) == 4, "Orbis process IDs use the verified 32-bit SDK type");

void os_initNative(JNIEnv *env, jclass clazz) {
    (void)clazz;
    if (getpid() <= 0)
        JNU_ThrowByName(env, "java/lang/IllegalStateException", "Orbis current PID unavailable");
}

jint os_getChildren(JNIEnv *env, jlong pid, jlongArray children,
                    jlongArray parents, jlongArray starts) {
    (void)pid; (void)children; (void)parents; (void)starts;
    JNU_ThrowByName(env, "java/lang/UnsupportedOperationException",
                   "Orbis process enumeration is not implemented");
    return -1;
}

pid_t os_getParentPidAndTimings(JNIEnv *env, pid_t pid, jlong *total, jlong *start) {
    /* Zero means a known living process with unknown start time in upstream
     * isAlive0. Info.info0 separately converts that sentinel to unavailable. */
    if (total) *total = -1;
    if (start) *start = 0;
    if (!total || !start) {
        errno = EINVAL;
        JNU_ThrowByName(env, "java/lang/IllegalArgumentException", "Missing process timing output");
        return -1;
    }
    const pid_t self = getpid();
    if (self <= 0) {
        errno = EIO;
        JNU_ThrowByName(env, "java/lang/IllegalStateException", "Orbis current PID unavailable");
        return -1;
    }
    if (pid <= 0) { errno = ESRCH; return -1; }
    if (pid != self) {
        errno = ENOTSUP;
        JNU_ThrowByName(env, "java/lang/UnsupportedOperationException",
                       "Orbis foreign-process inspection is not implemented");
        return -1;
    }
    const pid_t parent = getppid();
    if (parent < 0) {
        errno = EIO;
        JNU_ThrowByName(env, "java/lang/IllegalStateException", "Orbis parent PID unavailable");
    }
    return parent;
}

void os_getCmdlineAndUserInfo(JNIEnv *env, jobject info, pid_t pid) {
    (void)env; (void)info; (void)pid;
    /* ProcessHandle.Info permits absent command, arguments and user. The
     * embedding application has no validated process command-line/UID mapping.
     * Leave those optional fields unset; do not invent a PSN user or java path. */
}
