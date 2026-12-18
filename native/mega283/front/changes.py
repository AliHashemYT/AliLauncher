"""AliLauncher - created and maintained by AliHashemYT. 2.74: what changes in the finished 2.71 launcher sources: the dialog with
a QR code (crash report, new version), two rows in Settings and the two quiet jobs."""
from pathlib import Path


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a[:120])
    return t.replace(a, b)


NOTICE = r'''// 2.74: a crash report or a new version. The link comes in parts (one field holds 400 characters).
static bool ali_notice(LcUi&u,const LcUi&found){
 if(found.rows.empty())return false;
 if(u.modal){u.message=found.rows[0].title+". See Settings.";return true;} // never over something the player is doing
 std::string url;for(const auto&r:found.rows)url+=r.id;
 u.infoTitle=found.rows[0].title;u.infoText=found.rows[0].description;u.infoQr=url;u.modal=17;return true;
}
'''
QR = r'''// The QR code of dialog 17, made once for each link.
static void ali_qr(const std::string&url,int left,int top,int room){
 static uint8_t code[qrcodegen_BUFFER_LEN_FOR_VERSION(25)],temp[qrcodegen_BUFFER_LEN_FOR_VERSION(25)];static std::string made;static bool ready=false;
 if(url!=made){made=url;ready=qrcodegen_encodeText(url.c_str(),temp,code,qrcodegen_Ecc_LOW,1,25,qrcodegen_Mask_AUTO,true);}
 if(!ready)return;const int size=qrcodegen_getSize(code),scale=std::max(1,room/(size+8)),all=(size+8)*scale;left+=(room-all)/2;top+=(room-all)/2;
 rect(left,top,all,all,0xffffffff);for(int y=0;y<size;y++)for(int x=0;x<size;x++)if(qrcodegen_getModule(code,x,y))rect(left+(x+4)*scale,top+(y+4)*scale,scale,scale,0xff000000);
}
'''
QUIET = r''' if(state.notices){ // 2.74: was there a crash, and is there a newer AliLauncher
  if(once(state.done,"crash")){out=head+"\"crash.check\",\"quiet\":true}";return true;}
  if(once(state.done,"update")){out=head+"\"app.update\",\"quiet\":true}";return true;}
 }
'''


