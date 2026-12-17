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


def edit(tree, version='2.82'):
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
           (' if(once(state.done,"versions")){', ' if(state.notices&&once(state.done,"shaders")){out=head+"\\"mods.auto.shaders\\",\\"quiet\\":true}";return true;} // 2.82: shaders for the games that were here before\n if(once(state.done,"versions")){'))
    change('services.cpp', ('// True when games or versions changed. Never a message', NOTICE + '// True when games or versions changed. Only a crash or a new version opens a dialog. Never a message'),
           (' }else changed=!outcome;\n', ' }else if(action=="crash.check"||action=="app.update"){LcUi found;if(!outcome&&readDisplay(found))ali_notice(u,found);}\n else changed=!outcome;\n'),
           (' if(autoJob){ // the game itself', ' if(action=="crash.check"||action=="app.update"){LcUi found;u.message=said;if(!outcome&&readDisplay(found)&&ali_notice(u,found)&&u.modal==17)u.message.clear();return true;}\n if(autoJob){ // the game itself'))
    change('platform.cpp', (' AliQuiet background;', ' AliQuiet background;background.notices=true;'))
    add_more(change)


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
           (' if(phase=="pack-files")', ' if(phase=="add-file")return "Adding it to the game";\n if(phase=="pack-files")'))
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
