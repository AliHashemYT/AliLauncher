#include "copy_file.h"
#include "orbis_fs.h"
#include <errno.h>
#include <stdlib.h>
#include <stdint.h>
// UnixCopyFile's transfer contract: bounded streaming, cancellation and exact
// native errors. Target creation/exclusivity and failure rollback remain JDK-owned.
extern "C" int orbiscraft_copy_bytes(int destination,int source,volatile jint* cancel){
 if(destination<0||source<0)return EBADF;
 char*buffer=(char*)malloc(65536);if(!buffer)return ENOMEM;int error=0;
 for(;;){
  if(cancel&&*cancel){error=ECANCELED;break;}
  int got=0;error=ps4jvm_fs_read(source,buffer,65536,&got);if(error||!got)break;
  for(int at=0;at<got;){
   if(cancel&&*cancel){error=ECANCELED;break;}
   int done=0;error=ps4jvm_fs_write(destination,buffer+at,got-at,&done);
   if(error)break;if(!done){error=EIO;break;}at+=done;
  }
  if(error)break;
 }
 free(buffer);return error;
}
static void JNICALL transfer(JNIEnv*env,jclass,jint destination,jint source,jlong cancellation){
 int code=orbiscraft_copy_bytes(destination,source,(volatile jint*)(uintptr_t)cancellation);if(!code)return;
 jclass type=env->FindClass("sun/nio/fs/UnixException");if(!type)return;
 jmethodID ctor=env->GetMethodID(type,"<init>","(I)V");jobject error=ctor?env->NewObject(type,ctor,code):nullptr;
 if(error){env->Throw((jthrowable)error);env->DeleteLocalRef(error);}env->DeleteLocalRef(type);
}
extern "C" int orbiscraft_copy_register(JNIEnv*env){
 jclass c=env->FindClass("sun/nio/fs/UnixCopyFile");if(!c)return ENOENT;
 JNINativeMethod method={(char*)"transfer",(char*)"(IIJ)V",(void*)transfer};
 int code=env->RegisterNatives(c,&method,1);env->DeleteLocalRef(c);return code;
}
