// AliLauncher by AliHashemYT. Native policy reference, no supplied PS4 pass.
#include "gamepad_policy.h"
#include <stdio.h>
#include <stdlib.h>
using namespace ali263pad;
static int checks;
static void check(bool b){++checks;if(!b){fprintf(stderr,"INPUT_REFERENCE_FAILED %d\n",checks);exit(2);}}
static bool contains(const Events&e,Kind k,int code,bool down){for(unsigned i=0;i<e.count;i++)if(e.rows[i].kind==k&&e.rows[i].code==code&&e.rows[i].down==down)return true;return false;}
int main(){
    Policy p;State s={true,0,128,128,128,128,0,0};Events e;p.sample(s,true,.008f,e);check(e.count==0);
    s.r2=255;e={};p.sample(s,true,.008f,e);check(contains(e,Mouse,1,true));e={};p.sample(s,true,.008f,e);check(e.count==0);
    s.r2=0;e={};p.sample(s,true,.008f,e);check(contains(e,Mouse,1,false));
    s.ly=0;s.buttons=Cross;e={};p.sample(s,true,.008f,e);check(contains(e,Key,26,true)&&contains(e,Key,44,true));
    s.connected=false;e={};p.sample(s,true,.008f,e);check(contains(e,Key,26,false)&&contains(e,Key,44,false));
    s.connected=true;s.r2=255;e={};p.sample(s,true,.008f,e);check(e.count==0);
    s={true,0,128,128,128,128,0,0};e={};p.sample(s,true,.008f,e);check(e.count==0);
    s.r2=255;e={};p.sample(s,true,.008f,e);check(contains(e,Mouse,1,true));e={};p.sample(s,false,.008f,e);check(contains(e,Mouse,1,false));
    e={};p.sample(s,false,.008f,e);check(e.count==0);s.r2=0;e={};p.sample(s,false,.008f,e);
    s.buttons=Down;e={};p.sample(s,false,.008f,e);check(contains(e,Key,81,true));s.buttons=Down|Cross;e={};p.sample(s,false,.008f,e);check(contains(e,Key,40,true));
    s.buttons=0;e={};p.sample(s,false,.008f,e);check(contains(e,Key,40,false)&&contains(e,Key,81,false));
    s.lx=255;e={};p.sample(s,false,10.0f,e);check(e.count==1&&e.rows[0].kind==Motion&&e.rows[0].x<=48.01f);
    s.buttons=Cross;e={};p.sample(s,false,.008f,e);check(contains(e,Mouse,1,true));
    s={true,0,128,128,128,128,0,0};e={};p.sample(s,true,.008f,e);check(contains(e,Mouse,1,false));
    e={};for(int i=0;i<1000;i++)p.sample(s,true,.008f,e);check(e.count==0);
    printf("VANILLA_INPUT_REFERENCE_PASSED checks=%d hostOnly=true\n",checks);return 0;
}
