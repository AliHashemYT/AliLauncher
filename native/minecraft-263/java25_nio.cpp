// AliLauncher by AliHashemYT. Java25 NIO bootstrap over checked Orbis metadata.
// No Java17 VM layouts; signatures come from javac25 -h for this source image.
#include "orbis_metadata.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
extern "C" {
#include "jni_util.h"
}
#include <atomic>
#include <errno.h>
#include <string.h>
namespace {
const char* const names[]={"st_mode","st_ino","st_dev","st_rdev","st_nlink","st_uid","st_gid","st_size",
    "st_atime_sec","st_atime_nsec","st_mtime_sec","st_mtime_nsec","st_ctime_sec","st_ctime_nsec"};
const char* const types[]={"I","J","J","J","I","I","I","J","J","J","J","J","J","J"};
std::atomic<jfieldID> fields[14];
std::atomic<bool> ready{false};
void unix_exception(JNIEnv* env,int error){
    jobject value=JNU_NewObjectByName(env,"sun/nio/fs/UnixException","(I)V",error);
    if(value){env->Throw(static_cast<jthrowable>(value));env->DeleteLocalRef(value);}
}
}
extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_init(JNIEnv* env,jclass){
    if(ready.load(std::memory_order_acquire))return 0;
    jclass c=env->FindClass("sun/nio/fs/UnixFileAttributes");if(!c)return 0;
    jfieldID found[14]={};
    for(unsigned i=0;i<14;++i){found[i]=env->GetFieldID(c,names[i],types[i]);if(!found[i]){env->DeleteLocalRef(c);return 0;}}
    for(unsigned i=0;i<14;++i)fields[i].store(found[i],std::memory_order_relaxed);
    ready.store(true,std::memory_order_release);env->DeleteLocalRef(c);
    // No openat, xattr or birthtime capability is implemented/advertised.
    return 0;
}
extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_stat0(JNIEnv* env,jclass,jlong address,jobject attrs){
    // Java25 changed this ABI from void/throw to int errno. Preserve that!
    if(!ready.load(std::memory_order_acquire))return EINVAL;
    if(!attrs){JNU_ThrowNullPointerException(env,"UnixFileAttributes");return EINVAL;}
    Ps4jvmNioMetadata value={};
    int code=ps4jvm_nio_read_metadata(reinterpret_cast<const char*>(static_cast<uintptr_t>(address)),&value);
    if(code)return code;
    const jlong values[]={value.mode,value.inode,value.device,value.rdevice,value.links,
        static_cast<jint>(value.uid),static_cast<jint>(value.gid),value.bytes,
        value.access_seconds,value.access_nanoseconds,value.modified_seconds,value.modified_nanoseconds,
        value.changed_seconds,value.changed_nanoseconds};
    for(unsigned i=0;i<14;++i){jfieldID f=fields[i].load(std::memory_order_relaxed);
        if(types[i][0]=='I')env->SetIntField(attrs,f,static_cast<jint>(values[i]));else env->SetLongField(attrs,f,values[i]);}
    return 0;
}
extern "C" JNIEXPORT jbyteArray JNICALL Java_sun_nio_fs_UnixNativeDispatcher_getcwd(JNIEnv* env,jclass){
    // SDK getcwd is ENOSYS. Do not fabricate cwd. The VM opts into the real
    // upstream sun.nio.fs.chdirAllowed path: resolve against absolute user.dir.
    char path[PS4JVM_NIO_PATH_BYTES];size_t bytes=0;int code=ps4jvm_nio_current_directory(path,sizeof(path),&bytes);
    if(code){unix_exception(env,code);return nullptr;}
    jbyteArray output=env->NewByteArray(static_cast<jsize>(bytes));
    if(output)env->SetByteArrayRegion(output,0,static_cast<jsize>(bytes),reinterpret_cast<const jbyte*>(path));return output;
}
extern "C" JNIEXPORT jbyteArray JNICALL Java_sun_nio_fs_UnixNativeDispatcher_strerror(JNIEnv* env,jclass,jint error){
    const char* text=ps4jvm_nio_error_message(error);jsize bytes=static_cast<jsize>(strlen(text));
    jbyteArray output=env->NewByteArray(bytes);if(output)env->SetByteArrayRegion(output,0,bytes,reinterpret_cast<const jbyte*>(text));return output;
}
extern "C" JNIEXPORT jboolean JNICALL Java_sun_nio_fs_UnixNativeDispatcher_fchmodatNoFollowSupported0(JNIEnv*,jclass){return JNI_FALSE;}
