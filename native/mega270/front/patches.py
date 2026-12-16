"""AliLauncher by AliHashemYT. Edits to the 2.67 platform.cpp and store.cpp: the plain-language launcher (2.69) and
every Minecraft version, quiet mod updates and a picture from PLAY on (2.70, platform270 and ui/store270.inc)."""


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:140])
    return text.replace(old, new)


def between(text, start, end, new):
    """Replace from start up to (not including) end."""
    assert text.count(start) == 1, start
    a = text.index(start)
    b = text.index(end, a)
    return text[:a] + new + text[b:]


def platform(t):
    # No starter games: the player makes the ones they want with New Game, and deleted games stay deleted.
    t = once(t, 'int lc_seed_comparison253(LcStore*);\n', '')
    t = between(t, '/* 2.63: one fresh "Minecraft <v> Vanilla" per version', 'static bool regular(const char*p)', '')
    t = once(t, 'extern "C" int lc_game25_listed(const char*);\n', '')
    t = once(t, 'extern "C" int lc_create_game25(LcStore*,const char*,const char*,LcInstance*);\n', '')
    t = once(t, 'event("experimental263_profile_seed",seed263());event("game25_profile_seed",seed25());event("game_comparison_seed",lc_seed_comparison253(&store));\n',
             '\n')
    t = between(t, ' {int legacy=lc_seed_legacy189(&store);', ' OrbisSysModuleInternal modules[]={',
                ' /* 2.69: nothing is created at startup. The game played last is selected, as it is the first card. */\n'
                ' {if(lc_default_index(&store)>=0)event("startup_default_profile",lc_save_default(&store));auto order=ali_library(ui,store);if(!order.empty())ui.selected=order[0];}\n')
    t = between(t, ' if(!account){if(lc_default_index(&store)<0){copyStore=store;', '\n while(!action){', '')
    # New games are prepared by the same worker as copies, so the screen keeps moving meanwhile.
    t = once(t, 'static bool seedCopy=false;static int copyCode;', 'static int createKind=-1;static int copyCode;')
    t = once(t, 'copyCode=seedCopy?lc_seed_optimized(&copyStore,progress):lc_clone(',
             'copyCode=createKind>=0?lc_create_template(&copyStore,copyName,createKind,&copyResult,progress):lc_clone(')
    t = once(t, 'ui.selected=0;if(seedCopy){int preferred=lc_default_index(&store);if(preferred>=0)ui.selected=preferred;}else for(int n=0;n<store.count;n++)if(!strcmp(store.items[n].id,copyResult.id))ui.selected=n;ui.profile=!seedCopy;ui.tab=0;ui.serviceTitle.clear();ui.message=copyCode?copyStore.error:seedCopy?"OrbisCraft Optimized ready - clean instance, tested 1.20.1 Fabric baseline":"Copy ready. Original remains untouched.";seedCopy=false;}',
             'ui.serviceTitle.clear();if(copyCode){ui.selected=std::min(ui.selected,std::max(0,store.count-1));ui.message=copyStore.error[0]?ali_plain(copyStore.error):"That did not work. Check that the PS4 has free space and try again.";}else{for(int n=0;n<store.count;n++)if(!strcmp(store.items[n].id,copyResult.id))ui.selected=n;ui.profile=true;ui.profileAction=0;ui.tab=0;ui.rows.clear();ui.listKind.clear();ui.focusPage.clear();ui.message=createKind>=0?"Your new game is ready. Press X on PLAY to start it.":"The copy is ready. The first game was not changed.";}}')
    t = once(t, 'if(action==3){seedCopy=false;copySource=selected;copyStore=store;snprintf(copyName,sizeof(copyName),"%s",ui.edit.c_str());',
             'if(action==3||action==6){createKind=action==6?ui.createKind:-1;ui.serviceTitle=action==6?"Making your game":"Copying your game";copySource=selected;copyResult={};copyStore=store;copyStore.error[0]=0;copyCode=0;snprintf(copyName,sizeof(copyName),"%s",ui.edit.c_str());')
    t = once(t, 'if(e){copying=false;ui.message="Cannot start copy worker";}action=0;}', 'if(e){copying=false;ui.serviceTitle.clear();ui.message="That did not work. Try again.";}action=0;}')
    # Buttons act on the one visible focus.
    t = once(t, 'action=lc_input(ui,store,pressed,&selected);if(!touchpad.active())bridge.gamepadUsed(ui);',
             'if(!touchpad.active())bridge.gamepadUsed(ui);action=bridge.pad(pressed,ui,store,&selected);')
    # Plain messages.
    say = [
        ('ui.message="Previous game did not exit normally. Logs retained; installed mods stay enabled.";',
         'ui.message="The last game did not close properly. Your worlds and mods are still here.";'),
        ('ui.message="Previous game stopped before completion (code "+std::to_string(code)+"). See retained startup logs; no save was reset.";',
         'ui.message="The last game stopped with an error ("+std::to_string(code)+"). Your worlds are safe.";'),
        ('ui.message=std::string("Game startup failed: ")+type+". Error logs retained; installed mods were not disabled.";',
         'ui.message=std::string("The game could not start (")+type+"). Your worlds and mods are safe.";'),
        ('std::string text=message;\n', 'std::string text="Minecraft 26.3 closed because of an error ("+std::to_string(outcome.code)+"). Your worlds are safe.";\n'),
        ('version="(Java 25)";', 'version="26.x";'),
        ('"Microsoft sign-in stopped (code "+std::to_string(account)+"). Open Account to retry."',
         '"You are not signed in yet (error "+std::to_string(account)+"). Press X to try again."'),
        ('"Launcher runtime initialization failed (code "+std::to_string(account)+"). Microsoft was not contacted; boot log retained."',
         '"The launcher could not start its sign-in (error "+std::to_string(account)+"). Restart AliLauncher."'),
        ('ui.message="Complete Microsoft sign-in before opening the instance launcher.";', 'ui.message="Sign in first. Then you can use the rest.";'),
        ('ui.message="No current verified account session. Play cannot initiate sign-in or fall back to demo.";', 'ui.message="Your login ran out. Sign in again to play.";'),
        ('ui.message="Cannot securely transfer the account (code "+std::to_string(transfer)+"). Launcher remains open; no game launched.";',
         'ui.message="The game could not be started (error "+std::to_string(transfer)+"). Try again.";'),
        ('ui.message="Cannot start service: "+std::to_string(c);', 'ui.message="That could not be started (error "+std::to_string(c)+"). Try again.";'),
        ('if(ui.serviceControl<4)lc_services_control(ui.serviceControl);else',
         'if(ui.serviceControl==3&&!ui.serviceBusy){ui.serviceBusy=lc_services_control(3);ui.message=ui.serviceBusy?"Trying again...":"There is nothing to try again.";}else if(ui.serviceControl<4)lc_services_control(ui.serviceControl);else'),
        ('"Recovery refused while a service worker may be active":"Stale service lock cleared in this fresh frontend process"',
         '"Something is still running. Wait for it to finish.":"Done. Downloads can start again."'),
        ('ui.message="Launcher display change failed; 720p recovery requested";', 'ui.message="Your TV did not accept that. Back to 720p.";'),
        ('ui.message="Display acknowledgement failed; recovered to 720p";', 'ui.message="Your TV did not accept that. Back to 720p.";'),
    ]
    for old, new in say:
        t = once(t, old, new)
    # After a job: keep the same game highlighted, show a new game, and load what the page was waiting for.
    t = once(t, 'if((ui.requestAction=="appearance.set"||ui.requestAction.find("mods.")==0)&&ui.tab==8){ui.listKind="content";lc_search(ui,store);}',
             'if(!ui.openGame.empty()){for(int n=0;n<store.count;n++)if(ui.openGame==store.items[n].id){ui.selected=n;ui.profile=true;ui.profileAction=0;ui.tab=0;ui.rows.clear();ui.listKind.clear();ui.query.clear();ui.focusPage.clear();ui.message="Your new game is ready. Press X on PLAY to start it.";}ui.openGame.clear();}'
             'if(ui.focusId==LC_CARD)ui.focusValue=ui.selected;if(ui.backId==LC_CARD)ui.backValue=ui.selected;'
             'const bool again=ui.reloadList;ui.reloadList=false;if(ui.request.empty()&&((again&&ui.tab==8)||((ui.tab==2||ui.tab==3||ui.tab==9)&&ui.listKind.empty()))){if(ui.tab==8)ui.listKind="content";lc_search(ui,store);}')
    if '"ui_layout.h"' not in t:
        t = once(t, '#include "r4_bridge.h"\n', '#include "r4_bridge.h"\n#include "ui_layout.h"\n')
    for gone in ('seedCopy', 'seed25', 'seed263', 'lc_seed_'):
        assert gone not in t, gone
    return platform270(t)


