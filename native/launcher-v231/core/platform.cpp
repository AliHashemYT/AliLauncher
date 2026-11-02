#include "platform.h"
#include "ui.h"
#include "font.h"
#include "artwork.h"
#include "r4_bridge.h"
#include "touchpad.h"
#include "services.h"
#include "handoff.h"
#include "identity.h"
#include "directory_policy.h"
#include <orbis/VideoOut.h>
#include <orbis/UserService.h>
#include <orbis/Pad.h>
#include <orbis/Sysmodule.h>
#include <orbis/SystemService.h>
#include <orbis/libkernel.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <pthread.h>
#include <atomic>
#include <errno.h>
#include <time.h>
#include <algorithm>
#include "nofollow.h"
static const char* ROOT="/data/ps4java/launcher/v1";
extern "C" int orbiscraft_launch_failure_screen(int);
static LcStore store;static LcInstance selected;static int selectedHeap=1536;
static std::atomic<bool> copying(false),copyDone(false);static std::atomic<uint64_t> copiedFiles(0),copiedBytes(0);
static bool seedCopy=false;static int copyCode;static LcInstance copySource,copyResult;static char copyName[65];static LcStore copyStore;
static void event(const char*stage,int code){
 static unsigned long long id=(unsigned long long)time(nullptr)*1000000ULL+sceKernelGetProcessTime()%1000000ULL;
 FILE*f=fopen("/data/ps4java/launcher/v1/lifecycle.jsonl","ab");if(f){fprintf(f,"{\"producer\":\"alilauncher-2.30\",\"buildId\":\"%s\",\"frontendRunId\":\"%llu\",\"stage\":\"%s\",\"code\":%d,\"processTimeUs\":%llu,\"unixTime\":%lld}\n",PS4JAVA_GPU_BUILD_ID,id,stage,code,(unsigned long long)sceKernelGetProcessTime(),(long long)time(nullptr));fflush(f);fsync(fileno(f));fclose(f);}
}
static bool regular(const char*p){struct stat st;return !lstat(p,&st)&&S_ISREG(st.st_mode)&&!S_ISLNK(st.st_mode);}
static int seedCatalog(){std::string dir=std::string(ROOT)+"/catalog",path=dir+"/mojang-manifest-v2.json";struct stat st;if(!lstat(path.c_str(),&st))return S_ISREG(st.st_mode)?0:EINVAL;if(errno!=ENOENT)return errno;if(mkdir(dir.c_str(),0700)&&errno!=EEXIST)return errno;if(lstat(dir.c_str(),&st)||!S_ISDIR(st.st_mode))return EINVAL;FILE*f=fopen("/app0/launcher/catalog/mojang-manifest-v2.json","rb");if(!f)return errno;std::string data;char block[1024];size_t n;while((n=fread(block,1,sizeof(block),f))){data.append(block,n);if(data.size()>8*1024*1024){fclose(f);return EFBIG;}}int c=ferror(f)?EIO:0;fclose(f);return c?c:lc_atomic(path.c_str(),data.c_str());}
extern "C" int orbiscraft_boot_game(void){
 if(lc_init(&store,ROOT))return 0;
 const std::string ticket=std::string(ROOT)+"/launch.ticket";if(!regular(ticket.c_str()))return 0;
 char id[48]={};char ticketLine[96]={};FILE*f=fopen(ticket.c_str(),"rb");if(!f)return 0;char line[96]={};bool ok=fgets(ticketLine,sizeof(ticketLine),f)!=nullptr;fclose(f);if(unlink(ticket.c_str()))return 0;
 char selectedId[48]={},activeId[48]={};
 const std::string choice=std::string(ROOT)+"/selected.ini",active=std::string(ROOT)+"/active.lock";
 if(regular(choice.c_str())&&regular(active.c_str())){
  FILE*g=fopen(choice.c_str(),"rb");if(g){if(fgets(line,sizeof(line),g))sscanf(line,"id=%47s",selectedId);fclose(g);}
  g=fopen(active.c_str(),"rb");if(g){if(fgets(line,sizeof(line),g))sscanf(line,"id=%47s",activeId);fclose(g);}
 }
 if(ok&&sscanf(ticketLine,"id=%47s",id)==1&&!strcmp(id,selectedId)&&!strcmp(id,activeId))for(int i=0;i<store.count;i++)if(!strcmp(id,store.items[i].id)&&!lc_launch_supported(&store.items[i])){selected=store.items[i];selectedHeap=selected.heap;int policy=orbiscraft_directory_select(selected.id);if(policy){event("game_directory_policy_failed",policy);return 0;}event("fresh_game_process_ticket_consumed",0);return 1;}
 event("invalid_ticket_rejected",EINVAL);return 0;
}
extern "C" int orbiscraft_selected_heap(void){return selectedHeap;}
extern "C" int orbiscraft_selected_fabric(void){return !strcmp(selected.loader,"fabric");}
extern "C" int orbiscraft_selected_legacy189(void){return !strcmp(selected.minecraft,"1.8.9");}
extern "C" int orbiscraft_selected_forge189(void){return !strcmp(selected.minecraft,"1.8.9")&&!strcmp(selected.loader,"forge");}
extern "C" int orbiscraft_exec_game(void){
 char body[96];snprintf(body,sizeof(body),"id=%s\n",selected.id);int c=lc_atomic((std::string(ROOT)+"/launch.ticket").c_str(),body);if(c)return c;event("game_loadexec_requested",0);
 c=orbiscraft_handoff_exec();event("game_loadexec_returned",c);if(c){unlink((std::string(ROOT)+"/launch.ticket").c_str());lc_release(&store);return orbiscraft_launch_failure_screen(c);}return EIO;
}
extern "C" int orbiscraft_return_launcher(int code){
 if(code){event("game_error_exit_preserved",code);char body[96];snprintf(body,sizeof(body),"code=%d\n",code);lc_atomic((std::string(ROOT)+"/last-game-error.ini").c_str(),body);}
 int c=lc_release(&store);event("normal_game_end_fresh_launcher_requested",c);if(c)return c;
 c=orbiscraft_handoff_exec();event("launcher_loadexec_returned",c);return orbiscraft_launch_failure_screen(c?c:EIO);
}
extern "C" int orbiscraft_auth_abort_launcher(void){int c=lc_release(&store);event("authentication_stopped_before_game_fresh_launcher_requested",c);if(c)return c;return sceSystemServiceLoadExec("/app0/eboot.bin",nullptr);}
static void progress(uint64_t files,uint64_t bytes){copiedFiles=files;copiedBytes=bytes;}
static void* cloneWorker(void*){copyCode=seedCopy?lc_seed_optimized(&copyStore,progress):lc_clone(&copyStore,&copySource,copyName,&copyResult,progress);copyDone.store(true,std::memory_order_release);return nullptr;}
struct Display{
 int handle=-1,width=1280,height=720;void*memory=nullptr;off_t offset=0;bool allocated=false;uint32_t*frames[2]={},*scanout[2]={};std::vector<uint32_t>canvas[2];int current=0;int64_t flip=0;size_t bytes=0;
 int open(int requested=1280){width=requested==1920?1920:1280;height=width*9/16;bytes=(2*size_t(width)*height*4+0x1fffff)&~size_t(0x1fffff);current=0;flip=0;handle=sceVideoOutOpen(ORBIS_VIDEO_USER_MAIN,ORBIS_VIDEO_OUT_BUS_MAIN,0,nullptr);if(handle<0)return handle;int c=sceKernelAllocateDirectMemory(0,sceKernelGetDirectMemorySize(),bytes,0x200000,3,&offset);if(c)return c;allocated=true;c=sceKernelMapDirectMemory(&memory,bytes,0x33,0,offset,0x200000);if(c)return c;scanout[0]=(uint32_t*)memory;size_t stride=(size_t(width)*height*4+0x1fffff)&~size_t(0x1fffff);scanout[1]=(uint32_t*)((unsigned char*)memory+stride);for(int n=0;n<2;n++){canvas[n].resize(1280*720);frames[n]=canvas[n].data();}OrbisVideoOutBufferAttribute a={};sceVideoOutSetBufferAttribute(&a,0x80000000,1,0,width,height,width);c=sceVideoOutRegisterBuffers(handle,0,(void*const*)scanout,2,&a);if(c)return c;return sceVideoOutSetFlipRate(handle,0);}
 int present(){if(width==1280)memcpy(scanout[current],frames[current],1280*720*4);else{auto*src=frames[current];auto*dst=scanout[current];for(int y=0;y<height;y++){int yy=y*720/height;for(int x=0;x<width;x++)dst[y*width+x]=src[yy*1280+x*1280/width];}}int c=sceVideoOutSubmitFlip(handle,current,ORBIS_VIDEO_OUT_FLIP_VSYNC,++flip);if(c)return c;for(int n=0;n<2000;n++){OrbisVideoOutFlipStatus f={};c=sceVideoOutGetFlipStatus(handle,&f);if(c)return c;if(f.flipArg==flip){current=1-current;return 0;}sceKernelUsleep(1000);}return ETIMEDOUT;}
 int close(){int c=handle>=0?sceVideoOutClose(handle):0;if(c)return c;handle=-1;if(memory){c=sceKernelMunmap(memory,bytes);if(c)return c;memory=nullptr;}if(allocated){c=sceKernelReleaseDirectMemory(offset,bytes);if(c)return c;allocated=false;}return 0;}
 ~Display(){close();}
};
extern "C" int orbiscraft_frontend(void){
 int c=lc_init(&store,ROOT);if(c)return -c;LcUi ui;lc_account_load(ui,store);bool stale=regular((std::string(ROOT)+"/active.lock").c_str());if(stale){lc_release(&store);ui.message="Previous game did not exit normally. Logs retained; installed mods stay enabled.";}event("catalog_seed_if_absent",seedCatalog());
 {int legacy=lc_seed_legacy189(&store);event("legacy189_clean_starters_seed",legacy);if(legacy)ui.message="Could not prepare clean legacy profiles (code "+std::to_string(legacy)+"). Existing profiles stay intact.";}
 {int preferred=lc_default_index(&store);if(preferred>=0){ui.selected=preferred;int saved=lc_save_default(&store);event("startup_default_profile",saved);if(saved)ui.message="Standard profile selected; startup preference could not be saved (code "+std::to_string(saved)+").";}}
 OrbisSysModuleInternal modules[]={ORBIS_SYSMODULE_INTERNAL_VIDEO_OUT,ORBIS_SYSMODULE_INTERNAL_USER_SERVICE,ORBIS_SYSMODULE_INTERNAL_PAD};
 for(auto m:modules){c=(int32_t)sceSysmoduleLoadModuleInternal(m);if(c){event("frontend_module_error",c);return c;}}
 OrbisUserServiceInitializeParams params={};params.priority=ORBIS_KERNEL_PRIO_FIFO_LOWEST;sceUserServiceInitialize(&params);int user=-1;c=sceUserServiceGetInitialUser(&user);if(c||user<0)return c?c:EINVAL;c=scePadInit();if(c)return c;int pad=scePadOpen(user,0,0,nullptr);if(pad<0)return pad;
 unsigned char*font=(unsigned char*)malloc(LC_FONT_BYTES);if(!font){scePadClose(pad);return ENOMEM;}FILE*f=fopen("/app0/launcher/font.bin","rb");if(!f||fread(font,1,LC_FONT_BYTES,f)!=LC_FONT_BYTES){if(f)fclose(f);free(font);scePadClose(pad);return EIO;}fclose(f);
 // Sign-in owns VideoOut first. Opening the instance frontend earlier creates competing displays.
 c=scePadClose(pad);pad=-1;if(c){event("pre_auth_pad_close_failed",c);free(font);return c;}int account=lc_services_startup(ROOT);event("startup_account_result",account);
 if(account==1){lc_services_stop();free(font);return 0;}

 {auto path=std::string(ROOT)+"/last-game-error.ini";FILE*error=fopen(path.c_str(),"rb");if(error){int code=0;if(fscanf(error,"code=%d",&code)==1)ui.message="Previous game stopped before completion (code "+std::to_string(code)+"). See retained startup logs; no save was reset.";fclose(error);unlink(path.c_str());}}
 {auto path=std::string(ROOT)+"/game-failure-type.ini";FILE*f=fopen(path.c_str(),"rb");if(f){char type[161]={};if(fscanf(f,"type=%160s",type)==1)ui.message=std::string("Game startup failed: ")+type+". Error logs retained; installed mods were not disabled.";fclose(f);unlink(path.c_str());}}
 ui.accountRequired=account!=0;if(ui.accountRequired){ui.tab=7;ui.message=lc_services_account_attempted()?"Microsoft sign-in stopped (code "+std::to_string(account)+"). Open Account to retry.":"Launcher runtime initialization failed (code "+std::to_string(account)+"). Microsoft was not contacted; boot log retained.";}
 pad=scePadOpen(user,0,0,nullptr);if(pad<0){free(font);return pad;}
 Display display;{FILE*setting=fopen((std::string(ROOT)+"/frontend-display.ini").c_str(),"rb");if(setting){int width=1280;if(fscanf(setting,"width=%d",&width)==1&&width==1920)ui.outputWidth=1920;fclose(setting);}}c=display.open(ui.outputWidth);if(c&&ui.outputWidth!=1280){int release=display.close();if(!release){ui.outputWidth=1280;c=display.open();}}event("frontend_video_open",c);if(c){free(font);scePadClose(pad);return c;}
 static orbiscraft::PhysicalInput physical;static orbiscraft::Input input;static orbiscraft::LegacyBridge bridge;static orbiscraft::Events usb;input.viewport(display.width,display.height);event("frontend_hid_open",physical.open(user));bridge.gamepadUsed(ui);
 orbiscraft::TouchpadPointer touchpad;{OrbisPadInformation info={};int result=scePadGetControllerInformation(pad,&info);if(!result)touchpad.resolution(info.touchResolutionX,info.touchResolutionY);event("frontend_touchpad_information",result);event("frontend_touchpad_width",touchpad.width());event("frontend_touchpad_height",touchpad.height());}
 uint32_t previous=0;bool connected=false,inputArmed=false;uint64_t nextRepeat=0;pthread_t worker={};int action=0;
 if(!account){if(lc_default_index(&store)<0){copyStore=store;seedCopy=true;copying=true;copyDone=false;ui.serviceTitle="Preparing Fabulously Optimized";pthread_attr_t a;int e=pthread_attr_init(&a);if(!e){e=pthread_attr_setstacksize(&a,512*1024);if(!e)e=pthread_create(&worker,&a,cloneWorker,nullptr);pthread_attr_destroy(&a);}if(e){copying=false;ui.message="Cannot start pack preparation worker";}}}

 while(!action){
  usb.clear();physical.poll(input,usb);for(unsigned n=0;n<usb.count;n++)if(usb.items[n].type==orbiscraft::KeyDown&&usb.items[n].key==65)ui.outputWidth=1280;{std::string id=store.count?store.items[std::min(ui.selected,store.count-1)].id:"";if(lc_services_poll(ui)){lc_reload(&store);ui.selected=0;for(int n=0;n<store.count;n++)if(id==store.items[n].id)ui.selected=n;if((ui.requestAction=="appearance.set"||ui.requestAction.find("mods.")==0)&&ui.tab==8){ui.listKind="content";lc_search(ui,store);}}}
  if(copying&&copyDone.load(std::memory_order_acquire)){pthread_join(worker,nullptr);copying=false;copyDone=false;lc_reload(&store);ui.selected=0;if(seedCopy){int preferred=lc_default_index(&store);if(preferred>=0)ui.selected=preferred;}else for(int n=0;n<store.count;n++)if(!strcmp(store.items[n].id,copyResult.id))ui.selected=n;ui.profile=!seedCopy;ui.tab=0;ui.serviceTitle.clear();ui.message=copyCode?copyStore.error:seedCopy?"OrbisCraft Optimized ready - clean instance, tested 1.20.1 Fabric baseline":"Copy ready. Original remains untouched.";seedCopy=false;}
  if(!copying&&!ui.accountRequired&&!lc_services_account_ready()){action=4;event("account_refresh_requires_signin",0);break;}
  OrbisPadData p={};c=scePadReadState(pad,&p);connected=!c&&p.connected;
  uint64_t now=sceKernelGetProcessTime();uint32_t raw=connected?p.buttons:0;
  if(!inputArmed&&connected&&!raw&&!p.touch.fingers&&!input.held())inputArmed=true;
  bool recovery=(raw&(LC_L1|LC_R1|LC_CIRCLE))==(LC_L1|LC_R1|LC_CIRCLE);
  uint32_t consumed=touchpad.sample(p,c,now,input,usb,display.width,display.height,inputArmed&&!copying&&!recovery);
  uint32_t b=raw&~consumed;if(connected&&!touchpad.active()){if(p.leftStick.x<55)b|=LC_LEFT;if(p.leftStick.x>200)b|=LC_RIGHT;if(p.leftStick.y<55)b|=LC_UP;if(p.leftStick.y>200)b|=LC_DOWN;}
  uint32_t pressed=b&~previous;uint32_t direction=b&(LC_UP|LC_DOWN|LC_LEFT|LC_RIGHT);
  if(direction&&b==previous&&now>=nextRepeat){pressed|=direction;nextRepeat=now+160000;}else if(b!=previous)nextRepeat=now+420000;previous=b;
  if(!inputArmed){pressed=0;usb.clear();}
  if(recovery){ui.outputWidth=1280;pressed=0;}
  if(pressed&&!copying){action=lc_input(ui,store,pressed,&selected);if(!touchpad.active())bridge.gamepadUsed(ui);}
  if(!action)action=bridge.input(usb,ui,store,&selected,copying);
  if(ui.accountRequired&&ui.tab!=7){ui.tab=7;ui.message="Complete Microsoft sign-in before opening the instance launcher.";action=0;}
  if(action==1&&!lc_services_account_ready()){action=0;lc_release(&store);ui.accountRequired=true;ui.tab=7;ui.message="No current verified account session. Play cannot initiate sign-in or fall back to demo.";}
  if(action==1){int transfer=orbiscraft_handoff_prepare();if(transfer){event("play_shared_handoff_precheck_failed",transfer);lc_release(&store);action=0;ui.message="Cannot securely transfer the account (code "+std::to_string(transfer)+"). Launcher remains open; no game launched.";}}
  if(action==3){seedCopy=false;copySource=selected;copyStore=store;snprintf(copyName,sizeof(copyName),"%s",ui.edit.c_str());copiedFiles=0;copiedBytes=0;copying=true;copyDone=false;pthread_attr_t a;int e=pthread_attr_init(&a);if(!e){e=pthread_attr_setstacksize(&a,512*1024);if(!e)e=pthread_create(&worker,&a,cloneWorker,nullptr);pthread_attr_destroy(&a);}if(e){copying=false;ui.message="Cannot start copy worker";}action=0;}
  if(!ui.request.empty()&&!copying){c=lc_services_submit(ROOT,ui.request,ui.tab,ui.listKind);ui.serviceBusy=!c;if(c)ui.message="Cannot start service: "+std::to_string(c);ui.request.clear();}
  if(ui.serviceControl){if(ui.serviceControl<4)lc_services_control(ui.serviceControl);else{int recovery=lc_services_recover(ROOT);ui.message=recovery?"Recovery refused while a service worker may be active":"Stale service lock cleared in this fresh frontend process";}ui.serviceControl=0;}
  if(copying){ui.copiedFiles=copiedFiles;ui.copiedBytes=copiedBytes;}
  if(ui.outputWidth!=display.width){int resized=display.close();if(!resized)resized=display.open(ui.outputWidth);if(resized){int release=display.close();if(!release){ui.outputWidth=1280;resized=display.open();}ui.message="Launcher display change failed; 720p recovery requested";}if(resized){event("frontend_resize_failed",resized);action=-1;break;}input.viewport(display.width,display.height);std::string mode="width="+std::to_string(display.width)+"\n";int saved=lc_atomic((std::string(ROOT)+"/frontend-display.ini").c_str(),mode.c_str());event("frontend_display_mode",saved?saved:display.width);}
  bridge.draw(display.frames[display.current],font,ui,store,connected,copying,input.mouseConnected()||touchpad.active());c=display.present();if(c){event("frontend_present_error",c);if(display.width==1920){int release=display.close();if(!release){ui.outputWidth=1280;c=display.open();if(!c){input.viewport(1280,720);lc_atomic((std::string(ROOT)+"/frontend-display.ini").c_str(),"width=1280\n");ui.message="Display acknowledgement failed; recovered to 720p";}}}if(c)action=-1;}
 }
 event("frontend_touchpad_samples",(int)touchpad.stats.samples);event("frontend_touchpad_moves",(int)touchpad.stats.moves);event("frontend_touchpad_taps",(int)touchpad.stats.taps);event("frontend_touchpad_presses",(int)touchpad.stats.presses);event("frontend_touchpad_scrolls",(int)touchpad.stats.scrolls);event("frontend_touchpad_rejected",(int)touchpad.stats.rejected);
 if(copying)pthread_join(worker,nullptr);
 c=lc_services_stop();event("frontend_service_jvm_stopped",c);if(c){lc_release(&store);return c;}
 int hidCode=physical.close(&usb,&input);event("frontend_hid_released",hidCode);if(hidCode){lc_release(&store);return hidCode;}
 ali_art_stop();int closeCode=display.close();event("frontend_video_released",closeCode);free(font);int padCode=scePadClose(pad);event("frontend_pad_released",padCode);
 if(closeCode||padCode){lc_release(&store);return closeCode?closeCode:padCode;}
 if(action==4){orbiscraft_handoff_clear();return sceSystemServiceLoadExec("/app0/eboot.bin",nullptr);}
 if(action==1){selectedHeap=selected.heap;event("instance_play_selected",selectedHeap);return 1;}
 return action==2?0:EIO;
}

