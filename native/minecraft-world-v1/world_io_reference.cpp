#include <windows.h>
#include <jni.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
struct ReferenceIovec {void* base;size_t bytes;};
static int checks,mode;static int64_t last_offset;static jfieldID fd_field;
static void check(bool ok,const char* text){if(!ok){fprintf(stderr,"FAIL %s\n",text);exit(2);}++checks;}
extern "C" int fdval(JNIEnv* e,jobject object){return e->GetIntField(object,fd_field);}
extern "C" int64_t reference_pwrite(int fd,const void* p,size_t bytes,int64_t offset){check(fd==42&&p&&bytes==20,"pwrite fd/buffer/size ABI");last_offset=offset;if(mode==1)return 0;if(mode>=2){errno=mode==2?35:mode==3?4:5;return -1;}return 3;}
extern "C" int64_t reference_readv(int fd,const ReferenceIovec* p,int count){check(fd==42&&p&&count==2&&p[0].bytes==10&&p[1].bytes==20,"readv iovec ABI");if(mode==1)return 0;if(mode>=2){errno=mode==2?35:mode==3?4:5;return -1;}memcpy(p[0].base,"abc",3);return 3;}
extern "C" void JNU_ThrowIOExceptionWithLastError(JNIEnv* e,const char* text){(void)text;char message[64];snprintf(message,sizeof(message),"errno=%d",errno);jclass type=e->FindClass("java/io/IOException");if(type)e->ThrowNew(type,message);}
extern "C" int Java_sun_nio_ch_FileDispatcherImpl_pwrite0(JNIEnv*,jclass,jobject,jlong,jint,jlong);
extern "C" jlong Java_sun_nio_ch_FileDispatcherImpl_readv0(JNIEnv*,jclass,jobject,jlong,jint);
static void exception(JNIEnv* e){jthrowable value=e->ExceptionOccurred();check(value!=nullptr,"real pending exception");e->ExceptionClear();jclass type=e->FindClass("java/io/IOException");check(type&&e->IsInstanceOf(value,type),"real IOException class");e->DeleteLocalRef(value);e->DeleteLocalRef(type);}
int main(){HMODULE library=LoadLibraryW(JVM_PATH);check(library!=nullptr,"host JVM load");auto create=(jint(JNICALL*)(JavaVM**,void**,void*))GetProcAddress(library,"JNI_CreateJavaVM");check(create!=nullptr,"real JNI entry");JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;JavaVM* vm=nullptr;JNIEnv* e=nullptr;check(create(&vm,(void**)&e,&args)==0,"real JVM create");jclass type=e->FindClass("java/io/FileDescriptor");check(type!=nullptr,"actual FileDescriptor");fd_field=e->GetFieldID(type,"fd","I");check(fd_field!=nullptr,"actual descriptor field");jobject fd=e->NewObject(type,e->GetMethodID(type,"<init>","()V"));check(fd!=nullptr,"actual descriptor object");e->SetIntField(fd,fd_field,42);
 unsigned char a[20]={0},b[20]={0};ReferenceIovec vec[]={{a,10},{b,20}};const int expected_write[]={3,0,-2,-3,-5};const int expected_read[]={3,-1,-2,-3,-5};
 for(mode=0;mode<5;++mode){check(Java_sun_nio_ch_FileDispatcherImpl_pwrite0(e,nullptr,fd,(jlong)(uintptr_t)a,20,INT64_C(0x100000007))==expected_write[mode],"upstream pwrite status mapping");check(last_offset==INT64_C(0x100000007),"position retains64 bits");if(mode==4)exception(e);else check(!e->ExceptionCheck(),"no fabricated pwrite exception");
  check(Java_sun_nio_ch_FileDispatcherImpl_readv0(e,nullptr,fd,(jlong)(uintptr_t)vec,2)==expected_read[mode],"upstream readv status mapping");if(mode==4)exception(e);else check(!e->ExceptionCheck(),"no fabricated readv exception");
 }
 check(!memcmp(a,"abc",3),"real vector buffer bytes");e->DeleteLocalRef(fd);e->DeleteLocalRef(type);check(vm->DestroyJavaVM()==0,"JVM cleanup");printf("WORLD_IO_NATIVE_CHECKS %d\n",checks);return 0;
}