# 2.70. The list Mojang publishes is taken from the package again when that copy is newer than the saved one.
CATALOG = r"""static bool catalogText(const char*path,std::string&data){data.clear();struct stat st;if(lstat(path,&st)||!S_ISREG(st.st_mode))return false;FILE*f=fopen(path,"rb");if(!f)return false;char block[4096];size_t n;while((n=fread(block,1,sizeof(block),f))&&data.size()<=8*1024*1024)data.append(block,n);const bool ok=!ferror(f)&&data.size()<=8*1024*1024&&data.find('\0')==std::string::npos;fclose(f);return ok;}
// The newest release time in the list. All of them are written the same way (2026-12-08T09:55:40+00:00), so text order is time order.
static std::string catalogNewest(const std::string&data){std::string best;size_t at=0;const std::string key="\"releaseTime\"";while((at=data.find(key,at))!=std::string::npos){at+=key.size();while(at<data.size()&&(data[at]==' '||data[at]==':'||data[at]=='\n'||data[at]=='\r'||data[at]=='\t'))at++;if(at>=data.size()||data[at]!='"')continue;const size_t end=data.find('"',++at);if(end==std::string::npos)break;const std::string t=data.substr(at,end-at);if(t.size()>=19&&t.size()<40&&t[4]=='-'&&t[10]=='T'&&t>best)best=t;at=end;}return best;}
static int seedCatalog(){
 const std::string dir=std::string(ROOT)+"/catalog",path=dir+"/mojang-manifest-v2.json";struct stat st;if(mkdir(dir.c_str(),0700)&&errno!=EEXIST)return errno;if(lstat(dir.c_str(),&st)||!S_ISDIR(st.st_mode))return EINVAL;
 std::string ours,saved;if(!catalogText("/app0/launcher/catalog/mojang-manifest-v2.json",ours))return EIO;const std::string newest=catalogNewest(ours);if(newest.empty())return EPROTO;
 if(!lstat(path.c_str(),&st)){if(!S_ISREG(st.st_mode))return EINVAL;if(catalogText(path.c_str(),saved)&&catalogNewest(saved)>=newest)return 0;}
 return lc_atomic(path.c_str(),ours.c_str());
}
"""


