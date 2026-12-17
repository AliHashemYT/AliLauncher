// AliLauncher - created and maintained by AliHashemYT. The rules of screen_guard.h on the PC.
#include "screen_guard.h"
static int checks,bad;
#define CHECK(x) do{checks++;if(!(x)){bad++;printf("FAILED %d %s\n",__LINE__,#x);}}while(0)
int main(int c,char** v){
 char p[300];snprintf(p,sizeof(p),"%s/guard.ini",c>1?v[1]:".");remove(p);AliScreenGuard s;
 CHECK(!ali_guard_begin(s,p,"a"));ali_guard_write(s,"shown");CHECK(!ali_guard_begin(s,p,"a"));ali_guard_write(s,"clean");CHECK(!ali_guard_begin(s,p,"a"));
 CHECK(ali_guard_begin(s,p,"a"));ali_guard_write(s,"shown");CHECK(!ali_guard_begin(s,p,"a")); // one failure: small once, then one more try
 CHECK(s.fails==1);ali_guard_write(s,"shown");CHECK(!ali_guard_begin(s,p,"a"));CHECK(s.fails==0); // the retry was good: all forgotten
 CHECK(ali_guard_begin(s,p,"a"));CHECK(ali_guard_begin(s,p,"a"));ali_guard_write(s,"clean");CHECK(!ali_guard_begin(s,p,"a")); // the small one may fail too
 for(int i=0;i<5;i++){CHECK(ali_guard_begin(s,p,"a"));ali_guard_write(s,"clean");} // the retry failed: small from now on
 CHECK(!ali_guard_begin(s,p,"b"));CHECK(s.fails==0); // another build starts new
 printf("SCREEN_GUARD %d checks %d bad\n",checks,bad);
 return bad!=0;
}
