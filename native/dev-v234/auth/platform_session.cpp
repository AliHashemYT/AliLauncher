// AliLauncher — created and maintained by AliHashemYT.
// Public OpenOrbis SaveData API. Credentials never enter the shared /data tree.
#include "platform_session.h"
#include "session_slot.h"
#include "store.h"
#ifdef ALI_SCOPED_STORAGE_HOST_TEST
#include "StorageHostApi.h"
#else
#include <orbis/SaveData.h>
#include <orbis/Sysmodule.h>
#include <orbis/UserService.h>
#endif
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <mutex>
#include <vector>
#include <string>
#include <set>
#include <time.h>
namespace {
std::mutex mutex; bool initialized=false; int lastCode=0;
// Suppress a stale background refresh after native Sign Out in this process.
// The launcher starts a fresh process for the next account session.
std::set<std::string>signedOutClients;
constexpr size_t limit=65536;
const char*pref="/data/ps4java/launcher/v1/account-platform.ini";
void erase(std::vector<unsigned char>&v){volatile unsigned char*p=v.data();for(size_t n=0;n<v.size();++n)p[n]=0;v.clear();}
void trace(const char*op,int code){FILE*f=fopen("/data/ps4java/launcher/v1/account-storage-2.27.jsonl","ab");if(f){fprintf(f,"{\"stage\":\"%s\",\"code\":%d,\"utcSeconds\":%lld}\n",op,code,(long long)time(nullptr));fclose(f);}}
struct Mount {
 OrbisSaveDataMountPoint point={};bool mounted=false;std::string root;
 int open(){
  int c=0;
  if(!initialized){c=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SAVE_DATA);trace("module_load",c);if(c)return c;c=sceSaveDataInitialize3(0);trace("initialize3",c);if(c)return c;initialized=true;}
  int32_t user=-1;c=sceUserServiceGetInitialUser(&user);trace("initial_user",c);if(c||user<0)return c?c:EINVAL;
  OrbisSaveDataDirName dir={};strcpy(dir.data,"ORBISACCOUNT1");OrbisSaveDataMount2 request={};request.userId=user;request.dirName=&dir;request.blocks=ORBIS_SAVE_DATA_BLOCKS_MIN2;request.mountMode=ORBIS_SAVE_DATA_MOUNT_MODE_RDWR|ORBIS_SAVE_DATA_MOUNT_MODE_CREATE2;
  OrbisSaveDataMountResult result={};c=sceSaveDataMount2(&request,&result);trace("mount_create2",c);
  // Retry only this app/user's dedicated slot. A missing CREATE2 mount may
  // require the explicit first-create operation on this firmware environment.
  if((uint32_t)c==0x809f0008U){request.mountMode=ORBIS_SAVE_DATA_MOUNT_MODE_RDWR|ORBIS_SAVE_DATA_MOUNT_MODE_CREATE;result={};c=sceSaveDataMount2(&request,&result);trace("mount_first_create",c);
   if((uint32_t)c==0x809f0007U){request.mountMode=ORBIS_SAVE_DATA_MOUNT_MODE_RDWR;result={};c=sceSaveDataMount2(&request,&result);trace("mount_existing",c);}}
  if(c)return c;
  memcpy(point.data,result.mountPathName,sizeof(point.data));mounted=true;
  // Only the system's returned app save mount, never an arbitrary filesystem path.
  size_t n=strnlen(point.data,sizeof(point.data));
  if(n<10||n>=sizeof(point.data)||strncmp(point.data,"/savedata",9))return EINVAL;
  for(size_t i=9;i<n;i++)if(point.data[i]<'0'||point.data[i]>'9')return EINVAL;
  root=point.data;
#ifdef ALI_SCOPED_STORAGE_HOST_TEST
  root=ali_storage_host_root(); // Regular-file PC fixture, no encryption claim.
#endif
  return 0;
 }
 int close(){if(!mounted)return 0;int c=sceSaveDataUmount(&point);if(!c)mounted=false;return c;}
 ~Mount(){if(mounted){int c=close();if(c)trace("unmount_failed",c);}}
};
int readFile(const std::string&p,std::vector<unsigned char>&bytes){
 int fd=open(p.c_str(),O_RDONLY|O_NOFOLLOW);if(fd<0)return errno;struct stat st={};int c=0;
 if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<1||(size_t)st.st_size>limit)c=EINVAL;
 if(!c){bytes.resize((size_t)st.st_size);size_t at=0;while(at<bytes.size()){ssize_t n=read(fd,bytes.data()+at,bytes.size()-at);if(n<0&&errno==EINTR)continue;if(n<=0){c=n<0?errno:EIO;break;}at+=(size_t)n;}}
 if(::close(fd)&&!c)c=errno;if(c)erase(bytes);return c;
}
int writeFile(const std::string&p,const std::vector<unsigned char>&bytes){
 if(bytes.empty()||bytes.size()>limit)return EINVAL;
 std::string temporary=p+".pending";int fd=open(temporary.c_str(),O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW,0600);if(fd<0)return errno;
 int c=0;size_t at=0;while(at<bytes.size()){ssize_t n=write(fd,bytes.data()+at,bytes.size()-at);if(n<0&&errno==EINTR)continue;if(n<=0){c=n<0?errno:EIO;break;}at+=(size_t)n;}
 if(!c&&fsync(fd))c=errno;if(::close(fd)&&!c)c=errno;
 if(!c&&rename(temporary.c_str(),p.c_str()))c=errno;
 if(c)unlink(temporary.c_str());return c;
}
int transaction(int operation,std::vector<unsigned char>&bytes,const std::string*clientSlot=nullptr){
 if(clientSlot&&operation!=3&&signedOutClients.count(*clientSlot))return ECANCELED;
 const std::string session=clientSlot?*clientSlot:"/refresh-session";
 const std::string health=clientSlot?*clientSlot+".health":"/health";
 Mount save;int c=save.open();if(c){trace("mount_failed",c);return c;}
 if(operation==0){ // Round trip nonsecret data across two separate mount lifetimes.
  std::vector<unsigned char> marker={'O','R','B','1','8','9'};c=writeFile(save.root+health,marker);
  int u=save.close();if(!c)c=u;if(!c)c=save.open();std::vector<unsigned char>read;
  if(!c)c=readFile(save.root+health,read);if(!c&&read!=marker)c=EIO;erase(read);
 }else if(operation==1){c=readFile(save.root+session,bytes);if(c==ENOENT)c=0;}
 else if(operation==2)c=writeFile(save.root+session,bytes);
 else if(operation==3){for(const char*s:{"",".pending"})if(unlink((save.root+session+s).c_str())&&errno!=ENOENT&&!c)c=errno;}
 else c=EINVAL;
 int u=save.close();if(!c)c=u;trace(clientSlot?(operation==0?"client_probe":operation==1?"client_read":operation==2?"client_write":"client_forget"):(operation==0?"probe":operation==1?"read":operation==2?"write":"forget"),c);return c;
}
void error(JNIEnv*env,int code){char text[96];snprintf(text,sizeof(text),"PS4 account SaveData failed (0x%08x)",(unsigned)code);env->ThrowNew(env->FindClass("java/io/IOException"),text);}
jint JNICALL probe(JNIEnv*,jclass){std::lock_guard<std::mutex>lock(mutex);std::vector<unsigned char>b;return lastCode=transaction(0,b);}
jbyteArray JNICALL readSession(JNIEnv*env,jclass){std::lock_guard<std::mutex>lock(mutex);std::vector<unsigned char>b;int c=lastCode=transaction(1,b);if(c){erase(b);error(env,c);return nullptr;}jbyteArray value=nullptr;if(!b.empty()){value=env->NewByteArray((jsize)b.size());if(value)env->SetByteArrayRegion(value,0,(jsize)b.size(),(const jbyte*)b.data());}erase(b);return value;}
void JNICALL writeSession(JNIEnv*env,jclass,jbyteArray input){std::lock_guard<std::mutex>lock(mutex);jsize n=input?env->GetArrayLength(input):0;if(n<1||n>(jsize)limit){error(env,EINVAL);return;}std::vector<unsigned char>b((size_t)n);env->GetByteArrayRegion(input,0,n,(jbyte*)b.data());int c=env->ExceptionCheck()?EINVAL:transaction(2,b);erase(b);lastCode=c;if(c&&!env->ExceptionCheck())error(env,c);}
void JNICALL forget(JNIEnv*env,jclass){int c=orbiscraft_platform_session_forget();if(c)error(env,c);}
jboolean JNICALL enabled(JNIEnv*,jclass){return orbiscraft_platform_session_enabled();}
bool scopedSlot(JNIEnv*env,jstring client,std::string&slot){
 if(!client||env->GetStringUTFLength(client)!=36){error(env,EINVAL);return false;}
 const char*text=env->GetStringUTFChars(client,nullptr);if(!text)return false;
 bool valid=ali_account_client_slot(text,slot);env->ReleaseStringUTFChars(client,text);
 if(!valid)error(env,EINVAL);return valid;
}
jint JNICALL scopedProbe(JNIEnv*env,jclass,jstring client){
 std::string slot;if(!scopedSlot(env,client,slot))return EINVAL;
 std::lock_guard<std::mutex>lock(mutex);std::vector<unsigned char>b;return lastCode=transaction(0,b,&slot);
}
jbyteArray JNICALL scopedRead(JNIEnv*env,jclass,jstring client){
 std::string slot;if(!scopedSlot(env,client,slot))return nullptr;
 std::lock_guard<std::mutex>lock(mutex);std::vector<unsigned char>b;int c=lastCode=transaction(1,b,&slot);
 if(c){erase(b);error(env,c);return nullptr;}jbyteArray result=nullptr;
 if(!b.empty()){result=env->NewByteArray((jsize)b.size());if(result)env->SetByteArrayRegion(result,0,(jsize)b.size(),(const jbyte*)b.data());}erase(b);return result;
}
void JNICALL scopedWrite(JNIEnv*env,jclass,jstring client,jbyteArray input){
 std::string slot;if(!scopedSlot(env,client,slot))return;
 std::lock_guard<std::mutex>lock(mutex);jsize n=input?env->GetArrayLength(input):0;
 if(n<1||n>(jsize)limit){error(env,EINVAL);return;}std::vector<unsigned char>b((size_t)n);
 env->GetByteArrayRegion(input,0,n,(jbyte*)b.data());int c=env->ExceptionCheck()?EINVAL:transaction(2,b,&slot);erase(b);lastCode=c;if(c&&!env->ExceptionCheck())error(env,c);
}
void JNICALL scopedForget(JNIEnv*env,jclass,jstring client){
 std::string slot;if(!scopedSlot(env,client,slot))return;
 std::lock_guard<std::mutex>lock(mutex);std::vector<unsigned char>b;int c=lastCode=transaction(3,b,&slot);if(c)error(env,c);
}
}
extern "C" bool orbiscraft_platform_session_enabled(){FILE*f=fopen(pref,"rb");if(!f)return true;char b[64]={};bool off=fgets(b,sizeof(b),f)&&!strcmp(b,"mode=memory\n");fclose(f);return !off;}
extern "C" int orbiscraft_platform_session_preference(bool on){return lc_atomic(pref,on?"mode=platform\n":"mode=memory\n");}
extern "C" int orbiscraft_platform_session_forget(){std::lock_guard<std::mutex>lock(mutex);std::vector<unsigned char>b;return lastCode=transaction(3,b);}
extern "C" int orbiscraft_platform_session_forget_client(const char*client){
 std::string slot;if(!ali_account_client_slot(client,slot))return EINVAL;
 std::lock_guard<std::mutex>lock(mutex);signedOutClients.insert(slot);std::vector<unsigned char>b;return lastCode=transaction(3,b,&slot);
}
extern "C" int orbiscraft_platform_session_register(JNIEnv*env){
 jclass type=env->FindClass("org/ps4java/auth/PlatformSession");if(!type)return ENOENT;
 JNINativeMethod m[]={{(char*)"probe",(char*)"()I",(void*)probe},{(char*)"read",(char*)"()[B",(void*)readSession},{(char*)"write",(char*)"([B)V",(void*)writeSession},{(char*)"forget",(char*)"()V",(void*)forget},{(char*)"enabled",(char*)"()Z",(void*)enabled}};
 int c=env->RegisterNatives(type,m,sizeof(m)/sizeof(m[0]));env->DeleteLocalRef(type);if(c)return c;
 type=env->FindClass("org/ps4java/auth/ClientSession");if(!type)return ENOENT;
 JNINativeMethod scoped[]={{(char*)"probeClient",(char*)"(Ljava/lang/String;)I",(void*)scopedProbe},{(char*)"readClient",(char*)"(Ljava/lang/String;)[B",(void*)scopedRead},{(char*)"writeClient",(char*)"(Ljava/lang/String;[B)V",(void*)scopedWrite},{(char*)"forgetClient",(char*)"(Ljava/lang/String;)V",(void*)scopedForget}};
 c=env->RegisterNatives(type,scoped,sizeof(scoped)/sizeof(scoped[0]));env->DeleteLocalRef(type);return c;
}