def platform270(t):
    t = between(t, 'static int seedCatalog(){', 'extern "C" int orbiscraft_frontend_only();', CATALOG)
    t = once(t, 'event("catalog_seed_if_absent",seedCatalog());', 'event("catalog_seed_if_newer",seedCatalog());')
    # Games of the generic Java 17 route run in game-c2.bin only. Their marker decides, never the version text alone.
    t = once(t, 'extern "C" int orbiscraft_handoff_exec_target(const char*);\n',
             '/* 2.70, for the Java 17 bootstrap: 1 for a game with a valid port17-instance.ini of a listed version. */\n'
             'extern "C" int orbiscraft_selected_generic17(void){return selected.id[0]&&lc_generic17_instance(&selected)&&lc_generic17_listed(selected.minecraft,nullptr,nullptr);}\n'
             '/* "" while no game was chosen. */\n'
             'extern "C" const char* orbiscraft_selected_version(void){return selected.minecraft;}\n'
             'extern "C" int orbiscraft_handoff_exec_target(const char*);\n')
    t = once(t, 'ali_c2_game_profile()?orbiscraft_handoff_exec_target("/app0/game-c2.bin")', 'lc_generic17_instance(&selected)||ali_c2_game_profile()?orbiscraft_handoff_exec_target("/app0/game-c2.bin")')
    t = once(t, 'selectedHeap=selected.heap;int policy=', 'selectedHeap=selected.heap;lc_loading_title(selected.minecraft);int policy=')
    # New games of any version, and nothing changes a game while it is copied.
    t = once(t, 'static char copyName[65];', 'static char copyName[65],copyVersion[40];')
    t = once(t, 'static void* cloneWorker(void*){copyCode=createKind>=0?lc_create_template(&copyStore,copyName,createKind,&copyResult,progress):lc_clone(&copyStore,&copySource,copyName,&copyResult,progress);',
             'static void* cloneWorker(void*){copyCode=lc_services_quiet_wait();if(!copyCode)copyCode=createKind>=0?lc_create_template(&copyStore,copyName,createKind,&copyResult,progress,copyVersion):lc_clone(&copyStore,&copySource,copyName,&copyResult,progress);')
    t = once(t, 'copyCode=0;snprintf(copyName,sizeof(copyName),"%s",ui.edit.c_str());',
             'copyCode=0;snprintf(copyName,sizeof(copyName),"%s",ui.edit.c_str());snprintf(copyVersion,sizeof(copyVersion),"%s",ui.createVersion.c_str());lc_services_quiet_cancel();')
    # The picture stays and keeps moving from PLAY until this process ends.
    t = once(t, 'extern "C" int orbiscraft_frontend(void){\n', STARTING + 'extern "C" int orbiscraft_frontend(void){\n')
    t = once(t, 'uint64_t nextRepeat=0;pthread_t worker={};int action=0;\n', 'uint64_t nextRepeat=0;pthread_t worker={};int action=0;\n' + STATE)
    t = once(t, '  if(action==3||action==6){createKind=', CREATE + '  if(action==3||action==6){createKind=')
    t = once(t, ';ui.message=createKind>=0?"Your new game is ready. Press X on PLAY to start it.":"The copy is ready. The first game was not changed.";}}',
             ';ui.message=createKind>=0?"Your new game is ready. Press X on PLAY to start it.":"The copy is ready. The first game was not changed.";' + MODS + '}}')
    t = once(t, '  if(ui.serviceControl){if(', BACKGROUND + '  if(ui.serviceControl){if(')
    t = once(t, '((again&&ui.tab==8)||', '((again&&(ui.tab==8||ui.tab==6))||')
    t = once(t, 'ui.focusValue=ui.selected;if(ui.backId==LC_CARD)ui.backValue=ui.selected;', 'ui.focusValue=ui.selected;if(ui.backId==LC_CARD)ui.backValue=ui.selected;newest();')
    t = once(t, ' c=lc_services_stop();event("frontend_service_jvm_stopped",c);',
             ' if(action==1){lc_loading_title(selected.minecraft);startingScreen={&display,font,sceKernelGetProcessTime(),0};starting_tick();}\n'
             ' c=lc_services_stop(action==1?starting_tick:nullptr);startingScreen={};event("frontend_service_jvm_stopped",c);')
    t = once(t, 'if(pressed&&!copying){', 'if(pressed||usb.count)quietAfter=now+5000000;\n  if(pressed&&!copying){')
    assert t.count('lc_services_stop()') == 1  # only the one before any window exists
    return t


