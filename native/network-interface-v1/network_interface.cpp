// Project-owned JNI adapter for the native BSD interface enumeration ABI.
// Java classes are unchanged. No synthetic interface, address or MAC is added.
#include <jni.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
#include <pthread.h>
#include "orbis_module_bridge.h"
namespace {
struct NativeIf {NativeIf* next;const char* name;uint32_t flags;const unsigned char* address;const unsigned char* mask;const unsigned char* destination;void* data;};
static_assert(sizeof(NativeIf)==56&&offsetof(NativeIf,address)==24,"public BSD amd64 ifaddrs layout");
struct Row {char name[16];uint32_t index,flags;unsigned char ip[16][4],broadcast[16][4],prefix[16],has_broadcast[16],mac[32];unsigned count,mac_bytes;};
typedef int(*Get)(NativeIf**);typedef void(*Free)(NativeIf*);typedef unsigned(*Index)(const char*);
Get get;Free release;Index index_of;pthread_once_t once=PTHREAD_ONCE_INIT;int resolve_code=-1;
void resolve(){
 void* token=ps4jvm_module_open("/system/common/lib/libSceLibcInternal.sprx");if(!token){resolve_code=1;return;}
 void* a=nullptr,*b=nullptr,*c=nullptr;
 int x=ps4jvm_module_lookup(token,"getifaddrs",&a),y=ps4jvm_module_lookup(token,"freeifaddrs",&b);
 ps4jvm_module_lookup(token,"if_nametoindex",&c);
 if(x||y||!a||!b){resolve_code=2;return;}
 get=reinterpret_cast<Get>(a);release=reinterpret_cast<Free>(b);index_of=reinterpret_cast<Index>(c);resolve_code=0;
 // Keep the module token alive: exported function pointers remain in use.
}
void fail(JNIEnv* env,const char* text){if(env->ExceptionCheck())return;jclass k=env->FindClass("java/net/SocketException");if(k)env->ThrowNew(k,text);}
int snapshot(JNIEnv* env,Row* rows,unsigned* count){
 *count=0;pthread_once(&once,resolve);if(resolve_code){fail(env,"Orbis native getifaddrs export unavailable");return -1;}
 struct {uint64_t before;NativeIf* head;uint64_t after;} box={UINT64_C(0x6a15b09c8d7e1243),nullptr,UINT64_C(0x6a15b09c8d7e1243)};
 int code=get(&box.head);
 if(box.before!=UINT64_C(0x6a15b09c8d7e1243)||box.after!=UINT64_C(0x6a15b09c8d7e1243)){fail(env,"Orbis getifaddrs output canary failure");return -1;}
 if(code){fail(env,"Orbis native getifaddrs failed");return -1;}
 int bad=0;unsigned nodes=0;
 for(NativeIf* p=box.head;p;p=p->next){
  if(++nodes>256||!p->name||strnlen(p->name,16)==16){bad=1;break;}
  unsigned i=0;for(;i<*count;i++)if(!strcmp(rows[i].name,p->name))break;
  if(i==*count){if(*count==32){bad=1;break;}memset(rows+i,0,sizeof(Row));strcpy(rows[i].name,p->name);rows[i].index=index_of?index_of(p->name):0;(*count)++;}
  Row& r=rows[i];r.flags|=p->flags;const unsigned char* sa=p->address;if(!sa)continue;
  unsigned len=sa[0],family=sa[1];if(len<2){bad=1;break;}
  if(family==18){ // Public BSD sockaddr_dl: len,family,index,type,nlen,alen,slen,data.
   if(len<8||unsigned(sa[5])+unsigned(sa[6])+8>len||sa[6]>32){bad=1;break;}
   uint16_t index;memcpy(&index,sa+2,2);if(!r.index)r.index=index;
   if(sa[6]){r.mac_bytes=sa[6];memcpy(r.mac,sa+8+sa[5],r.mac_bytes);}
  }else if(family==2){
   if(len<16||r.count==16){bad=1;break;}unsigned n=r.count++;memcpy(r.ip[n],sa+4,4);
   if(p->mask&&p->mask[0]>=8){unsigned prefix=0;bool zero=false;for(unsigned b=4;b<8;b++)for(int bit=7;bit>=0;bit--){bool one=p->mask[b]&(1<<bit);if(one&&zero)bad=1;if(one)prefix++;else zero=true;}r.prefix[n]=prefix;}
   if((p->flags&2)&&p->destination&&p->destination[0]>=16&&p->destination[1]==2){memcpy(r.broadcast[n],p->destination+4,4);r.has_broadcast[n]=1;}
  }
 }
 if(box.head)release(box.head);
 if(bad){fail(env,"Orbis interface enumeration bounds or ABI validation failed");return -1;}
 return 0;
}
jobject address(JNIEnv* env,const unsigned char* bytes){
 jclass k=env->FindClass("java/net/InetAddress");if(!k)return nullptr;jmethodID m=env->GetStaticMethodID(k,"getByAddress","([B)Ljava/net/InetAddress;");if(!m)return nullptr;
 jbyteArray a=env->NewByteArray(4);if(!a)return nullptr;env->SetByteArrayRegion(a,0,4,reinterpret_cast<const jbyte*>(bytes));jobject result=env->CallStaticObjectMethod(k,m,a);env->DeleteLocalRef(a);env->DeleteLocalRef(k);return result;
}
jobject object(JNIEnv* env,jclass cls,const Row& r){
 jmethodID ctor=env->GetMethodID(cls,"<init>","()V");if(!ctor)return nullptr;jobject value=env->NewObject(cls,ctor);if(!value)return nullptr;
 jclass inet=env->FindClass("java/net/InetAddress"),binding=env->FindClass("java/net/InterfaceAddress");if(!inet||!binding)return nullptr;
 jobjectArray addresses=env->NewObjectArray(r.count,inet,nullptr),bindings=env->NewObjectArray(r.count,binding,nullptr),children=env->NewObjectArray(0,cls,nullptr);if(!addresses||!bindings||!children)return nullptr;
 jmethodID bc=env->GetMethodID(binding,"<init>","()V");jfieldID ba=env->GetFieldID(binding,"address","Ljava/net/InetAddress;"),bb=env->GetFieldID(binding,"broadcast","Ljava/net/Inet4Address;"),bm=env->GetFieldID(binding,"maskLength","S");if(!bc||!ba||!bb||!bm)return nullptr;
 for(unsigned i=0;i<r.count&&!env->ExceptionCheck();i++){jobject ip=address(env,r.ip[i]),b=env->NewObject(binding,bc);if(!ip||!b)return nullptr;env->SetObjectArrayElement(addresses,i,ip);env->SetObjectField(b,ba,ip);env->SetShortField(b,bm,r.prefix[i]);if(r.has_broadcast[i]){jobject broadcast=address(env,r.broadcast[i]);env->SetObjectField(b,bb,broadcast);env->DeleteLocalRef(broadcast);}env->SetObjectArrayElement(bindings,i,b);env->DeleteLocalRef(ip);env->DeleteLocalRef(b);}
 struct Field {const char* name;const char* type;jobject value;} fields[]={{"name","Ljava/lang/String;",env->NewStringUTF(r.name)},{"displayName","Ljava/lang/String;",env->NewStringUTF(r.name)},{"addrs","[Ljava/net/InetAddress;",addresses},{"bindings","[Ljava/net/InterfaceAddress;",bindings},{"childs","[Ljava/net/NetworkInterface;",children}};
 for(auto& f:fields){jfieldID id=env->GetFieldID(cls,f.name,f.type);if(!id||!f.value)return nullptr;env->SetObjectField(value,id,f.value);env->DeleteLocalRef(f.value);}
 jfieldID index=env->GetFieldID(cls,"index","I"),virt=env->GetFieldID(cls,"virtual","Z");if(!index||!virt)return nullptr;env->SetIntField(value,index,r.index);env->SetBooleanField(value,virt,JNI_FALSE);env->DeleteLocalRef(inet);env->DeleteLocalRef(binding);return env->ExceptionCheck()?nullptr:value;
}
bool name_matches(JNIEnv* env,jstring name,const Row& row,int index){if(index>0&&unsigned(index)!=row.index)return false;if(!name)return true;const char* s=env->GetStringUTFChars(name,nullptr);if(!s)return false;bool found=!strcmp(s,row.name);env->ReleaseStringUTFChars(name,s);return found;}
int flags(JNIEnv* env,jstring name,int index){Row rows[32];unsigned count;if(snapshot(env,rows,&count))return -1;for(unsigned i=0;i<count;i++)if(name_matches(env,name,rows[i],index))return rows[i].flags;fail(env,"Native network interface no longer exists");return -1;}
}
extern "C" JNIEXPORT void JNICALL Java_java_net_NetworkInterface_init(JNIEnv* env,jclass cls){
 // Validate actual JDK field layout. Native enumeration errors remain checked
 // SocketExceptions at query time; never poison class initialization with a
 // nonexistent native binding, nor manufacture an interface on native failure.
 const char* names[]={"name","index","addrs","bindings","displayName","virtual","childs","parent"};
 const char* types[]={"Ljava/lang/String;","I","[Ljava/net/InetAddress;","[Ljava/net/InterfaceAddress;","Ljava/lang/String;","Z","[Ljava/net/NetworkInterface;","Ljava/net/NetworkInterface;"};
 for(unsigned i=0;i<8&&!env->ExceptionCheck();i++)if(!env->GetFieldID(cls,names[i],types[i]))return;
}
extern "C" JNIEXPORT jobjectArray JNICALL Java_java_net_NetworkInterface_getAll(JNIEnv* env,jclass cls){Row rows[32];unsigned count;if(snapshot(env,rows,&count))return nullptr;jobjectArray result=env->NewObjectArray(count,cls,nullptr);if(!result)return nullptr;for(unsigned i=0;i<count;i++){jobject value=object(env,cls,rows[i]);if(!value)return nullptr;env->SetObjectArrayElement(result,i,value);env->DeleteLocalRef(value);}return result;}
extern "C" JNIEXPORT jobject JNICALL Java_java_net_NetworkInterface_getByName0(JNIEnv* env,jclass cls,jstring name){Row rows[32];unsigned count;if(snapshot(env,rows,&count))return nullptr;for(unsigned i=0;i<count;i++)if(name_matches(env,name,rows[i],0))return object(env,cls,rows[i]);return nullptr;}
extern "C" JNIEXPORT jobject JNICALL Java_java_net_NetworkInterface_getByIndex0(JNIEnv* env,jclass cls,jint index){Row rows[32];unsigned count;if(snapshot(env,rows,&count))return nullptr;for(unsigned i=0;i<count;i++)if(rows[i].index==unsigned(index))return object(env,cls,rows[i]);return nullptr;}
extern "C" JNIEXPORT jobject JNICALL Java_java_net_NetworkInterface_getByInetAddress0(JNIEnv* env,jclass cls,jobject addr){jclass k=env->GetObjectClass(addr);jmethodID m=env->GetMethodID(k,"getAddress","()[B");if(!m)return nullptr;jbyteArray bytes=(jbyteArray)env->CallObjectMethod(addr,m);if(!bytes||env->ExceptionCheck()||env->GetArrayLength(bytes)!=4)return nullptr;unsigned char ip[4];env->GetByteArrayRegion(bytes,0,4,(jbyte*)ip);Row rows[32];unsigned count;if(snapshot(env,rows,&count))return nullptr;for(unsigned i=0;i<count;i++)for(unsigned n=0;n<rows[i].count;n++)if(!memcmp(ip,rows[i].ip[n],4))return object(env,cls,rows[i]);return nullptr;}
extern "C" JNIEXPORT jboolean JNICALL Java_java_net_NetworkInterface_boundInetAddress0(JNIEnv* e,jclass c,jobject a){jobject found=Java_java_net_NetworkInterface_getByInetAddress0(e,c,a);if(found)e->DeleteLocalRef(found);return found?JNI_TRUE:JNI_FALSE;}
extern "C" JNIEXPORT jboolean JNICALL Java_java_net_NetworkInterface_isUp0(JNIEnv* e,jclass,jstring n,jint i){int f=flags(e,n,i);return f>=0&&(f&1)&&(f&0x40);}
extern "C" JNIEXPORT jboolean JNICALL Java_java_net_NetworkInterface_isLoopback0(JNIEnv* e,jclass,jstring n,jint i){int f=flags(e,n,i);return f>=0&&(f&8);}
extern "C" JNIEXPORT jboolean JNICALL Java_java_net_NetworkInterface_isP2P0(JNIEnv* e,jclass,jstring n,jint i){int f=flags(e,n,i);return f>=0&&(f&0x10);}
extern "C" JNIEXPORT jboolean JNICALL Java_java_net_NetworkInterface_supportsMulticast0(JNIEnv* e,jclass,jstring n,jint i){int f=flags(e,n,i);return f>=0&&(f&0x8000);}
extern "C" JNIEXPORT jbyteArray JNICALL Java_java_net_NetworkInterface_getMacAddr0(JNIEnv* e,jclass,jbyteArray,jstring name,jint index){Row rows[32];unsigned count;if(snapshot(e,rows,&count))return nullptr;for(unsigned i=0;i<count;i++)if(name_matches(e,name,rows[i],index)){if(!rows[i].mac_bytes)return nullptr;jbyteArray a=e->NewByteArray(rows[i].mac_bytes);if(a)e->SetByteArrayRegion(a,0,rows[i].mac_bytes,(const jbyte*)rows[i].mac);return a;}fail(e,"Native network interface no longer exists");return nullptr;}
extern "C" JNIEXPORT jint JNICALL Java_java_net_NetworkInterface_getMTU0(JNIEnv* e,jclass,jstring,jint){fail(e,"Orbis interface MTU query is not implemented");return -1;}