def edit(tree, version='2.83'):
    core = tree / 'core'
    (core / 'ali_game_size.h').write_bytes((Path(__file__).resolve().parent / 'ali_game_size.h').read_bytes())

    def change(name, *pairs):
        p = core / name
        t = p.read_text(encoding='utf8')
        for a, b in pairs:
            t = once(t, a, b)
        p.write_text(t, encoding='utf8')
    change('ui.h', (' std::string infoTitle,infoText;     // dialog 16\n', ' std::string infoTitle,infoText;     // dialogs 16 and 17\n std::string infoQr;                 // the link in the code of dialog 17\n'),
           ('struct AliQuiet {std::vector<std::string> done,wanted;std::string newest;};', 'struct AliQuiet {std::vector<std::string> done,wanted;std::string newest;bool notices=false;};'))
    change('ui_layout.h', ('ALI_BACKUPS=1190};', 'ALI_BACKUPS=1190,ALI_CRASH,ALI_UPDATE,ALI_GAME_SIZE};'))
    change('ui_layout.cpp', ('  if(u.modal==14){', '  if(u.modal==17){add(LC_ACCEPT,0,{321,540,420,65},"OK");return v;}\n  if(u.modal==14){'),
           ('return Rect{ALI_X,112.f+k*54,ALI_W,48};}; // seven rows above the QR code', 'return Rect{ALI_X,108.f+k*39,ALI_W,36};}; // ten rows above the QR code'),
           ('   add(LC_SETTING,5,line(n++),"Remember my login"', '   add(ALI_GAME_SIZE,0,line(n++),"Game screen size",ali_game_size_label(ali_game_size()));\n   add(LC_SETTING,5,line(n++),"Remember my login"'),
           ('   add(ALI_RUNTIME_CATALOG,0,line(n++),', f'   add(ALI_UPDATE,0,line(n++),"Look for a new version","You have version {version}");\n'
            '   add(ALI_CRASH,0,line(n++),"Report the last crash","Makes a code to scan with your phone");\n   add(ALI_RUNTIME_CATALOG,0,line(n++),'))
    change('ui.cpp', ('  if(u.modal==16){if(b&LC_CROSS)u.modal=0;return 0;}', '  if(u.modal==16||u.modal==17){if(b&LC_CROSS)u.modal=0;return 0;}'))
    change('ali_actions.cpp', (' case ALI_VIEW:u.listView', ' case ALI_GAME_SIZE:u.message=ali_game_size_next()?"Used the next time a game starts":"This could not be saved. Try again.";return 0;\n case ALI_CRASH:case ALI_UPDATE:if(u.serviceBusy){u.message="Wait for the current job to finish first";return 0;}\n'
           '  u.requestAction=id==ALI_CRASH?"crash.check":"app.update";u.request="{\\"schema\\":1,\\"action\\":\\""+u.requestAction+"\\"}";u.message=id==ALI_CRASH?"Looking for the last crash...":"Looking on GitHub...";return 0;\n case ALI_VIEW:u.listView'))
    change('ali_draw.inc', ('static const char*ali_modal_title(', QR + 'static const char*ali_modal_title('), (' case 16:return u.infoTitle.c_str();', ' case 16:case 17:return u.infoTitle.c_str();'),
           (' if(u.modal==16)ali_wrap(321,232,880,5,u.infoText,1,WHITE,42);', ' if(u.modal==16)ali_wrap(321,232,880,5,u.infoText,1,WHITE,42);\n if(u.modal==17){ali_wrap(321,232,480,7,u.infoText,1,WHITE,42);ali_qr(u.infoQr,826,222,380);}'),
           ('if(u.modal==16)return {{0,"OK"}};', 'if(u.modal==16||u.modal==17)return {{0,"OK"}};'), ('"Version 2.71"', f'"Version {version}"'),
           ('ali_asset("creator-qr.png"),ALI_X,500,112,112)', 'ali_asset("creator-qr.png"),ALI_X,506,112,112)'))
    for name in ('ui_layout.cpp', 'ali_actions.cpp'):
        p = core / name
        p.write_text('#include "ali_game_size.h"\n' + p.read_text(encoding='utf8'), encoding='utf8')
    p = core / 'ui.cpp'
    t = p.read_text(encoding='utf8')
    p.write_text('#include "../auth/qrcodegen/qrcodegen.h"\n' + t, encoding='utf8')
    change('catalog_ui.cpp', (' for(int n=0;n<s.count;n++)if(s.items[n].route==25&&!s.items[n].ready', QUIET + ' for(int n=0;n<s.count;n++)if(s.items[n].route==25&&!s.items[n].ready'),
           (' if(once(state.done,"versions")){', ' if(state.notices&&once(state.done,"shaders")){out=head+"\\"mods.auto.shaders\\",\\"quiet\\":true}";return true;} // 2.83: shaders for the games that were here before\n if(once(state.done,"versions")){'))
    change('services.cpp', ('// True when games or versions changed. Never a message', NOTICE + '// True when games or versions changed. Only a crash or a new version opens a dialog. Never a message'),
           (' }else changed=!outcome;\n', ' }else if(action=="crash.check"||action=="app.update"){LcUi found;if(!outcome&&readDisplay(found))ali_notice(u,found);}\n else changed=!outcome;\n'),
           (' if(autoJob){ // the game itself', ' if(action=="crash.check"||action=="app.update"){LcUi found;u.message=said;if(!outcome&&readDisplay(found)&&ali_notice(u,found)&&u.modal==17)u.message.clear();return true;}\n if(autoJob){ // the game itself'))
    change('platform.cpp', (' AliQuiet background;', ' AliQuiet background;background.notices=true;'))
    add_more(change)
    first_time(tree, change)


