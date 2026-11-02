#include "services.h"
#include "platform.h"
#include <jni.h>
#include <pthread.h>
#include <atomic>
#include <errno.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/stat.h>
#include <time.h>
#include <string.h>
#include <stdlib.h>
#include <fcntl.h>
#include <orbis/libkernel.h>
#include "zero_bootstrap_probe.h"
#include "runtime.h"
#include "nofollow.h"
extern "C" int ps4jvm_zero_bootstrap_probe(Ps4jvmZeroBootstrapReport*,void(*)(const char*));
extern "C" void ps4java_runtime_instance_heap(int);
static std::atomic<bool> running(false),queued(false),done(false),stop(false),workerEnded(false),started(false);static bool joined=false;
static std::string rootPath,jobPath,lastRequest;static pthread_t worker;static int outcome;static uint64_t nextProgress=0;
extern "C" int orbiscraft_services_mode(){return started?1:0;}
static void stage(const char*){}
static void* serviceThread(void*){int c=ps4java_runtime_load();ps4java_runtime_instance_heap(1536);Ps4jvmZeroBootstrapReport report={};if(!c)c=ps4jvm_zero_bootstrap_probe(&report,stage);if(!stop&&(queued||running)){outcome=c?c:EPROTO;queued=false;done.store(true,std::memory_order_release);}workerEnded=true;return nullptr;}
extern "C" int orbiscraft_services_loop(JNIEnv*env){
 jclass klass=env->FindClass("org/ps4java/services/LauncherServicesWorker");
 if(!klass||env->ExceptionCheck()){env->ExceptionClear();return ENOENT;}
 jmethodID run=env->GetStaticMethodID(klass,"run","(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I");
 if(!run||env->ExceptionCheck()){env->ExceptionClear();env->DeleteLocalRef(klass);return EPROTO;}
 while(!stop.load(std::memory_order_acquire)){
  if(!queued.load(std::memory_order_acquire)){sceKernelUsleep(20000);continue;}
  std::string request=jobPath+"/request.json",response=jobPath+"/result.json";
  jstring r=env->NewStringUTF(rootPath.c_str()),q=env->NewStringUTF(request.c_str()),p=env->NewStringUTF(response.c_str());
  if(!r||!q||!p||env->ExceptionCheck()){env->ExceptionClear();outcome=ENOMEM;}else outcome=env->CallStaticIntMethod(klass,run,r,q,p);
  if(env->ExceptionCheck()){env->ExceptionClear();outcome=EPROTO;}
  if(r)env->DeleteLocalRef(r);if(q)env->DeleteLocalRef(q);if(p)env->DeleteLocalRef(p);
  queued.store(false,std::memory_order_release);done.store(true,std::memory_order_release);
 }
 env->DeleteLocalRef(klass);return 0;
}
int lc_services_submit(const char*root,const std::string&request){
 if(running||queued||workerEnded)return EBUSY;
 rootPath=root;static unsigned sequence;char name[96];snprintf(name,sizeof(name),"j-%llx-%u",(unsigned long long)time(NULL),++sequence);
 std::string jobs=rootPath+"/jobs";if(mkdir(jobs.c_str(),0700)&&errno!=EEXIST)return errno;struct stat st;if(lstat(jobs.c_str(),&st)||!S_ISDIR(st.st_mode)||S_ISLNK(st.st_mode))return EINVAL;jobPath=jobs+"/"+name;
 if(mkdir(jobPath.c_str(),0700))return errno;int e=lc_atomic((jobPath+"/request.json").c_str(),request.c_str());if(e)return e;
 lastRequest=request;done=false;outcome=0;running=true;queued.store(true,std::memory_order_release);
 if(!started){started=true;pthread_attr_t a;int c=pthread_attr_init(&a);if(!c){c=pthread_attr_setstacksize(&a,4*1024*1024);if(!c)c=pthread_create(&worker,&a,serviceThread,nullptr);pthread_attr_destroy(&a);}if(c){queued=false;running=false;workerEnded=true;return c;}}
 return 0;
}
static bool readDisplay(LcUi&u){
 std::string path=jobPath+"/display.ini";struct stat st;if(lstat(path.c_str(),&st)||!S_ISREG(st.st_mode)||st.st_size>2*1024*1024)return false;
 FILE*f=fopen(path.c_str(),"rb");if(!f)return false;u.rows.clear();char line[1024];while(fgets(line,sizeof(line),f)){char*value=strchr(line,'=');if(!value)continue;*value++=0;value[strcspn(value,"\r\n")]=0;
  if(!strcmp(line,"title"))u.serviceTitle=value;else if(!strcmp(line,"message"))u.serviceMessage=value;
  else{int row;char field[40];if(sscanf(line,"row.%d.%39s",&row,field)!=2||row<0||row>=2048)continue;if((int)u.rows.size()<=row)u.rows.resize(row+1);auto&r=u.rows[row];if(!strcmp(field,"id"))r.id=value;if(!strcmp(field,"title"))r.title=value;if(!strcmp(field,"description"))r.description=value;if(!strcmp(field,"status"))r.status=value;if(!strcmp(field,"version"))r.version=value;if(!strcmp(field,"actionId"))r.actionId=value;if(!strcmp(field,"enabled"))r.enabled=!strcmp(value,"1");}
 }fclose(f);u.row=0;return true;
}
static std::string boundedFile(const char*name,size_t bound){auto path=jobPath+"/"+name;struct stat st;if(lstat(path.c_str(),&st)||!S_ISREG(st.st_mode)||st.st_size<0||(size_t)st.st_size>bound)return "";FILE*f=fopen(path.c_str(),"rb");if(!f)return "";std::string text((size_t)st.st_size,'\0');size_t n=fread(text.data(),1,text.size(),f);fclose(f);text.resize(n);return text;}
bool lc_services_poll(LcUi&u){if(!running)return false;if(!done.load(std::memory_order_acquire)){uint64_t now=sceKernelGetProcessTime();if(now>=nextProgress){auto p=boundedFile("progress.json",2048);if(!p.empty())u.serviceMessage=p;nextProgress=now+500000;}return false;}running=false;u.serviceBusy=false;u.serviceTitle.clear();u.serviceMessage.clear();if(!outcome&&readDisplay(u)){u.message=u.serviceMessage;}else{auto result=boundedFile("result.json",4096);u.rows.clear();u.message="Service stopped. Downloads keeps its error and retry action.";u.serviceMessage=result.empty()?"Native result code "+std::to_string(outcome):result;}return true;}
void lc_services_control(int command){if(jobPath.empty())return;std::string flag=jobPath+(command==1?"/pause.flag":"/cancel.flag");if(command==3){if(workerEnded||stop||running||outcome==0)return;unlink((jobPath+"/pause.flag").c_str());unlink((jobPath+"/cancel.flag").c_str());done=false;running=true;queued.store(true,std::memory_order_release);return;}int fd=open(flag.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);if(fd>=0)close(fd);}
int lc_services_stop(){
 if(!started||joined)return 0;if(running)lc_services_control(2);stop=true;
 for(int n=0;n<3500&&!workerEnded;n++)sceKernelUsleep(10000);
 if(!workerEnded)return ETIMEDOUT;int c=pthread_join(worker,nullptr);if(!c)joined=true;return c;
}
int lc_services_recover(const char*root){if(started||running||queued)return EBUSY;std::string path=std::string(root)+"/service.lock";struct stat st;if(lstat(path.c_str(),&st))return errno==ENOENT?0:errno;if(!S_ISREG(st.st_mode)||S_ISLNK(st.st_mode))return EINVAL;return unlink(path.c_str())?errno:0;}