STARTING = r"""// 2.70: from PLAY on there is always a picture that moves. The game process opens with the same one.
static struct {Display*display;const unsigned char*font;uint64_t began,next;} startingScreen;
static void starting_tick(){
 auto&s=startingScreen;if(!s.display)return;const uint64_t now=sceKernelGetProcessTime();if(now<s.next)return;s.next=now+100000;
 lc_draw_loading(s.display->frames[s.display->current],s.font,0,0,now-s.began,0);if(s.display->present())s.display=nullptr; // a picture never stops a game
}
"""
STATE = r""" AliQuiet background;uint64_t quietAfter=sceKernelGetProcessTime()+5000000;auto newest=[&]{char v[33];ui.newestVersion=!ui.tryVersion.empty()?ui.tryVersion:lc_game25_newest(v)?v:"";};newest();
"""
# The files of a version are complete: make the game. A question or keyboard that is open is finished first.
CREATE = r"""  if(!action&&!ui.makeVersion.empty()&&!ui.modal&&!copying&&!ui.serviceBusy&&ui.request.empty()){ui.createKind=10;ui.createVersion=ui.makeVersion;ui.edit=ui.makeName;ui.makeVersion.clear();ui.makeName.clear();action=6;}
"""
# 26.4 can start at once with the mods of the package, so its update is quiet. Other versions get their mods now.
MODS = r"""if(createKind==8||createKind==10)for(int n=0;n<store.count;n++)if(!strcmp(store.items[n].id,copyResult.id)&&ali_auto_mods(store.items[n])){if(createKind==8){background.wanted.push_back(copyResult.id);}else if(ui.request.empty()&&!ui.serviceBusy){ui.requestAction="mods.auto";ui.request="{\"schema\":1,\"action\":\"mods.auto\",\"instanceId\":"+ali_json(copyResult.id)+",\"quiet\":false}";ui.serviceTitle="Getting Sodium and the controller mod";ui.serviceMessage="Your game is made. Getting Sodium and the controller mod...";ui.message.clear();}}"""
BACKGROUND = r"""  // Background jobs: only when the player does nothing, and never on a page that shows files.
  ui.quietBusy=lc_services_quiet_running();if(ui.quietBusy&&(ui.modal==2||ui.modal==3||ui.deleteWhenFree))lc_services_quiet_cancel();
  if(ui.deleteWhenFree&&!ui.quietBusy){ui.deleteWhenFree=false;if(ui.modal==3)lc_input(ui,store,LC_CROSS,&selected);}
  if(!ui.quietNewest.empty()){background.newest=ui.askedNewest=ui.quietNewest;ui.quietNewest.clear();}
  if(!action&&!ui.quietBusy&&!ui.serviceBusy&&!copying&&ui.request.empty()&&!ui.accountRequired&&lc_services_account_ready()){
   std::string quiet;if(!ui.quietRequest.empty()){if(ui.tab==6&&!lc_services_quiet(ROOT,ui.quietRequest))ui.versionNews=1;ui.quietRequest.clear();}
   else if(now>=quietAfter&&!ui.modal&&(ui.tab==0||ui.tab==1||ui.tab==4||ui.tab==5)&&ui.listKind.rfind("fm-",0)!=0&&ali_quiet_next(store,time(nullptr),background,quiet))lc_services_quiet(ROOT,quiet);
  }
"""


