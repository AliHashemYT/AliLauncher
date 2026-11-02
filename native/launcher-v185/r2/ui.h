#pragma once
#include "store.h"
#include <stdint.h>
#include <string>
enum { LC_UP=16,LC_RIGHT=32,LC_DOWN=64,LC_LEFT=128,LC_L1=1024,LC_R1=2048,LC_TRIANGLE=4096,LC_CIRCLE=8192,LC_CROSS=16384,LC_SQUARE=32768,LC_OPTIONS=8 };
struct LcUi {
 int tab=0,selected=0,focus=0,modal=0,key=0,setting=0,createKind=0;
 bool safe=false,confirmDelete=false,shift=false;
 std::string edit,message;
 uint64_t copiedBytes=0,copiedFiles=0;
};
void lc_draw(uint32_t*,const unsigned char*,LcUi&,const LcStore&,bool connected,bool busy);
// 1 play,2 exit,3 clone. Other edits/creates run through the store.
int lc_input(LcUi&,LcStore&,uint32_t,LcInstance*);
