// AliLauncher by AliHashemYT. 2.79 on the PC: when the new compiler is used, and when not. usage: c2_state_test <folder>
#include "c2_state.h"
#include <string>
static int checks=0;
#define CHECK(x) do{checks++;if(!(x)){printf("line %d: %s\n",__LINE__,#x);return 1;}}while(0)
static void put(const std::string&p,const char*t){FILE*f=fopen(p.c_str(),"wb");fputs(t,f);fclose(f);}
int main(int,char**a){
 const std::string d=a[1],ini=d+"/c2.ini",e=d+"/error.log";remove(ini.c_str());remove(e.c_str());AliC2State s;auto go=[&](const char*b="b1"){return ali_c2_begin(s,ini.c_str(),b,e.c_str());};
 auto end=[&](const char*w){ali_c2_write(s,e.c_str(),w);};
 CHECK(go());end("clean");CHECK(go()&&s.strikes==0);end("shown");CHECK(go()&&s.strikes==0); // closed with the PS button
 CHECK(go()&&s.strikes==1);CHECK(!go()&&s.strikes==2); // twice without a picture
 end("clean");CHECK(go()&&s.strikes==1);end("shown");CHECK(go()&&s.strikes==1);end("clean");CHECK(go()&&s.strikes==0);end("shown");
 put(e,"# SIGSEGV\nCurrent thread: JavaThread \"C2 CompilerThread0\"");CHECK(!go()&&s.strikes==2);CHECK(!go());remove(e.c_str());end("shown");CHECK(go()&&s.strikes==1);end("shown");
 put(e,"# SIGSEGV\nCurrent thread: JavaThread \"main\"");CHECK(!go());CHECK(go("b2")&&s.strikes==0);end("shown");CHECK(go("b2")&&s.strikes==1);put(e,"");end("shown");CHECK(go("b2")&&s.strikes==1);
 put(ini,"garbage\n=\nstrikes=-4\nbuild=b2\nstate=clean");CHECK(go("b2")&&s.strikes==0);printf("C2_STATE_PASSED %d\n",checks);return 0;
}
