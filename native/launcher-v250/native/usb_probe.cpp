// AliLauncher — created and maintained by AliHashemYT.
// Uses public OpenOrbis kernel calls. Never controls USB formatting/mounting.
#include "usb_probe.h"
#include <orbis/libkernel.h>
#include <fcntl.h>
#include <dirent.h>
#include <jni.h>
#include <string>
#include <stdio.h>
#include <time.h>
#include <type_traits>
#include <vector>
extern "C" int* ali_usb250_errno() __asm__("__error");
static int native_error(){int*p=ali_usb250_errno();return p?*p:EIO;}
static_assert(O_DIRECTORY==0x20000&&O_CLOEXEC==0x100000&&O_NOFOLLOW==0x100,"Public Orbis flags");
static_assert(std::is_same<decltype(&sceKernelOpen),int32_t(*)(const char*,int32_t,OrbisKernelMode)>::value,"Public kernel open ABI");
static_assert(offsetof(struct dirent,d_reclen)==4&&offsetof(struct dirent,d_type)==6&&offsetof(struct dirent,d_namlen)==7&&offsetof(struct dirent,d_name)==8,"Public BSD dirent layout");
static int native_open(const char*p,int f,uint32_t m){return sceKernelOpen(p,f,m);}
static AliUsb250Api api={native_open,sceKernelGetdents,sceKernelClose,native_error};
static std::string mount(unsigned n){return (n<8?"/usb":"/mnt/usb")+std::to_string(n%8);}
static bool allowed(const std::string&p){
 if(p.empty()||p.size()>400||p[0]!='/'||p.back()=='/'||p.find('\0')!=std::string::npos||p.find('\\')!=std::string::npos)return false;
 for(unsigned char c:p)if(c<32||c==127)return false;
 for(size_t at=1;at<=p.size();){size_t end=p.find('/',at);if(end==std::string::npos)end=p.size();std::string part=p.substr(at,end-at);if(part.empty()||part=="."||part=="..")return false;at=end+1;}
 for(unsigned n=0;n<16;n++){auto root=mount(n);if(p==root||p.rfind(root+"/",0)==0)return true;}
 const std::string prefix="/data/ps4java/launcher/v1/instances/";
 if(p.rfind(prefix,0))return false;
 auto slash=p.find('/',prefix.size());if(slash==std::string::npos)return false;
 auto id=p.substr(prefix.size(),slash-prefix.size());if(id.rfind("i-",0)||id.size()>47)return false;
 for(char c:id)if(!((c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='-'))return false;
 auto tail=p.substr(slash);return tail=="/game"||tail.rfind("/game/",0)==0;
}
static jstring scan(JNIEnv*env,jclass){
 std::string json="{\"schema\":1,\"nativeKernelChecks\":true,\"diagnostics\":[";
 unsigned available=0;
 for(unsigned n=0;n<16;n++){
  std::string p=mount(n);auto r=ali_usb250_probe(p.c_str(),api);if(r.accessible)available++;
  if(n)json+=',';
  json+="{\"path\":\""+p+"\",\"openCode\":"+std::to_string(r.openCode)+",\"readCode\":"+std::to_string(r.readCode)+",\"closeCode\":"+std::to_string(r.closeCode)+",\"entrySampleCount\":"+std::to_string(r.entries)+",\"accessible\":"+(r.accessible?"true":"false")+"}";
 }
 json+="],\"accessibleCount\":"+std::to_string(available)+"}";
 // Fixed mount names/codes only: never file names, paths supplied by users or
 // account information. One bounded diagnostic append per explicit scan.
 FILE*f=fopen("/data/ps4java/launcher/v1/usb-native-2.50.jsonl","ab");
 if(f){fprintf(f,"{\"time\":%lld,\"probe\":%s}\n",(long long)time(nullptr),json.c_str());fclose(f);}
 return env->NewStringUTF(json.c_str());
}
static jint directory(JNIEnv*env,jclass,jbyteArray bytes){
 if(!bytes)return EINVAL;jsize n=env->GetArrayLength(bytes);if(n<=0||n>400)return ENAMETOOLONG;
 std::string path(size_t(n),'\0');env->GetByteArrayRegion(bytes,0,n,(jbyte*)path.data());if(env->ExceptionCheck())return EFAULT;
 if(!allowed(path))return EPERM;
 auto r=ali_usb250_probe(path.c_str(),api);return r.openCode?r.openCode:r.readCode?r.readCode:r.closeCode;
}
extern "C" int ali_usb250_register(JNIEnv*env){
 if(!env)return EINVAL;jclass cls=env->FindClass("org/ps4java/services/NativeUsb");if(!cls||env->ExceptionCheck())return ENOENT;
 JNINativeMethod methods[]={{const_cast<char*>("scan0"),const_cast<char*>("()Ljava/lang/String;"),(void*)scan},{const_cast<char*>("directory0"),const_cast<char*>("([B)I"),(void*)directory}};
 int c=env->RegisterNatives(cls,methods,2);env->DeleteLocalRef(cls);return c||env->ExceptionCheck()?EPROTO:0;
}
