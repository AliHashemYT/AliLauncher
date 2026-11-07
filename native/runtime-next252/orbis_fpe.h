// AliLauncher — created and maintained by AliHashemYT.
// FW11 console evidence: native BSD integer divide signal code is 2, whereas
// the bundled musl header names 1 FPE_INTDIV and 2 FPE_INTOVF.
#pragma once
#include <stddef.h>
static bool ali252_implicit_idiv(int code,const unsigned char*pc,size_t readable){
 if(code!=2||!pc||readable<2)return false;
 size_t at=0;
 // AMD64 REX is emitted for long/register operands. Java signed integer
 // division is F7 /7. Never turn an unrelated arithmetic trap into Java /0.
 if((pc[0]&0xf0)==0x40){at=1;if(readable<3)return false;}
 return pc[at]==0xf7&&((pc[at+1]>>3)&7)==7;
}