KIND = r"""int lc_create_template(LcStore*s,const char*name,int kind,LcInstance*out,void(*progress)(uint64_t,uint64_t),const char*version){
 if(kind==8){if(!lc_game25_listed("26.4"))return bad(s,ENOTSUP,"Minecraft 26.4 is not offered by this AliLauncher package");return lc_create_game25(s,name,"26.4",out);}
 if(kind==9)return create263(s,name,out);
 if(kind==10)return createVersion(s,name,version,out);
 if(kind>=3&&kind<=7)return lc_create_legacy189(s,name,kind-3,out);
 if(kind<0||kind>2)return EINVAL;
 if(kind==1||kind==2)return createSmooth(s,name,out,progress);
 return lc_create(s,name,"vanilla",1536,out);
}

"""


def store(t):
    # A half-written file left by a power cut must not stop every later save. Nothing else writes these files.
    t = once(t, 'if(lstat(t.c_str(),&st)==0)return EEXIST;', 'if(lstat(t.c_str(),&st)==0&&(!S_ISREG(st.st_mode)||unlink(t.c_str())))return EEXIST;')
    t = once(t, '||s->count>=LC_INSTANCE_LIMIT)return EINVAL;', ')return EINVAL;if(s->count>=LC_INSTANCE_LIMIT)return E2BIG;')
    # 2.70: store270.inc decides what can start, makes the new kinds of games and reads what the screens show.
    t = once(t, '#include "standard_template_files.h"\n', '')
    t = once(t, 'int lc_reload(LcStore*s){', 'static void lc_details(const std::string&,LcInstance&);\nint lc_reload(LcStore*s){')
    t = once(t, 'i.mods=mods;appearance(path,i);', 'i.mods=mods;appearance(path,i);lc_details(path,i);')
    t = between(t, '/* Why a marker instance cannot start, or nullptr. */', 'int lc_select(LcStore*s,', '#include "store270.inc"\n')
    t = between(t, 'static const char*foRoot=', 'static const char*legacyNames[]', KIND)
    t = once(t, '(!strcmp(version,"26.3")||lc_game25_listed(version))', '(!strcmp(version,"26.3")||lc_game25_allowed(version))')
    # A copy keeps its version and what is known about its mods.
    t = once(t, '"port263-instance.ini"};', '"port263-instance.ini","port17-instance.ini","auto-mods.ini"};')
    t = once(t, 'if(e)return bad(s,e,"Clone stopped; original unchanged");',
             'if(!e&&plain(instance(s,source->id)+"/auto-mods-good",true))e=tree(instance(s,source->id)+"/auto-mods-good",stage+"/auto-mods-good",0,files,bytes,progress);if(e)return bad(s,e,"Clone stopped; original unchanged");')
    for gone in ('fabulously', 'createFo', 'overlayStandard', 'lc_standard_files'):
        assert gone not in t, gone
    return t