def add_more(change):
    """2.78: "+ Add more" on the Mods, Textures, Shaders, Data packs and Worlds pages of every game. Tab 2 is the search page for the
    category in contentCategory, for the version of the chosen game; with profile set it was opened from that game and goes back to it."""
    change('ui_layout.cpp',
           ('bool ali_can_download_mods(const LcInstance&i){return !strcmp(i.minecraft,"1.20.1")&&!strcmp(i.loader,"fabric");}', 'bool ali_can_download_mods(const LcInstance&i){return ali_takes_mods(i);}'),
           ('const bool online=k==0&&game&&ali_can_download_mods(*game),', 'const bool mods=k==0&&game&&ali_can_download_mods(*game),online=mods||(k>0&&k<4),'),
           ('"Get more mods"});if(usb)actions.push_back({ALI_USB_IMPORT,"Copy from USB"});', '"+ Add more"});if(usb)actions.push_back({ALI_USB_IMPORT,k==4?"+ Add more (USB)":"Copy from USB"});'),
           ('if(online){actions.push_back({ALI_CHECK_UPDATES,"Find updates"});actions.push_back({ALI_UPDATE_ALL,"Update all"});}else actions', 'if(mods){actions.push_back({ALI_CHECK_UPDATES,"Find updates"});actions.push_back({ALI_UPDATE_ALL,"Update all"});}if(!mods||!usb)actions'))
    change('ui.h', ('// the online mod service installs into 1.20.1 Fabric only', '// 2.78: every game that can run mods'))
    change('ui.cpp',
           (' if(tab==2)ali_pick_downloadable(u,s); // mods can only go into a 1.20.1 Fabric game\n', ' if(tab==2){u.contentCategory=0;u.worldTarget.clear();ali_pick_downloadable(u,s);} // a game that can run mods\n'),
           (' if(action==2&&u.contentCategory>0&&u.contentCategory<4&&u.tab==8){u.tab=10;u.listKind="content-import";u.rows.clear();ali_request(u,"content.importList",s);return;}\n',
            ' if(action==2){ // more of what this page shows, for this game only\n'
            '  if(u.serviceBusy){u.message="Wait for the current job to finish, or stop it in Downloads";return;}\n'
            '  if(u.tab!=8||u.contentCategory<0||u.contentCategory>3)u.contentCategory=0;\n'
            '  u.profile=true;u.profileAction=action;u.rows.clear();u.row=0;u.offset=u.totalResults=0;u.query.clear();u.worldTarget.clear();u.listFailed=false;\n'
            '  if(u.contentCategory==1){u.tab=10;u.listKind="add-world";ali_request(u,"content.importList",s);return;} // a data pack belongs to one world\n'
            '  u.tab=2;u.listKind="search";lc_search(u,s);return;}\n'),
           ('  if(u.tab==7&&u.accountRequired){u.modal=7;return 0;}', '  if(((u.tab==2&&u.profile)||u.listKind=="add-world")&&!u.serviceBusy&&s.count){u.tab=8;u.listKind="content";u.rows.clear();u.row=u.offset=0;u.query.clear();u.worldTarget.clear();ali_request(u,"content.list",s);return 0;} // back to the list it was opened from\n  if(u.tab==7&&u.accountRequired){u.modal=7;return 0;}'))
    change('catalog_ui.cpp',
           (' // The service installs online mods into 1.20.1 Fabric only, so never offer results that cannot be installed.\n else if(u.tab==2&&!(s.count&&ali_can_download_mods(s.items[u.selected])))', ' // Never offer results that cannot be installed.\n else if(u.tab==2&&!(s.count&&(u.contentCategory||ali_can_download_mods(s.items[u.selected]))))'),
           (' else if(u.tab==2||u.tab==3){const char*cats[]', ' else if(u.tab==2){u.listKind="search";ali_request(u,"add.search",s,"\\"offset\\":"+std::to_string(u.offset));}\n else if(u.tab==3){const char*cats[]'),
           (',\\"type\\":"+q(u.tab==2?"mod":"modpack")+"', ',\\"type\\":"+q("modpack")+"'),
           (' if(u.listKind=="usb-world-target"){', ' if(u.listKind=="add-world"){u.worldTarget=r.id;u.tab=2;u.listKind="search";u.rows.clear();u.offset=0;lc_search(u,s);return;}\n if(u.listKind=="usb-world-target"){'),
           ('{if(!s.count){u.message="Pick a Minecraft 1.20.1 game first";return;}request(u,"mods.installRecommended","\\"instanceId\\":"+selected(u,s)+",\\"projectId\\":"+q(r.id));}', '{if(!s.count){u.message="Pick a game first";return;}ali_request(u,"add.install",s,"\\"projectId\\":"+q(r.id));}'),
           ('u.listKind="details";request(u,"modrinth.details","\\"projectId\\":"+q(r.id));}', 'u.listKind="details";if(u.tab==2)ali_request(u,"add.details",s,"\\"projectId\\":"+q(r.id));else request(u,"modrinth.details","\\"projectId\\":"+q(r.id));}'),
           ('u.listKind="versions";request(u,"modrinth.versions","\\"projectId\\":"+q(u.projectId)+",\\"version\\":"+q(u.tab==2&&s.count?s.items[u.selected].minecraft:"1.20.1"));return;}', 'u.listKind="versions";if(u.tab==2)ali_request(u,"add.versions",s,"\\"projectId\\":"+q(u.projectId));else request(u,"modrinth.versions","\\"projectId\\":"+q(u.projectId)+",\\"version\\":"+q("1.20.1"));return;}'),
           ('  else request(u,"mods.install","\\"instanceId\\":"+selected(u,s)+",\\"versionId\\":"+q(r.id));return;', '  else ali_request(u,"add.install",s,"\\"versionId\\":"+q(r.id));return;'))
    change('services.cpp',
           (' const std::string action=field(lastRequest,"action");std::string said=displayMessage();if(outcome&&said.empty())', ' // "+ Add more" follows the same steps as the modpack search and a mod that is installed.\n const std::string real=field(lastRequest,"action"),action=real=="add.install"?"mods.install":starts(real,"add.")?"modrinth."+real.substr(4):real;std::string said=displayMessage();if(outcome&&said.empty())'),
           ('u.tab=8;u.profile=true;u.listKind="content";u.contentCategory=0;u.detailTab=0;', 'u.tab=8;u.profile=true;u.listKind="content";u.contentCategory=real=="add.install"?std::max(0,std::min(3,atoi(field(lastRequest,"category").c_str()))):0;u.detailTab=0;'),
           (' if(phase=="pack-files")', ' if(phase=="add-file")return "Adding it to the game";\n if(phase=="prepare")return "Getting it ready for the PS4";\n if(phase=="pack-files")'))
    change('ali_draw.inc',
           (' else if(u.tab==2)set("Get Mods",i&&ali_can_download_mods(*i)?"Mods go into: "+name:"");',
            ' else if(k=="add-world")set("Which world?","A data pack goes into one world. Press X on it.");\n'
            ' else if(u.tab==2){static const char*const heads[]={"Add mods","Add data packs","Add texture packs","Add shaders"};const int c=std::max(0,std::min(3,u.contentCategory));const size_t at=u.worldTarget.find(\'/\');\n'
            '  set(heads[c],!i||(!c&&!ali_can_download_mods(*i))?"":c==1&&at!=std::string::npos?"They go into the world "+u.worldTarget.substr(at+1)+" of "+name:"They go into: "+name+(name.find(i->minecraft)==std::string::npos?std::string(" (Minecraft ")+i->minecraft+")":""));}'),
           (' if(u.tab==2&&!(i&&ali_can_download_mods(*i)))return s.count?"Mod downloads only work for Minecraft 1.20.1 games. Make one with New Game, or open your game and use Add files from USB.":"Make a Minecraft 1.20.1 game first, with New Game.";',
            ' if(u.listKind=="add-world"&&!u.listFailed)return "No worlds yet. Play the game once to make one, then come back.";\n'
            ' if(u.tab==2&&!u.contentCategory&&!(i&&ali_can_download_mods(*i)))return s.count?"Your games all play without mods. Make one with mods in New Game.":"Make a game first, with New Game.";'))
    change('ali_draw.inc', ('u.tab==3?"Search modpacks":"Search mods"', 'u.tab==3?"Search modpacks":u.contentCategory==1?"Search data packs":u.contentCategory==2?"Search texture packs":u.contentCategory==3?"Search shaders":"Search mods"'))
    change('plain_text.cpp', ('  {"restricted to 1.20.1"', '  {"neither fabric nor","This mod file could not be read, so it was not added."},\n  {"restricted to 1.20.1"'))
    change('plain_text.cpp',
           ('{"restricted to 1.20.1","Mod downloads only work for Minecraft 1.20.1 games."}', '{"restricted to 1.20.1","This game cannot use this."}'),
           ('"There is no version of this for Minecraft 1.20.1."', '"There is no version of this for this Minecraft version."'))

