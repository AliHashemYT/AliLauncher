// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.71: quiet background jobs that give way to the player; upstream notices remain intact.
#include "services.h"
#include "ui_layout.h"
#include "platform.h"
#include <jni.h>
#include <pthread.h>
#include <atomic>
#include <algorithm>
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
// 2.71: a job nobody waits for. It ends at once when the player starts something.
static std::atomic<bool> quiet(false);
extern "C" int orbiscraft_loading_start(int);extern "C" void orbiscraft_loading_tick();extern "C" int orbiscraft_loading_end();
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
// A lock left by a lost power or a crash: no job of this new process can own it yet.
static void drop_stale_lock(){const std::string path=rootPath+"/service.lock";struct stat st;if(!lstat(path.c_str(),&st)&&S_ISREG(st.st_mode))unlink(path.c_str());}
int lc_services_startup(const char*root){
 rootPath=root;if(started)return accountStartup;drop_stale_lock();serviceRunId=(unsigned long long)time(nullptr)*1000000ULL+sceKernelGetProcessTime()%1000000ULL;
 started=true;pthread_attr_t a;int c=pthread_attr_init(&a);if(!c){c=pthread_attr_setstacksize(&a,4*1024*1024);if(!c)c=pthread_create(&worker,&a,serviceThread,nullptr);pthread_attr_destroy(&a);}if(c){workerEnded=true;return c;}
 // The sign-in screen takes the display over by itself (its open goes through the same wrapper as a game's).
 // A start that never got past the picture leaves the file behind: the next start goes without a picture, as before 2.71.
 const std::string trying=rootPath+"/start-picture.ini";int picture=EINTR;if(unlink(trying.c_str())&&errno==ENOENT&&!lc_atomic(trying.c_str(),"trying=1\n"))picture=orbiscraft_loading_start(2);
 char note[64];snprintf(note,sizeof(note),"Launcher start picture result=%d",picture);stage(note);
 while(accountStartup.load(std::memory_order_acquire)==-999&&!workerEnded){orbiscraft_loading_tick();sceKernelUsleep(16000);}
 int closed=0;for(int n=0;n<50&&(closed=orbiscraft_loading_end());n++)sceKernelUsleep(20000);snprintf(note,sizeof(note),"Launcher start picture closed=%d",closed);stage(note);if(!closed)unlink(trying.c_str());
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
static int begin(const char*root,const std::string&request,int tab,const std::string&list){
 if(running||queued||workerEnded)return EBUSY;
 rootPath=root;static unsigned sequence;char name[96];snprintf(name,sizeof(name),"j-%llx-%u",(unsigned long long)time(NULL),++sequence);
 std::string jobs=rootPath+"/jobs";if(mkdir(jobs.c_str(),0700)&&errno!=EEXIST)return errno;struct stat st;if(lstat(jobs.c_str(),&st)||!S_ISDIR(st.st_mode)||S_ISLNK(st.st_mode))return EINVAL;jobPath=jobs+"/"+name;
 if(mkdir(jobPath.c_str(),0700))return errno;int e=lc_atomic((jobPath+"/request.json").c_str(),request.c_str());if(e)return e;
 jobTab=tab;jobList=list;lastRequest=request;done=false;outcome=0;running=true;queued.store(true,std::memory_order_release);
 if(!started){started=true;pthread_attr_t a;int c=pthread_attr_init(&a);if(!c){c=pthread_attr_setstacksize(&a,4*1024*1024);if(!c)c=pthread_create(&worker,&a,serviceThread,nullptr);pthread_attr_destroy(&a);}if(c){queued=false;running=false;workerEnded=true;return c;}}
 return 0;
}
static bool readDisplay(LcUi&u){ // only for a job that worked: the rows are replaced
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
static std::string displayMessage(){const std::string text=boundedFile("display.ini",2*1024*1024);size_t at=text.find("\nmessage=");if(at==std::string::npos)return "";at+=9;return text.substr(at,text.find('\n',at)-at);}
// The last download or copy that stopped. Lists load by themselves, so they never take its place.
static std::string retryPath,retryRequest,retryList;static int retryTab=-1;
static std::string progressText(){
 const auto p=boundedFile("progress.json",2048);if(p.empty())return "";
 const std::string phase=field(p,"phase");const long long at=atoll(field(p,"current").c_str()),all=atoll(field(p,"total").c_str());
 auto mb=[](long long n){return std::to_string((n+524288)/1048576);};auto of=[&](const char*what){return std::string(what)+std::to_string(at)+(all>0?" of "+std::to_string(all):"");};
 if(phase=="download")return all>0&&all<1048576?"Downloading a small file":"Downloading: "+mb(at)+(all>0?" of "+mb(all):"")+" MB";
 if(phase=="usb-copy")return "Copying: "+mb(at)+(all>0?" of "+mb(all):"")+" MB";
 if(phase=="file-manager-copy")return "Copying: "+mb(at)+" MB";
 if(phase=="game-check")return all>1?"Checking the game file: "+std::to_string(std::min(100LL,at*100/all))+"%":"Checking this version";
 if(phase=="install-mods"&&field(lastRequest,"action")=="mods.auto")return of("Looking for mods that fit. Read so far: ");
 if(phase=="install-mods")return of("Adding mods: ");
 if(phase=="instance-export")return of("Backing up. Files done: ");
 if(phase=="instance-import")return of("Bringing your game back. Files done: ");
 if(phase=="pack-files")return of("Adding the modpack. Files done: ");
 return "Working...";
}
static bool starts(const std::string&s,const char*p){return s.rfind(p,0)==0;}
// What the player asked for while a quiet job was still stopping. It starts as soon as that one has ended.
static struct {bool set=false,retry=false,stopped=false;std::string request,list;int tab=-1;} waiting;
static void flag(const char*name){const std::string path=jobPath+"/"+name;int fd=open(path.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);if(fd>=0)close(fd);}
void lc_services_quiet_cancel(){if(running&&quiet)flag("cancel.flag");}
bool lc_services_quiet_running(){return running&&quiet;}
int lc_services_submit(const char*root,const std::string&request,int tab,const std::string&list){
 if(waiting.set)return EBUSY;
 if(running&&quiet&&!workerEnded){waiting.set=true;waiting.retry=waiting.stopped=false;waiting.request=request;waiting.list=list;waiting.tab=tab;lc_services_quiet_cancel();return 0;}
 return begin(root,request,tab,list);
}
int lc_services_quiet(const char*root,const std::string&request){
 if(running||queued||workerEnded||waiting.set)return EBUSY;quiet=true;const int c=begin(root,request,-1,"");if(c)quiet=false;return c;
}
static bool restart();
static void stay(LcUi&u,const std::string&id){ // the list was loaded again: keep the same version highlighted
 for(size_t n=0;n<u.rows.size();n++)if(u.rows[n].id==id)u.row=int(n);
 if(u.focusId==LC_RESULT)u.focusValue=u.row;if(u.modal&&u.backId==LC_RESULT)u.backValue=u.row;
}
static bool offline(const std::string&said){return ali_plain(said).find("internet")!=std::string::npos;}
// True when games or versions changed. Never a message, a new page or another highlighted control.
static bool finish_quiet(LcUi&u){
 running=false;const std::string action=field(lastRequest,"action"),said=displayMessage();bool changed=false;
 if(action=="catalog"&&field(lastRequest,"limit")=="1"){LcUi found;if(!outcome&&readDisplay(found)&&!found.rows.empty()){
   const auto&r=found.rows[0];if(r.status=="check")u.quietNewest=r.id;changed=r.status=="try"&&u.tryVersion!=r.id;if(r.status=="try")u.tryVersion=r.id;}}
 else if(action=="game.check"){changed=!outcome;if(!outcome&&starts(said,"Yes. ")&&field(lastRequest,"version")==u.askedNewest)u.tryVersion=u.askedNewest;}
 else if(action=="catalog"){
  u.versionNews=waiting.set?0:outcome||offline(said)?3:2;
  if(!outcome&&u.tab==6&&u.listKind=="catalog"&&lastRequest==ali_versions_request(u,true)){
   const std::string at=u.row<(int)u.rows.size()?u.rows[u.row].id:"",title=u.serviceTitle,message=u.serviceMessage;
   if(readDisplay(u)){stay(u,at);u.listFailed=false;}u.serviceTitle=title;u.serviceMessage=message;}
 }else changed=!outcome;
 for(const char*name:{"request.json","result.json","display.ini","progress.json","cancel.flag"})unlink((jobPath+"/"+name).c_str());rmdir(jobPath.c_str());
 quiet=false;
 if(waiting.set){
  const auto next=waiting;waiting.set=false;waiting.request.clear();
  if(next.stopped){u.serviceBusy=false;u.serviceTitle.clear();u.message="Stopped. Nothing was changed.";}
  else{const int c=next.retry?(restart()?0:EBUSY):begin(rootPath.c_str(),next.request,next.tab,next.list);u.serviceBusy=!c;if(c)u.message="That could not be started (error "+std::to_string(c)+"). Try again.";}
 }
 return changed;
}
bool lc_services_poll(LcUi&u){
 if(!running)return false;
 if(!done.load(std::memory_order_acquire)){
  uint64_t now=sceKernelGetProcessTime();if(now>=nextProgress&&!quiet){auto p=progressText();if(!p.empty())u.serviceMessage=p;nextProgress=now+500000;}return false;
 }
 if(quiet)return finish_quiet(u);
 running=false;u.serviceBusy=false;u.serviceTitle.clear();u.serviceMessage.clear();
 const std::string action=field(lastRequest,"action");std::string said=displayMessage();if(outcome&&said.empty())said="That did not work (error "+std::to_string(outcome)+").";
 // Lists only load what a page shows; everything else is a job the player wants an answer about.
 const bool list=action=="content.list"||action=="catalog"||action=="modrinth.search"||action=="modrinth.details"||action=="modrinth.versions"||action=="imports.list"||action=="content.trashList"||action=="instance.trashList"||action=="content.importList"||action=="appearance.list"||action=="usb.list"||action=="fm.list"||action=="fm.trash"||action=="runtime.catalog"||action=="content.preview"||action=="logs.sanitizedPreview";
 const bool autoJob=starts(action,"mods.auto"),modJob=starts(action,"mods.")&&!autoJob,packJob=starts(action,"pack.")||action=="instance.import"||(action=="usb.import"&&field(lastRequest,"category")=="8");
 const bool again=(modJob&&action!="mods.toggle"&&action!="mods.uninstall")||packJob||action=="content.updateAll"||action=="usb.import"||action=="usb.export"||action=="instance.backup"||action=="runtime.install"||action=="game.install";
 if(outcome&&again){retryPath=jobPath;retryRequest=lastRequest;retryList=jobList;retryTab=jobTab;}
 else if(!outcome&&lastRequest==retryRequest)retryPath.clear();
 u.canRetry=!retryPath.empty();
 if(autoJob){ // the game itself is ready either way
  u.serviceMessage=said;if(action=="mods.auto.mode")u.message=outcome||!said.empty()?said:"Saved";
  else u.message=outcome||offline(said)?"Your new game is ready. Sodium and the controller mod come later, when there is internet.":"Your new game is ready. Press X on PLAY to start it.";return true;}
 if(action=="game.install"&&!outcome){ // the files are there: the platform makes the game, also after "Try the last one again"
  u.makeName=field(lastRequest,"name");u.makeVersion=u.makeName.empty()?"":field(lastRequest,"version");u.serviceMessage.clear();u.message=u.makeName.empty()?"The game files are complete.":"";return true;}
 if(action=="game.check"&&(outcome||u.tab!=6||u.listKind!="catalog")){u.message=said;return true;}
 if(action=="game.check"){u.reloadList=true;u.message.clear();if(u.modal)u.jobNote=said;else{u.infoTitle="Minecraft "+field(lastRequest,"version");u.infoText=ali_plain(said)+(starts(said,"Yes. ")?" Press X on it again to make a game.":"");u.modal=16;}return true;}
 // A keyboard or question is open: leave the page under it alone and only say what happened.
 if(!outcome&&u.modal&&(modJob||packJob)){u.serviceMessage=said;u.message=said.empty()?"Finished":said;if(u.tab==8&&u.listKind=="content"){u.jobNote=u.message;u.reloadList=true;}return true;}
 if(jobTab>=0&&(u.tab!=jobTab||u.listKind!=jobList)){ // the player went to another page meanwhile
  if(!list){u.serviceMessage=said;u.message=outcome?said:said.empty()?"Finished":said;if(u.listKind.empty())u.jobNote=u.message;}
  else if(u.message=="Loading..."||u.message=="Working...")u.message.clear();
  return true;
 }
 u.listFailed=outcome!=0;
 if(outcome){ // keep what was on the page
  u.serviceMessage=said;u.message=said;
  if(action=="catalog"&&!u.versionNews){u.versionNews=1;u.quietRequest=ali_versions_request(u,true);}
  if(action=="modrinth.details")u.listKind="search";
  if(action=="modrinth.versions")u.listKind="details";
  if(action=="modrinth.search"){if(!u.rows.empty()&&u.query==u.shownQuery)u.offset=u.shownOffset;else{u.rows.clear();u.offset=0;}}
  if(action=="usb.import"||action=="usb.export"||starts(action,"fm."))u.rows.clear();
  if((modJob&&u.tab==8)||action=="appearance.set"||action=="content.import"){u.jobNote=said;u.reloadList=true;}
  return true;
 }
 const int row=u.row;
 if(readDisplay(u)){
  u.message=u.serviceMessage;
  if(action=="content.toggle"||action=="content.remove"||action=="content.updates"||action=="content.updateAll"||action=="content.restore")u.row=std::max(0,std::min(row,(int)u.rows.size()-1));
  if(modJob){ // always back to the list of mods, where the result can be seen
   u.tab=8;u.profile=true;u.listKind="content";u.contentCategory=0;u.detailTab=0;u.worldTarget.clear();u.query.clear();u.offset=0;u.rows.clear();u.jobNote=u.serviceMessage;u.reloadList=true;}
  if(action=="catalog"){u.message=u.serviceMessage="";stay(u,u.listRow);u.listRow.clear();if(!u.versionNews){u.versionNews=1;u.quietRequest=ali_versions_request(u,true);}}
  if(action=="modrinth.search"){u.shownQuery=u.query;u.shownOffset=u.offset;}
  if(action=="content.restore"||action=="instance.restore")u.message=u.serviceMessage="It is back.";
  if(action=="appearance.set"){u.jobNote="Saved";u.reloadList=true;}
  if(list&&!u.jobNote.empty()){u.message=u.jobNote;u.jobNote.clear();}
  if(packJob){u.openGame=field(lastRequest,"instanceId");u.message="Finished";}
  if(action=="modrinth.details")u.listKind="details";
  if(action=="modrinth.versions")u.listKind="versions";
  if(action=="logs.sanitizedExport"){u.listKind="sanitized-preview";u.serviceTitle="Report saved on this PS4";}
  if(action=="usb.diagnostics"){u.tab=10;u.listKind="fm-diagnostics";u.serviceTitle="USB mount diagnostics";}
  if(action=="fm.trash"){u.tab=10;u.listKind="fm-trash";u.serviceTitle="Recoverable file backups";}
  if(action=="fm.list")ali_fm_accept_rows(u);
  else if(action.rfind("fm.",0)==0&&action!="fm.trash"){
   // Reuse the original verified instance ID. It is not an arbitrary path input.
   u.jobNote=u.serviceMessage;auto id=field(lastRequest,"instanceId");u.requestAction="fm.list";
   auto escaped=[](const std::string&x){std::string v="\"";for(char c:x){if(c=='\\'||c=='\"')v+='\\';if((unsigned char)c>=32)v+=c;}return v+'\"';};
   u.request="{\"schema\":1,\"action\":\"fm.list\",\"instanceId\":"+escaped(id)+",\"usbPath\":"+escaped(u.fmPath[0])+",\"instancePath\":"+escaped(u.fmPath[1])+"}";u.rows.clear();
  }
  if(!packJob&&(action=="usb.import"||action=="usb.export")){
   u.listKind="usb-result";u.serviceTitle="Copied";
   LcUi::Row summary;summary.id="usb-result";summary.title="Copied";summary.description=u.serviceMessage;summary.status="Verified local transaction";
   u.rows.clear();u.rows.push_back(summary);u.row=0;
  }
 }else{u.rows.clear();u.listFailed=true;u.message="That did not work. Open Downloads to try again.";u.serviceMessage=u.message;}
 return true;
}

static bool restart(){
 if(workerEnded||stop||running||queued||retryPath.empty())return false;
 jobPath=retryPath;lastRequest=retryRequest;jobList=retryList;jobTab=retryTab;unlink((jobPath+"/pause.flag").c_str());unlink((jobPath+"/cancel.flag").c_str());unlink((jobPath+"/progress.json").c_str());
 outcome=0;done=false;running=true;queued.store(true,std::memory_order_release);return true;
}
// 1 pause, 2 stop, 3 start the last stopped download again. True when a job really started again.
bool lc_services_control(int command){
 if(command==3){
  if(running&&quiet&&!waiting.set&&!retryPath.empty()){waiting.set=waiting.retry=true;waiting.stopped=false;lc_services_quiet_cancel();return true;}
  return !waiting.set&&restart();
 }
 if(waiting.set){waiting.stopped=true;return false;}
 if(jobPath.empty()||!running)return false;
 flag(command==1?"pause.flag":"cancel.flag");return false;
}
int lc_services_stop(void(*tick)()){
 if(!started||joined)return 0;if(running)flag("cancel.flag");stop=true;
 // A quiet job can sit in a dead connection (15 s to connect, 20 s to read). PLAY waits for it rather than fail.
 for(uint64_t end=sceKernelGetProcessTime()+(quiet?120000000:35000000);!workerEnded&&sceKernelGetProcessTime()<end;){if(tick)tick();sceKernelUsleep(10000);}
 if(!workerEnded)return ETIMEDOUT;int c=pthread_join(worker,nullptr);if(!c)joined=true;return c;
}
// For the thread that copies games: nothing may change a game while it is copied. The main loop cancels first and keeps polling.
int lc_services_quiet_wait(){for(int n=0;n<3500&&running&&quiet;n++)sceKernelUsleep(10000);return running&&quiet?EBUSY:0;}
int lc_services_recover(const char*root){if(running||queued)return EBUSY;std::string path=std::string(root)+"/service.lock";struct stat st;if(lstat(path.c_str(),&st))return errno==ENOENT?0:errno;if(!S_ISREG(st.st_mode)||S_ISLNK(st.st_mode))return EINVAL;return unlink(path.c_str())?errno:0;}
