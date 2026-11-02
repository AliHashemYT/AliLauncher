// HOST TEST ONLY: synthetic BSD structures exercise the actual JNI adapter.
#include "../network-interface-v1/network_interface.cpp"
static int fixture_mode;
static NativeIf nodes[3];
static unsigned char loopip[16]={16,2,0,0,127,0,0,1};
static unsigned char ip[16]={16,2,0,0,192,0,2,5};
static unsigned char mask[16]={16,2,0,0,255,255,255,0};
static unsigned char broadcast[16]={16,2,0,0,192,0,2,255};
static unsigned char linkaddr[32]={22,18,7,0,6,8,6,0,'f','i','x','t','u','r','e','0',2,3,4,5,6,7};
static int fixture_get(NativeIf** out){
 if(fixture_mode==1)return -1;
 nodes[0]={nodes+1,"lo0",1|8|0x40,loopip,nullptr,nullptr,nullptr};
 nodes[1]={nodes+2,"fixture0",1|2|0x40|0x8000,ip,mask,broadcast,nullptr};
 nodes[2]={nullptr,"fixture0",1|2|0x40|0x8000,linkaddr,nullptr,nullptr,nullptr};
 mask[5]=255;linkaddr[6]=6;
 if(fixture_mode==2)mask[5]=127; // non-contiguous subnet mask
 if(fixture_mode==3)nodes[2].next=nodes; // bounded cycle
 if(fixture_mode==4)nodes[1].name=nullptr;
 if(fixture_mode==5)linkaddr[6]=33; // sockaddr_dl bounds
 *out=nodes;
 if(fixture_mode==6)reinterpret_cast<uint64_t*>(out)[1]^=1; // output canary
 return 0;
}
static void fixture_free(NativeIf*){}
static unsigned fixture_index(const char* name){return !strcmp(name,"lo0")?1:7;}
extern "C" void* ps4jvm_module_open(const char*){return reinterpret_cast<void*>(1);}
extern "C" int ps4jvm_module_lookup(void*,const char* symbol,void** value){
 if(!strcmp(symbol,"getifaddrs"))*value=reinterpret_cast<void*>(&fixture_get);
 else if(!strcmp(symbol,"freeifaddrs"))*value=reinterpret_cast<void*>(&fixture_free);
 else if(!strcmp(symbol,"if_nametoindex"))*value=reinterpret_cast<void*>(&fixture_index);
 else return -1;return 0;
}
extern "C" JNIEXPORT void JNICALL Java_org_ps4java_launch_NetworkFixture_mode(JNIEnv*,jclass,jint value){fixture_mode=value;}
extern "C" JNIEXPORT jboolean JNICALL Java_org_ps4java_launch_NetworkFixture_bound(JNIEnv* e,jclass,jobject ip){return Java_java_net_NetworkInterface_boundInetAddress0(e,e->FindClass("java/net/NetworkInterface"),ip);}
#define ENTRY(name,sig) {const_cast<char*>(#name),const_cast<char*>(sig),reinterpret_cast<void*>(&Java_java_net_NetworkInterface_##name)}
extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm,void*){
 JNIEnv* e=nullptr;if(vm->GetEnv(reinterpret_cast<void**>(&e),JNI_VERSION_1_8)!=JNI_OK)return JNI_ERR;
 jclass c=e->FindClass("java/net/NetworkInterface");if(!c)return JNI_ERR;
 JNINativeMethod methods[]={ENTRY(init,"()V"),ENTRY(getAll,"()[Ljava/net/NetworkInterface;"),ENTRY(getByName0,"(Ljava/lang/String;)Ljava/net/NetworkInterface;"),ENTRY(getByIndex0,"(I)Ljava/net/NetworkInterface;"),ENTRY(getByInetAddress0,"(Ljava/net/InetAddress;)Ljava/net/NetworkInterface;"),ENTRY(boundInetAddress0,"(Ljava/net/InetAddress;)Z"),ENTRY(isUp0,"(Ljava/lang/String;I)Z"),ENTRY(isLoopback0,"(Ljava/lang/String;I)Z"),ENTRY(isP2P0,"(Ljava/lang/String;I)Z"),ENTRY(supportsMulticast0,"(Ljava/lang/String;I)Z"),ENTRY(getMacAddr0,"([BLjava/lang/String;I)[B"),ENTRY(getMTU0,"(Ljava/lang/String;I)I")};
 if(e->RegisterNatives(c,methods,sizeof(methods)/sizeof(methods[0]))!=JNI_OK)return JNI_ERR;
 Java_java_net_NetworkInterface_init(e,c);return e->ExceptionCheck()?JNI_ERR:JNI_VERSION_1_8;
}