STAGES = r"""  {const std::string mojang="Installing official Minecraft: ",older="Experimental26.3: ";const bool b=s.rfind(older,0)==0;if(b||s.rfind(mojang,0)==0){ // "download 123 / 456", in bytes
   const std::string rest=s.substr(b?older.size():mojang.size());unsigned long long at=0,all=0;const int n=sscanf(rest.c_str(),"download %llu / %llu",&at,&all);
   return std::string("Getting Minecraft ")+(b?"26.3":"1.20.1")+(n==2&&all>1048576?": "+std::to_string(at/1048576)+" of "+std::to_string((all+1048575)/1048576)+" MB":"...");}}
  if(s.rfind("Installing Minecraft 1.20.1",0)==0)return "Getting Minecraft 1.20.1...";
"""
PROBLEMS = r""" // 2.83: what went wrong and what to do, without the words of a programmer. What comes after the known text stays as a small detail.
 static std::string plainProblem(const std::string&s){
  static const char*const words[][2]={
   {"Secure account connection failed. Certificate validation remains enabled.","AliLauncher could not reach Microsoft. Check that the PS4 is connected to the internet and that its date and time are right. Then try again."},
   {"Minecraft Services did not confirm a Java Edition entitlement.","This Microsoft account does not own Minecraft: Java Edition. Sign in with the account you bought it with."},
   {"The account has no valid Minecraft Java profile.","This account has no Minecraft player name yet. Sign in on minecraft.net, choose a name, then try again."},
   {"The Microsoft account needs an eligible Xbox profile.","This account has no Xbox profile yet. Sign in once on xbox.com to make one, then try again."},
   {"Xbox authorization failed. Check account, age and family permissions.","Xbox did not let this account in. If it is a child account, a parent has to allow online play on account.microsoft.com/family."},
   {"The sign-in code expired. Start sign-in again.","The code ran out. Choose Try again to get a new one."},
   {"Microsoft sign-in was declined.","The sign-in was refused on the Microsoft page. Choose Try again and say yes there."},
   {"Sign-in cancelled. No licensed game was started.","You stopped the sign-in. Choose Try again when you are ready."},
   {"The account session expired before game launch. Sign in again.","Your login ran out. Choose Try again to sign in."},
   {"The encrypted account vault could not be unlocked or verified. No stored session was used.","The saved login could not be opened. Choose Try again and sign in with your phone."},
   {"The Microsoft application registration or Minecraft API access was rejected. No ownership has been verified.","Microsoft did not accept AliLauncher right now. This is not your fault. Try again later, or look for a new version of AliLauncher."},
   {"Configure a Microsoft public-client registration in Account. Licensed play also requires Minecraft API access.","This copy of AliLauncher cannot sign in. Download it again from its releases page on GitHub."},
   {"Xbox account identity did not match its authorization response.","Microsoft sent an answer that does not fit. Try again in a minute."},
   {"The account service returned an invalid or unsuccessful response.","Microsoft or Minecraft had a problem. Try again in a minute."},
   {"Secure account storage or handoff is unavailable. No game was launched.","The login could not be saved on this PS4. Close AliLauncher, open it again and sign in."},
   {"Encrypted account storage is unavailable. Select memory-only sign-in explicitly.","The login could not be saved on this PS4. Close AliLauncher, open it again and sign in."},
   {"Minecraft installation is incomplete. Account verified; cached downloads and saves are kept.","You are signed in, but Minecraft could not be downloaded completely. Check the internet and the free space of the PS4, then try again. What is here already is kept."}};
  for(const auto&w:words){const size_t at=s.find(w[0]);if(at==std::string::npos)continue;std::string rest=s.substr(at+strlen(w[0]));const size_t text=rest.find_first_not_of(" ;:.");return std::string(w[1])+(text==std::string::npos?"":" (Details: "+rest.substr(text)+")");}
  return s;
 }
 static std::string plainChoice(const std::string&s){
  static const char*const words[][2]={{"MICROSOFT SIGN-IN REQUIRED","You are not signed in yet"},{"OFFICIAL MINECRAFT INSTALLATION","Minecraft is not complete yet"},{"Retry sign-in","Try again"},{"Retry / repair installation","Try again"},{"Account settings","Not now"},{"Quit launcher","Close AliLauncher"}};
  for(const auto&w:words)if(s==w[0])return w[1];
  return s;
 }
 static std::vector<std::string> lines(const std::string&s,size_t most){ // whole words
  std::vector<std::string>out;std::string line,word;
  for(size_t n=0;n<=s.size();n++){if(n<s.size()&&s[n]!=' '){word+=s[n];continue;}
   while(word.size()>most){if(!line.empty()){out.push_back(line);line.clear();}out.push_back(word.substr(0,most));word.erase(0,most);}
   if(!line.empty()&&line.size()+1+word.size()>most){out.push_back(line);line.clear();}
   if(!word.empty())line+=(line.empty()?"":" ")+word;word.clear();}
  if(!line.empty())out.push_back(line);return out;
 }
"""
FILES_HERE = r"""// 2.83: is the Minecraft of this game on the PS4? Also "yes" when this AliLauncher cannot download it: then PLAY says why.
int lc_files_here(const LcInstance*i){
 char v[40];if(!ident(i->id))return 1;
 if(lc_generic17_marker(i->id,v,sizeof(v))!=ENOENT)return !lc_generic17_listed(i->minecraft,nullptr,nullptr)||lc_generic17_installed(i->minecraft);
 if(lc_game25_marker(i->id,v,sizeof(v))!=ENOENT)return !lc_game25_allowed(i->minecraft)||plain(std::string(game25Versions)+"/"+i->minecraft+"/game25-receipt.ini",false);
 if(!strcmp(i->minecraft,"26.3"))return plain("/data/ps4java/port263/content/installed.json",false);
 if(!strcmp(i->minecraft,"1.20.1"))return plain("/data/ps4java/launcher/v1/shared/1.20.1/installed.json",false)&&plain("/data/ps4java/launcher/v1/shared/1.20.1/launch.properties",false);
 return 1; // 1.8.9 gets its own files when it starts
}
// What the screens need to know about a game, read once per reload.
"""
GET_FILES = r"""void ali_get_files(LcUi&u,const LcStore&s){ // the Minecraft of the selected game, the first time it is needed
 if(u.serviceBusy){u.message="Something is still running. Wait for it, or stop it in Downloads.";return;}
 const std::string version=s.items[u.selected].minecraft;lc_navigate(u,s,4);ali_request(u,"game.install",s,"\"version\":"+quote(version)+",\"play\":1");
 u.serviceTitle="Getting Minecraft "+version;u.serviceMessage="Looking what is needed...";u.message="Only needed once for each version. Leave the PS4 on. You can stop and go on later.";
}
// A game that was never played gets its mods (Sodium, the controller mod, Iris and the shaders) before its first start, not after it.
// Asked once per game while AliLauncher runs: without internet, or when it fails, PLAY starts the game with the mods of the package.
bool ali_mods_first(LcUi&u,const LcStore&s){
 static std::vector<std::string> asked;const LcInstance&i=s.items[u.selected];
 if(u.serviceBusy||i.lastPlayed||!ali_auto_mods(i))return false;
 const std::string id=i.id;for(const std::string&a:asked)if(a==id)return false;
 FILE*f=fopen((std::string(s.root)+"/instances/"+id+"/auto-mods.ini").c_str(),"rb");if(f){fclose(f);return false;}
 asked.push_back(id);ali_request(u,"mods.auto",s,"\"quiet\":false");
 u.serviceTitle="Getting Sodium, the controller mod and shaders";u.serviceMessage="Looking for mods that fit...";u.message="Only once, before the first start of a new game.";return true;
}
"""


