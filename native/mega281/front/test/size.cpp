// AliLauncher - created and maintained by AliHashemYT. The screen size switch on the PC, and that the games read what it writes.
#define ALI_GAME_SIZE_FILE "size-test.ini"
#define ALI_SCREEN_FILE "size-test.ini"
#include "../ali_game_size.h"
#include "../../native/ali_screen.h"
static int bad,checks;
#define CHECK(x) do{checks++;if(!(x)){bad++;printf("FAILED %d %s\n",__LINE__,#x);}}while(0)
int main(){
 remove(ALI_GAME_SIZE_FILE);CHECK(ali_game_size()==0);CHECK(!strcmp(ali_screen_mode(0),"1920x1080"));
 const char*want[]={"1920x1080","1600x900","1280x720","1920x1080"};
 for(int round=0;round<3;round++)for(int n=0;n<4;n++){CHECK(ali_game_size_next());CHECK(ali_game_size()==((n+1)&3));CHECK(!strcmp(ali_screen_mode(0),want[n]));}
 FILE*f=fopen(ALI_GAME_SIZE_FILE,"rb");CHECK(!f);printf("SIZE_SWITCH %d checks %d bad\n",checks,bad);return bad!=0;
}
