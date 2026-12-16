"""AliLauncher - created and maintained by AliHashemYT. 2.74: what changes in the finished 2.71 launcher sources: the dialog with
a QR code (crash report, new version), two rows in Settings and the two quiet jobs."""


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


def edit(tree, version='2.74'):
    core = tree / 'core'

    def change(name, *pairs):
        p = core / name
        t = p.read_text(encoding='utf8')
        for a, b in pairs:
            t = once(t, a, b)
        p.write_text(t, encoding='utf8')
    change('ui.h', (' std::string infoTitle,infoText;     // dialog 16\n', ' std::string infoTitle,infoText;     // dialogs 16 and 17\n std::string infoQr;                 // the link in the code of dialog 17\n'),
           ('struct AliQuiet {std::vector<std::string> done,wanted;std::string newest;};', 'struct AliQuiet {std::vector<std::string> done,wanted;std::string newest;bool notices=false;};'))
    change('ui_layout.h', ('ALI_BACKUPS=1190};', 'ALI_BACKUPS=1190,ALI_CRASH,ALI_UPDATE};'))
    change('ui_layout.cpp', ('  if(u.modal==14){', '  if(u.modal==17){add(LC_ACCEPT,0,{321,540,420,65},"OK");return v;}\n  if(u.modal==14){'),
           ('return Rect{ALI_X,112.f+k*54,ALI_W,48};}; // seven rows above the QR code', 'return Rect{ALI_X,108.f+k*43,ALI_W,39};}; // nine rows above the QR code'),
           ('   add(ALI_RUNTIME_CATALOG,0,line(n++),', f'   add(ALI_UPDATE,0,line(n++),"Look for a new version","You have version {version}");\n'
            '   add(ALI_CRASH,0,line(n++),"Report the last crash","Makes a code to scan with your phone");\n   add(ALI_RUNTIME_CATALOG,0,line(n++),'))
    change('ui.cpp', ('  if(u.modal==16){if(b&LC_CROSS)u.modal=0;return 0;}', '  if(u.modal==16||u.modal==17){if(b&LC_CROSS)u.modal=0;return 0;}'))
    change('ali_actions.cpp', (' case ALI_VIEW:u.listView', ' case ALI_CRASH:case ALI_UPDATE:if(u.serviceBusy){u.message="Wait for the current job to finish first";return 0;}\n'
           '  u.requestAction=id==ALI_CRASH?"crash.check":"app.update";u.request="{\\"schema\\":1,\\"action\\":\\""+u.requestAction+"\\"}";u.message=id==ALI_CRASH?"Looking for the last crash...":"Looking on GitHub...";return 0;\n case ALI_VIEW:u.listView'))
    change('ali_draw.inc', ('static const char*ali_modal_title(', QR + 'static const char*ali_modal_title('), (' case 16:return u.infoTitle.c_str();', ' case 16:case 17:return u.infoTitle.c_str();'),
           (' if(u.modal==16)ali_wrap(321,232,880,5,u.infoText,1,WHITE,42);', ' if(u.modal==16)ali_wrap(321,232,880,5,u.infoText,1,WHITE,42);\n if(u.modal==17){ali_wrap(321,232,480,7,u.infoText,1,WHITE,42);ali_qr(u.infoQr,826,222,380);}'),
           ('if(u.modal==16)return {{0,"OK"}};', 'if(u.modal==16||u.modal==17)return {{0,"OK"}};'), ('"Version 2.71"', f'"Version {version}"'),
           ('ali_asset("creator-qr.png"),ALI_X,500,112,112)', 'ali_asset("creator-qr.png"),ALI_X,506,112,112)'))
    p = core / 'ui.cpp'
    t = p.read_text(encoding='utf8')
    p.write_text('#include "../auth/qrcodegen/qrcodegen.h"\n' + t, encoding='utf8')
    change('catalog_ui.cpp', (' for(int n=0;n<s.count;n++)if(s.items[n].route==25&&!s.items[n].ready', QUIET + ' for(int n=0;n<s.count;n++)if(s.items[n].route==25&&!s.items[n].ready'))
    change('services.cpp', ('// True when games or versions changed. Never a message', NOTICE + '// True when games or versions changed. Only a crash or a new version opens a dialog. Never a message'),
           (' }else changed=!outcome;\n', ' }else if(action=="crash.check"||action=="app.update"){LcUi found;if(!outcome&&readDisplay(found))ali_notice(u,found);}\n else changed=!outcome;\n'),
           (' if(autoJob){ // the game itself', ' if(action=="crash.check"||action=="app.update"){LcUi found;u.message=said;if(!outcome&&readDisplay(found)&&ali_notice(u,found)&&u.modal==17)u.message.clear();return true;}\n if(autoJob){ // the game itself'))
    change('platform.cpp', (' AliQuiet background;', ' AliQuiet background;background.notices=true;'))