def first_time(tree, change):
    """2.83: a PS4 that never had AliLauncher. The sign-in starts, its problems are explained, the first page after it is New Game, and
    Minecraft is downloaded for the game somebody made, not three versions before the first page."""
    change('services.cpp',
           # The folder of the fault report did not exist on a new PS4, and without that file nothing started.
           ('int lc_services_startup(const char*root){\n', 'int lc_services_startup(const char*root){\n mkdir("/data/ps4java",0700);mkdir("/data/ps4java/gpu-probe",0700);\n'),
           (' if(!c)c=ps4java_runtime_load();', ' if(faultFd<0)c=0; // only the crash report is missing then: never a reason not to sign in\n if(!c)c=ps4java_runtime_load();'),
           (' if(action=="game.install"&&!outcome){ // the files', ' if(action=="game.install"&&!outcome&&field(lastRequest,"play")=="1"){ // PLAY waits on the page of the game\n  u.serviceMessage.clear();u.message="Minecraft is here now. Open your game and press X on PLAY.";if(u.tab==4&&!u.modal)u.openGame=field(lastRequest,"instanceId");return true;}\n if(action=="game.install"&&!outcome){ // the files'))
    change('store271.inc', ('// What the screens need to know about a game, read once per reload.\n', FILES_HERE))
    change('store.h', ('int lc_legacy189_ready(int forge=0);', 'int lc_legacy189_ready(int forge=0);\nint lc_files_here(const LcInstance*); // 0: its Minecraft must be downloaded first'))
    change('ui.h', ('int ali_menu_tab(const LcUi&', 'void ali_get_files(LcUi&,const LcStore&);\nbool ali_mods_first(LcUi&,const LcStore&);\nint ali_menu_tab(const LcUi&'))
    change('ali_actions.cpp', ('void ali_usb_list(LcUi&u,const LcStore&s,const std::string&path){\n', GET_FILES + 'void ali_usb_list(LcUi&u,const LcStore&s,const std::string&path){\n'))
    change('ui.cpp', ('then press Play. See Downloads.";return 0;}\n', 'then press Play. See Downloads.";return 0;}\n  if(!lc_files_here(&s.items[u.selected])){ali_get_files(u,s);return 0;}\n  if(ali_mods_first(u,s))return 0;\n'))
    change('platform.cpp',
           ('?"You are not signed in yet (error "+std::to_string(account)+"). Press X to try again.":"The launcher could not start its sign-in (error "+std::to_string(account)+"). Restart AliLauncher.";}',
            '?"You are not signed in yet. Press X to sign in with your phone.":"The sign-in could not start (error "+std::to_string(account)+"). Close AliLauncher and open it again.";}\n'
            ' else if(!store.count){const std::string said=ui.message;lc_navigate(ui,store,1);ui.message=said.empty()?"You are signed in. Pick a Minecraft to play. The first one is the best choice.":said;}'),
           ('  if(!copying&&!ui.accountRequired&&!lc_services_account_ready()){action=4;',
            '  if(made){made=false;if(store.count&&ui.request.empty()&&!ui.serviceBusy&&!lc_files_here(&store.items[ui.selected]))ali_get_files(ui,store);} // its Minecraft, once\n  if(!copying&&!ui.accountRequired&&!lc_services_account_ready()){action=4;'),
           ('  if(copying&&copyDone.load(std::memory_order_acquire)){', '  bool made=copying&&copyDone.load(std::memory_order_acquire)&&!copyCode&&createKind>=0;\n  if(copying&&copyDone.load(std::memory_order_acquire)){'))
    p = tree / 'auth/native_ui.cpp'; t = p.read_text(encoding='utf8')
    for a, b in (('#include <string>\n', '#include <string>\n#include <vector>\n'),
                 ('  if(s.rfind("Experimental26.3: ",0)==0)return "Getting Minecraft 26.3: "+s.substr(18);\n', STAGES),
                 (' int draw(){\n', PROBLEMS + ' int draw(){\n'),
                 ('   for(size_t n=0;n<detail.size();n+=90)text(p,65,218+int(n/90)*29,detail.substr(n,90),0,0xff96a7bd);\n',
                  '   {const auto all=lines(detail,104);for(size_t n=0;n<all.size()&&n<5;n++)text(p,65,212+int(n)*31,all[n],0,0xffedf3fb);}\n'),
                 (' screen.mode=1;screen.selection=', ' screen.title=AuthScreen::plainChoice(screen.title);screen.detail=AuthScreen::plainProblem(screen.detail);for(auto&option:screen.options)option=AuthScreen::plainChoice(option);\n screen.mode=1;screen.selection=')):
        t = once(t, a, b)
    p.write_text(t, encoding='utf8')