extern "C" int orbiscraft_launch_failure_screen(int code){
 int init=lc_init(&store,ROOT);if(init)return init;
 event("visible_launch_failure",code);
 OrbisSysModuleInternal modules[]={ORBIS_SYSMODULE_INTERNAL_VIDEO_OUT,ORBIS_SYSMODULE_INTERNAL_USER_SERVICE,ORBIS_SYSMODULE_INTERNAL_PAD};
 for(auto m:modules)sceSysmoduleLoadModuleInternal(m);
 OrbisUserServiceInitializeParams params={};params.priority=ORBIS_KERNEL_PRIO_FIFO_LOWEST;sceUserServiceInitialize(&params);scePadInit();
 int user=-1;sceUserServiceGetInitialUser(&user);int pad=user>=0?scePadOpen(user,0,0,nullptr):-1;
 unsigned char*font=(unsigned char*)malloc(LC_FONT_BYTES);if(!font)return ENOMEM;FILE*f=fopen("/app0/launcher/font.bin","rb");
 if(!f){free(font);if(pad>=0)scePadClose(pad);return EIO;}bool read=fread(font,1,LC_FONT_BYTES,f)==LC_FONT_BYTES;fclose(f);if(!read){free(font);if(pad>=0)scePadClose(pad);return EIO;}
 Display display;int error=display.open();orbiscraft::PhysicalInput physical;orbiscraft::Input input;orbiscraft::Events events;input.viewport(1280,720);if(!error&&user>=0)physical.open(user);
 uint32_t prior=0;bool armed=false;int choice=0;
 while(!error&&!choice){
  events.clear();physical.poll(input,events);uint32_t b=0;OrbisPadData state={};if(pad>=0&&!scePadReadState(pad,&state)&&state.connected)b=state.buttons;
  if(!armed){if(!b&&!input.held())armed=true;events.clear();}else{uint32_t rise=b&~prior;if(rise&LC_CROSS)choice=1;if(rise&LC_CIRCLE)choice=2;
   for(unsigned n=0;n<events.count;n++){const auto&e=events.items[n];if((e.type==orbiscraft::KeyDown&&e.key==orbiscraft::Enter)||(e.type==orbiscraft::PointerDown&&e.button==0))choice=1;if((e.type==orbiscraft::KeyDown&&e.key==orbiscraft::Escape)||(e.type==orbiscraft::PointerDown&&e.button==1))choice=2;}}
  prior=b;lc_draw_failure(display.frames[display.current],font,code);error=display.present();
 }
 physical.close(&events,&input);display.close();free(font);if(pad>=0)scePadClose(pad);
 if(choice==1){unlink((std::string(ROOT)+"/launch.ticket").c_str());lc_release(&store);return orbiscraft_handoff_exec();}
 return error;
}
