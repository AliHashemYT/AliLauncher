// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.70: the DualShock, keyboard and pointer all act on the same visible controls.
#pragma once
#include "input.h"
#include "ui.h"

namespace orbiscraft {
enum LegacyRegion {Sidebar=1,InstanceCard,InstancePlay,CreateTemplate,SettingRow,
                   NameField,OnscreenKey,NameAccept,NameErase,DeleteAccept,
                   ModalCancel,SearchField,InstanceScroller,ContextChoice};
class LegacyBridge {
 UiInput uiInput_;
 Actions actions_;
 TextEdit editor_,search_;
 int editingModal_=0;
 bool draggingText_=false;
 std::string synchronized_;
 void sync(LcUi&);
 void settle(LcUi&,const LcStore&);               // the focus always sits on something visible
 void focus(LcUi&,const LcStore&,int id,int value,bool byUser=true);
 void move(uint32_t direction,LcUi&,LcStore&);
 int dispatch(const Action&,LcUi&,LcStore&,LcInstance*);
 void registerRegions(const LcUi&,const LcStore&);
public:
 // DualShock buttons (LC_* bits, only the newly pressed ones). Returns the same codes as lc_input.
 int pad(uint32_t pressed,LcUi&,LcStore&,LcInstance*);
 void regions(const LcUi&,const LcStore&);
 int input(const Events&,LcUi&,LcStore&,LcInstance*,bool busy=false);
 void draw(uint32_t*,const unsigned char*font,LcUi&,const LcStore&,bool connected,bool busy,
           bool showCursor=true);
 void gamepadUsed(LcUi&);
 UiInput&model(){return uiInput_;}
 const std::string&search()const{return search_.value();}
};
}
