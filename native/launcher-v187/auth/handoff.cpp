#include "handoff.h"
#include <orbis/SystemService.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <errno.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <vector>
#include <time.h>
#include <atomic>

// No account material goes into a launch ticket, pathname, command line or environment.
// Descriptor inheritance across Sce LoadExec remains a physical acceptance gate.
static std::vector<unsigned char> envelope;
static int inherited=-1;
static std::atomic<bool> verified(false);
static std::atomic<long long> expiresEpochMs(0);
static void trace(const char*stage,int code,size_t bytes=0){
 static long long id=(long long)time(nullptr);
 char path[160];snprintf(path,sizeof(path),"/data/ps4java/launcher/v1/handoff-1.87-%lld-%d.jsonl",id,(int)getpid());
 FILE*f=fopen(path,"ab");if(f){fprintf(f,"{\"stage\":\"%s\",\"code\":%d,\"bytes\":%zu}\n",stage,code,bytes);fclose(f);}
}
static void wipe(std::vector<unsigned char>&v){volatile unsigned char*p=v.data();for(size_t n=0;n<v.size();n++)p[n]=0;v.clear();}
extern "C" void orbiscraft_handoff_clear(){wipe(envelope);verified=false;expiresEpochMs=0;if(inherited>=0){close(inherited);inherited=-1;}}
extern "C" int orbiscraft_account_verified(){return verified?1:0;}
extern "C" int orbiscraft_account_current(){return verified.load()&&expiresEpochMs.load()>(long long)time(nullptr)*1000?1:0;}
static bool receive(int fd){
 struct stat st={};if(fstat(fd,&st)){trace("inherited_descriptor_fstat_failed",errno);return false;}if(!S_ISFIFO(st.st_mode)){trace("inherited_descriptor_not_pipe",EINVAL);return false;}
 unsigned char data[4104]={};size_t count=0;int flags=fcntl(fd,F_GETFL,0);if(flags<0||fcntl(fd,F_SETFL,flags|O_NONBLOCK))return false;
 for(;;){ssize_t n=read(fd,data+count,sizeof(data)-count);if(n<0){if(errno==EINTR)continue;break;}if(!n)break;count+=size_t(n);if(count==sizeof(data))break;}
 bool ok=count>=8&&!memcmp(data,"OAC187",6);unsigned length=ok?unsigned(data[6])|(unsigned(data[7])<<8):0;
 ok=ok&&length>0&&length<=4096&&count==length+8;
 if(ok){wipe(envelope);envelope.assign(data+8,data+count);}trace(ok?"capability_received":"capability_frame_rejected",ok?0:EPROTO,count);
 volatile unsigned char*p=data;for(size_t n=0;n<sizeof(data);n++)p[n]=0;return ok;
}
extern "C" int orbiscraft_handoff_init(int argc,const char*const*argv){
 if(argc<0||argc>64||(argc&&!argv)){trace("invalid_argument_block",EINVAL);return EINVAL;}
 const char*prefix="--orbiscraft-account-fd=";
 for(int n=0;n<argc;n++)if(argv[n]&&!strncmp(argv[n],prefix,strlen(prefix))){
  char*end=nullptr;long fd=strtol(argv[n]+strlen(prefix),&end,10);if(!end||*end||fd<3||fd>1024)return EINVAL;
  inherited=int(fd);bool ok=receive(inherited);close(inherited);inherited=-1;return ok?0:EPROTO;
 }
 trace("no_descriptor_argument",0);return 0;
}
static jbyteArray JNICALL consume(JNIEnv*env,jclass){
 if(envelope.empty())return nullptr;
 jbyteArray result=env->NewByteArray((jsize)envelope.size());if(result)env->SetByteArrayRegion(result,0,(jsize)envelope.size(),(const jbyte*)envelope.data());
 // Retain only in this process's native memory for the normal game-to-launcher return.
 return result;
}
static void JNICALL publish(JNIEnv*env,jclass,jbyteArray value){
 jsize size=value?env->GetArrayLength(value):0;if(size<1||size>4096){env->ThrowNew(env->FindClass("java/io/IOException"),"Account handoff bounds");return;}
 wipe(envelope);envelope.resize((size_t)size);env->GetByteArrayRegion(value,0,size,(jbyte*)envelope.data());if(env->ExceptionCheck())wipe(envelope);
}
static void JNICALL markVerified(JNIEnv*,jclass,jlong expiry){verified=true;expiresEpochMs=expiry;}
static void JNICALL clear(JNIEnv*,jclass){orbiscraft_handoff_clear();}
extern "C" int orbiscraft_handoff_register(JNIEnv*env){
 jclass type=env->FindClass("org/ps4java/auth/LauncherAccount");if(!type)return ENOENT;
 JNINativeMethod methods[]={{(char*)"consume",(char*)"()[B",(void*)consume},{(char*)"publish",(char*)"([B)V",(void*)publish},{(char*)"clear",(char*)"()V",(void*)clear},{(char*)"markVerified",(char*)"(J)V",(void*)markVerified}};
 int code=env->RegisterNatives(type,methods,4);env->DeleteLocalRef(type);return code;
}
extern "C" int orbiscraft_handoff_exec(){
 if(envelope.empty())return sceSystemServiceLoadExec("/app0/eboot.bin",nullptr);
 int descriptors[2]={-1,-1};if(pipe(descriptors)){trace("pipe_create_failed",errno);return errno;}
 int code=0,flags=fcntl(descriptors[0],F_GETFD,0);if(flags<0||fcntl(descriptors[0],F_SETFD,flags&~FD_CLOEXEC))code=errno;
 if(!code){flags=fcntl(descriptors[1],F_GETFL,0);if(flags<0||fcntl(descriptors[1],F_SETFL,flags|O_NONBLOCK))code=errno;}
 unsigned char data[4104]={};size_t size=envelope.size();memcpy(data,"OAC187",6);data[6]=(unsigned char)size;data[7]=(unsigned char)(size>>8);memcpy(data+8,envelope.data(),size);
 if(!code){ssize_t written=write(descriptors[1],data,size+8);if(written!=ssize_t(size+8))code=written<0?errno:EIO;trace("pipe_write",code,written>0?size_t(written):0);}
 volatile unsigned char*p=data;for(size_t n=0;n<sizeof(data);n++)p[n]=0;close(descriptors[1]);
 if(!code){char argument[80];snprintf(argument,sizeof(argument),"--orbiscraft-account-fd=%d",descriptors[0]);const char*arguments[]={"/app0/eboot.bin",argument,nullptr};trace("loadexec_with_descriptor",0);code=sceSystemServiceLoadExec("/app0/eboot.bin",arguments);if(!code)code=EIO;trace("loadexec_returned",code);}
 close(descriptors[0]);return code;
}
