// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.51: two-pane native USB and instance file management; upstream notices remain intact.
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
#include "native_ui.h"
#include "handoff.h"
#include "platform_session.h"
extern "C" {
#include "fault.h"
}
#include "identity.h"
extern "C" int ps4jvm_zero_bootstrap_probe(Ps4jvmZeroBootstrapReport*,void(*)(const char*));
extern "C" void ps4java_runtime_instance_heap(int);
static std::atomic<bool> running(false),queued(false),done(false),stop(false),workerEnded(false),started(false);static bool joined=false;
static std::string rootPath,jobPath,lastRequest;static pthread_t worker;static int outcome;static uint64_t nextProgress=0;
static std::atomic<int> accountStartup(-999);
static unsigned long long serviceRunId=0;
extern "C" unsigned long long __real_ps4java_gpu_nio_run_id();
extern "C" unsigned long long __wrap_ps4java_gpu_nio_run_id(){return started?serviceRunId:__real_ps4java_gpu_nio_run_id();}
static std::atomic<bool> accountEntered(false);static std::atomic<bool> accountReady(false);static int jobTab=-1;static std::string jobList;
extern "C" int orbiscraft_services_mode(){return started?1:0;}
static void stage(const char*name){FILE*f=fopen("/data/ps4java/launcher/v1/service-bootstrap-2.27.log","ab");if(f){fprintf(f,"%lld %s\n",(long long)time(NULL),name);fclose(f);}}
static void* serviceThread(void*){
 // Launcher startup precedes the game harness, so its fault capture must be
 // installed here too. Keep this descriptor alive until process replacement.
 char path[256];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v227-%llu-frontend-fault.json",serviceRunId);
 static int faultFd=-1;faultFd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
 int c=faultFd<0?errno:ps4java_gpu_fault_install(faultFd,(uintptr_t)&serviceThread,PS4JAVA_GPU_BUILD_ID,serviceRunId);
 char diagnostic[192];snprintf(diagnostic,sizeof(diagnostic),"Service fault capture result %d anchor=serviceThread",c);stage(diagnostic);
 if(!c)c=ps4java_runtime_load();ps4java_runtime_instance_heap(1536);
 Ps4jvmZeroBootstrapReport report={};if(!c)c=ps4jvm_zero_bootstrap_probe(&report,stage);
 snprintf(diagnostic,sizeof(diagnostic),"Service VM result code=%d image=%d configuration=%d attempted=%d create=%d",c,report.image_code,report.configuration_code,report.attempted,report.create_code);stage(diagnostic);
 if(accountStartup==-999)accountStartup=c?c:EPROTO;
 if(!stop&&(queued||running)){outcome=c?c:EPROTO;queued=false;done.store(true,std::memory_order_release);}
 workerEnded=true;return nullptr;
}
int lc_services_startup(const char*root){
 rootPath=root;if(started)return accountStartup;serviceRunId=(unsigned long long)time(nullptr)*1000000ULL+sceKernelGetProcessTime()%1000000ULL;
 started=true;pthread_attr_t a;int c=pthread_attr_init(&a);if(!c){c=pthread_attr_setstacksize(&a,4*1024*1024);if(!c)c=pthread_create(&worker,&a,serviceThread,nullptr);pthread_attr_destroy(&a);}if(c){workerEnded=true;return c;}
 while(accountStartup.load(std::memory_order_acquire)==-999&&!workerEnded)sceKernelUsleep(16000);
 return accountStartup.load(std::memory_order_acquire);
}
bool lc_services_account_attempted(){return accountEntered;}
bool lc_services_account_ready(){return accountReady&&orbiscraft_account_current();}
extern "C" int ali_usb251_register(JNIEnv*);
extern "C" int orbiscraft_services_loop(JNIEnv*env){
 int registration=ali_usb251_register(env);if(!registration)registration=orbiscraft_auth_register(env);if(!registration)registration=orbiscraft_handoff_register(env);if(!registration)registration=orbiscraft_platform_session_register(env);if(registration)return registration;
 jclass account=env->FindClass("org/ps4java/auth/LauncherAccount");if(!account)return ENOENT;
 jmethodID startup=env->GetStaticMethodID(account,"startup","(Ljava/lang/String;)I");if(!startup)return EPROTO;
 jmethodID maintain=env->GetStaticMethodID(account,"maintain","()I");if(!maintain)return EPROTO;
 jstring directory=env->NewStringUTF(rootPath.c_str());accountEntered=true;int auth=env->CallStaticIntMethod(account,startup,directory);env->DeleteLocalRef(directory);
 if(env->ExceptionCheck()){env->ExceptionClear();auth=EPROTO;}accountReady=auth==0;accountStartup.store(auth,std::memory_order_release);
 jclass klass=env->FindClass("org/ps4java/services/LauncherServicesWorker");
 if(!klass||env->ExceptionCheck()){env->ExceptionClear();return ENOENT;}
 jmethodID run=env->GetStaticMethodID(klass,"run","(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I");
 if(!run||env->ExceptionCheck()){env->ExceptionClear();env->DeleteLocalRef(klass);return EPROTO;}
 uint64_t nextAccount=0;
 while(!stop.load(std::memory_order_acquire)){
  if(!queued.load(std::memory_order_acquire)){
   uint64_t now=sceKernelGetProcessTime();if(accountReady&&now>=nextAccount){nextAccount=now+30000000;int result=env->CallStaticIntMethod(account,maintain);if(env->ExceptionCheck()){env->ExceptionClear();result=1;}if(result)accountReady=false;}
   sceKernelUsleep(20000);continue;
  }
  std::string request=jobPath+"/request.json",response=jobPath+"/result.json";
  jstring r=env->NewStringUTF(rootPath.c_str()),q=env->NewStringUTF(request.c_str()),p=env->NewStringUTF(response.c_str());
  if(!r||!q||!p||env->ExceptionCheck()){env->ExceptionClear();outcome=ENOMEM;}else outcome=env->CallStaticIntMethod(klass,run,r,q,p);
  if(env->ExceptionCheck()){env->ExceptionClear();outcome=EPROTO;}
  if(r)env->DeleteLocalRef(r);if(q)env->DeleteLocalRef(q);if(p)env->DeleteLocalRef(p);
  queued.store(false,std::memory_order_release);done.store(true,std::memory_order_release);
 }
 env->DeleteLocalRef(klass);env->DeleteLocalRef(account);return 0;
}
int lc_services_submit(const char*root,const std::string&request,int tab,const std::string&list){
 if(running||queued||workerEnded)return EBUSY;
 rootPath=root;static unsigned sequence;char name[96];snprintf(name,sizeof(name),"j-%llx-%u",(unsigned long long)time(NULL),++sequence);
 std::string jobs=rootPath+"/jobs";if(mkdir(jobs.c_str(),0700)&&errno!=EEXIST)return errno;struct stat st;if(lstat(jobs.c_str(),&st)||!S_ISDIR(st.st_mode)||S_ISLNK(st.st_mode))return EINVAL;jobPath=jobs+"/"+name;
 if(mkdir(jobPath.c_str(),0700))return errno;int e=lc_atomic((jobPath+"/request.json").c_str(),request.c_str());if(e)return e;
 jobTab=tab;jobList=list;lastRequest=request;done=false;outcome=0;running=true;queued.store(true,std::memory_order_release);
 if(!started){started=true;pthread_attr_t a;int c=pthread_attr_init(&a);if(!c){c=pthread_attr_setstacksize(&a,4*1024*1024);if(!c)c=pthread_create(&worker,&a,serviceThread,nullptr);pthread_attr_destroy(&a);}if(c){queued=false;running=false;workerEnded=true;return c;}}
 return 0;
}
static bool readDisplay(LcUi&u){
 std::string path=jobPath+"/display.ini";struct stat st;if(lstat(path.c_str(),&st)||!S_ISREG(st.st_mode)||st.st_size>2*1024*1024)return false;
 FILE*f=fopen(path.c_str(),"rb");if(!f)return false;u.rows.clear();char line[1024];while(fgets(line,sizeof(line),f)){char*value=strchr(line,'=');if(!value)continue;*value++=0;value[strcspn(value,"\r\n")]=0;
  if(!strcmp(line,"total"))u.totalResults=atoi(value);else if(!strcmp(line,"offset"))u.offset=atoi(value);else if(!strcmp(line,"title"))u.serviceTitle=value;else if(!strcmp(line,"message"))u.serviceMessage=value;
  else if(!strcmp(line,"fm.usbPath"))u.fmPath[0]=value;
  else if(!strcmp(line,"fm.instancePath")){u.fmPath[1]=value;if(u.fmRoot[1].empty())u.fmRoot[1]=value;}
  else if(!strcmp(line,"fm.instanceRoot"))u.fmRoot[1]=value;
  else if(!strcmp(line,"fm.usbFreeBytes"))u.fmFree[0]=value;
  else if(!strcmp(line,"fm.instanceFreeBytes"))u.fmFree[1]=value;
  else if(!strcmp(line,"fm.usbTotalBytes"))u.fmCapacity[0]=value;
  else if(!strcmp(line,"fm.instanceTotalBytes"))u.fmCapacity[1]=value;
  else if(!strncmp(line,"count.",6)){int n=atoi(line+6);if(n>=0&&n<7)u.contentCounts[n]=atoi(value);}
  else{int row;char field[40];if(sscanf(line,"row.%d.%39s",&row,field)!=2||row<0||row>=2048)continue;if((int)u.rows.size()<=row)u.rows.resize(row+1);auto&r=u.rows[row];if(!strcmp(field,"id"))r.id=value;if(!strcmp(field,"title"))r.title=value;if(!strcmp(field,"description"))r.description=value;if(!strcmp(field,"status"))r.status=value;if(!strcmp(field,"version"))r.version=value;if(!strcmp(field,"actionId"))r.actionId=value;if(!strcmp(field,"icon"))r.icon=value;if(!strcmp(field,"author"))r.author=value;if(!strcmp(field,"filename"))r.filename=value;if(!strcmp(field,"path"))r.path=value;if(!strcmp(field,"update"))r.update=!strcmp(value,"1");if(!strcmp(field,"enabled"))r.enabled=!strcmp(value,"1");}
 }fclose(f);u.row=0;return true;
}
static std::string boundedFile(const char*name,size_t bound){auto path=jobPath+"/"+name;struct stat st;if(lstat(path.c_str(),&st)||!S_ISREG(st.st_mode)||st.st_size<0||(size_t)st.st_size>bound)return "";FILE*f=fopen(path.c_str(),"rb");if(!f)return "";std::string text((size_t)st.st_size,'\0');size_t n=fread(text.data(),1,text.size(),f);fclose(f);text.resize(n);return text;}
static std::string field(const std::string&text,const char*key){std::string find="\""+std::string(key)+"\":";auto at=text.find(find);if(at==std::string::npos)return "";at+=find.size();if(at>=text.size())return "";if(text[at]=='"'){auto end=text.find('"',++at);return text.substr(at,end-at);}auto end=text.find_first_of(",}",at);return text.substr(at,end-at);}
bool lc_services_poll(LcUi&u){
 if(!running)return false;
 if(!done.load(std::memory_order_acquire)){
  uint64_t now=sceKernelGetProcessTime();if(now>=nextProgress){auto p=boundedFile("progress.json",2048);if(!p.empty())u.serviceMessage=field(p,"phase")+" "+field(p,"current")+" / "+field(p,"total");nextProgress=now+500000;}return false;
 }
 running=false;u.serviceBusy=false;u.serviceTitle.clear();u.serviceMessage.clear();
 if(jobTab>=0&&(u.tab!=jobTab||u.listKind!=jobList)){u.message=outcome?"Background operation failed; see Downloads":"Background operation finished; reload that page to view its result";return true;}
 if(readDisplay(u)){
  u.message=u.serviceMessage;
  if(!outcome){
   auto action=field(lastRequest,"action");
   if(action=="mods.install"||action=="mods.installRecommended"||action=="mods.update"||action=="mods.toggle"||action=="mods.uninstall"||action=="mods.list"){u.listKind="installed";if(action=="mods.installRecommended")u.tab=8;}
   if(action=="modrinth.details")u.listKind="details";
   if(action=="modrinth.versions")u.listKind="versions";
   if(action=="logs.sanitizedExport"){u.listKind="sanitized-preview";u.serviceTitle="Sanitized report saved locally";}
   if(action=="usb.diagnostics"){u.tab=10;u.listKind="fm-diagnostics";u.serviceTitle="USB mount diagnostics";}
   if(action=="fm.trash"){u.tab=10;u.listKind="fm-trash";u.serviceTitle="Recoverable file backups";}
   if(action=="fm.list")ali_fm_accept_rows(u);
   else if(action.rfind("fm.",0)==0&&action!="fm.trash"){
    // Reuse the original verified instance ID. It is not an arbitrary path input.
    auto id=field(lastRequest,"instanceId");u.requestAction="fm.list";
    auto escaped=[](const std::string&x){std::string v="\"";for(char c:x){if(c=='\\'||c=='\"')v+='\\';if((unsigned char)c>=32)v+=c;}return v+'\"';};
    u.request="{\"schema\":1,\"action\":\"fm.list\",\"instanceId\":"+escaped(id)+",\"usbPath\":"+escaped(u.fmPath[0])+",\"instancePath\":"+escaped(u.fmPath[1])+"}";u.rows.clear();
   }
   if(action=="usb.import"||action=="usb.export"){
    u.listKind="usb-result";u.serviceTitle="USB operation completed";
    LcUi::Row summary;summary.id="usb-result";summary.title="Copy completed";summary.description=u.serviceMessage;summary.status="Verified local transaction";
    u.rows.clear();u.rows.push_back(summary);u.row=0;
   }

  }
 }else{auto result=boundedFile("result.json",4096);u.rows.clear();u.message="Service stopped. Downloads retains the result and retry action.";u.serviceMessage=result.empty()?"Native result code "+std::to_string(outcome):result;}
 return true;
}

void lc_services_control(int command){if(jobPath.empty())return;std::string flag=jobPath+(command==1?"/pause.flag":"/cancel.flag");if(command==3){if(workerEnded||stop||running||outcome==0)return;unlink((jobPath+"/pause.flag").c_str());unlink((jobPath+"/cancel.flag").c_str());done=false;running=true;queued.store(true,std::memory_order_release);return;}int fd=open(flag.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);if(fd>=0)close(fd);}
int lc_services_stop(){
 if(!started||joined)return 0;if(running)lc_services_control(2);stop=true;
 for(int n=0;n<3500&&!workerEnded;n++)sceKernelUsleep(10000);
 if(!workerEnded)return ETIMEDOUT;int c=pthread_join(worker,nullptr);if(!c)joined=true;return c;
}
int lc_services_recover(const char*root){if(started||running||queued)return EBUSY;std::string path=std::string(root)+"/service.lock";struct stat st;if(lstat(path.c_str(),&st))return errno==ENOENT?0:errno;if(!S_ISREG(st.st_mode)||S_ISLNK(st.st_mode))return EINVAL;return unlink(path.c_str())?errno:0;}