def store_header(t):
    t = once(t, 'int lc_create_template(LcStore*,const char*,int,LcInstance*);',
             'int lc_create_template(LcStore*,const char*,int kind,LcInstance*,void(*progress)(uint64_t,uint64_t)=nullptr,const char*version=nullptr); // version: kind 10 only')
    t = once(t, 'char cover[256],group[49]; int coverBuiltin; };',
             'char cover[256],group[49]; int coverBuiltin;\n'
             ' // 2.70, read by lc_reload and never written to instance.ini. route: 17 generic Java 17, 25 game25.bin, 263 game263.bin, 0 the others.\n'
             ' int route,fabric,ready,plainGame,modsMode; int64_t modsCheck; char modsMissing[32]; };\n'
             'enum { LC_MODS_NONE=0,LC_MODS_AUTO,LC_MODS_KEEP,LC_MODS_OFF }; // auto-mods.ini')
    return once(t, 'int lc_launch_supported(const LcInstance*);',
                'int lc_launch_supported(const LcInstance*);\nextern "C" int lc_generic17_listed(const char*version,int*fabric,int*experimental);\nextern "C" int lc_generic17_instance(const LcInstance*);\n'
                'extern "C" int lc_game25_allowed(const char*version);\nextern "C" int lc_game25_newest(char out[33]);')


