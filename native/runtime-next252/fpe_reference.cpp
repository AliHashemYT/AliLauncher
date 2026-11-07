// AliLauncher — created and maintained by AliHashemYT. Actual production guard.
#include "orbis_fpe.h"
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
static unsigned checks;static void check(bool b){++checks;if(!b)exit(1);}
int main(){
 unsigned char actual[]={0xf7,0xf9},rex[]={0x48,0xf7,0xf9},notdiv[]={0x90,0x90},unsigneddiv[]={0xf7,0xf1};
 check(!ali252_implicit_idiv(1,actual,2)); // old musl-based route misses PS4
 check(ali252_implicit_idiv(2,actual,2));check(ali252_implicit_idiv(2,rex,3));
 for(int n=-1;n<12;n++)if(n!=2)check(!ali252_implicit_idiv(n,actual,2));
 check(!ali252_implicit_idiv(2,nullptr,2));check(!ali252_implicit_idiv(2,actual,1));check(!ali252_implicit_idiv(2,rex,2));check(!ali252_implicit_idiv(2,notdiv,2));check(!ali252_implicit_idiv(2,unsigneddiv,2));
 for(unsigned rex=0x40;rex<=0x4f;rex++)for(unsigned modrm=0;modrm<256;modrm++){unsigned char op[]={(unsigned char)rex,0xf7,(unsigned char)modrm};check(ali252_implicit_idiv(2,op,3)==(((modrm>>3)&7)==7));}
 printf("{\"checks\":%u,\"status\":\"production_Orbis_divide_guard_passed_on_host_not_PS4\"}\n",checks);
}
