#pragma once
#include "input.h"
#include "ui.h"

namespace orbiscraft {
// Stable IDs are public so the next launcher pages can reuse or extend the model.
enum LegacyRegion {Sidebar=1,InstanceCard,InstancePlay,CreateTemplate,SettingRow,
                   NameField,OnscreenKey,NameAccept,NameErase,DeleteAccept,
                   ModalCancel,SearchField,InstanceScroller,ContextChoice};
class LegacyBridge {
 UiInput uiInput_;
 Actions actions_;
 TextEdit editor_,search_;
 int editingModal_=0,context_=-1;
 int regionModal_=-1;
 bool draggingText_=false;
 float contextX_=0,contextY_=0;
 std::string synchronized_;
 void sync(LcUi&);
 int dispatch(const Action&,LcUi&,LcStore&,LcInstance*);
 void registerRegions(const LcUi&,const LcStore&);
public:
 // Call before handling input (after any DS4-driven modal/page changes).
 // This recreates exactly the visible r4 hit regions. New pages can register their own.
 void regions(const LcUi&,const LcStore&);
 int input(const Events&,LcUi&,LcStore&,LcInstance*,bool busy=false);
 void draw(uint32_t*,const unsigned char*font,LcUi&,const LcStore&,bool connected,bool busy,
           bool showCursor=true);
 void gamepadUsed(const LcUi&);
 UiInput&model(){return uiInput_;}
 const std::string&search()const{return search_.value();}
};
}