def native_ui(t):
    """Sign-in screen: the same facts (app name, private development, where the password goes, storage) in plain words."""
    say = [
        ('"AliLauncher by AliHashemYT / Microsoft sign-in"', '"AliLauncher by AliHashemYT"'),
        ('"D-pad / arrow keys: choose    Cross / Enter / click: accept    Circle / Escape: cancel"', '"D-pad: move     X: choose     Circle: cancel"'),
        ('"LOCAL VAULT PASSWORD - never enter your Microsoft password here."', '"This is a new password just for AliLauncher. Never type your Microsoft password here."'),
        ('"Physical keyboard: type / Backspace / Enter. Controller: D-pad + Cross, Square deletes."', '"D-pad and X: type     Square: delete a letter     Or use a USB keyboard"'),
        ('"Use 12-128 printable ASCII characters. Circle / Escape cancels and clears entry."', '"At least 12 letters, numbers or signs. Circle: cancel"'),
        ('"Sign in to Minecraft Java Edition"', '"Sign in with Microsoft"'),
        ('"Open this address on your phone or another device:",0,', '"1. Open this on your phone, or scan the code:",1,'),
        ('uri.empty()?"Waiting for a secure Microsoft response...":uri,1,', 'uri.empty()?"Please wait...":uri,1,'),
        ('rect(p,65,366,790,108,0xff192230);', 'text(p,65,342,"2. Type this code there:",1,0xff96a7bd);rect(p,65,382,790,92,0xff192230);'),
        ('text(p,95,387,code.empty()?"Preparing sign-in":code,2,', 'text(p,95,402,code.empty()?"Getting your code...":code,2,'),
        ('stage.empty()?"Your password is entered only on Microsoft\'s page.":stage,0,', 'plainStage(stage),1,'),
        ('"Circle / Escape / Right mouse button: cancel"', '"Circle: cancel"'),
        ('"Microsoft app: "+registration+', '"Microsoft will show this app name: "+registration+'),
        ('storage.empty()?"Account storage: PS4 encrypted SaveData when available; Sign Out in Settings.":storage', 'storage.empty()?"Your login is kept encrypted on this PS4. You can sign out in Account.":storage'),
        ('"Verify the app name on Microsoft\'s page before consent. Ownership is checked before play."', '"Only say yes if Microsoft shows that same app name. You need to own Minecraft Java."'),
        ('"Create local vault password":"Enter local vault password (or repeat to confirm)"', '"Make a password for AliLauncher":"Type your AliLauncher password (again, if it is new)"'),
    ]
    for old, new in say:
        t = once(t, old, new)
    t = once(t, ' int draw(){\n', PLAIN_STAGE + ' int draw(){\n')
    return t


# Only the text on the screen: showStage() still logs and compares the original stage names.
PLAIN_STAGE = r''' static std::string plainStage(const std::string&s){
  static const char*const words[][2]={{"Checking Xbox profile","Signing in..."},{"Xbox Live authenticated","Signing in..."},{"XSTS authenticated","Signing in..."},{"Authorizing Minecraft","Signing in..."},
   {"Minecraft Services authenticated","Signing in..."},{"Verifying Java Edition ownership","Checking that you own Minecraft Java..."},{"Java Edition ownership verified","You own Minecraft Java. Almost done..."},
   {"Refreshing the encrypted saved session","Signing you in again..."}};
  if(s.empty())return "You type your Microsoft password only on Microsoft's page.";
  for(const auto&w:words)if(s==w[0])return w[1];
  if(s.rfind("Experimental26.3: ",0)==0)return "Getting Minecraft 26.3: "+s.substr(18);
  if(s.find("expired or was revoked")!=std::string::npos)return "Your login ran out. Sign in again.";
  if(s.rfind("Memory-only session",0)==0)return "You will have to sign in again next time.";
  if(s.find("26.3 files verified")!=std::string::npos)return "Minecraft 26.3 is ready.";
  size_t at=s.find(" files verified.");if(at!=std::string::npos)return s.substr(0,at)+" is ready.";
  if(s.find("install incomplete")!=std::string::npos)return "A Minecraft version could not be downloaded. It is tried again next time.";
  return s;
 }
'''
