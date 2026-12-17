/* AliLauncher - created and maintained by AliHashemYT. 2.81: the size every game draws in. 1920x1080, unless the file
 * /data/ps4java/alilauncher-screen.ini says 1280x720 or 1600x900. With shaders on (Iris) 1280x720: BSL filled the memory of a PS4 in 1920x1080. */
#ifndef ALI_SCREEN_H
#define ALI_SCREEN_H
#include <stdio.h>
#include <string.h>
#ifndef ALI_SCREEN_FILE
#define ALI_SCREEN_FILE "/data/ps4java/alilauncher-screen.ini"
#endif
static int ali_screen_known(const char* t){return !strncmp(t,"1920x1080",9)?3:!strncmp(t,"1600x900",8)?2:!strncmp(t,"1280x720",8)?1:0;}
/* True when config/iris.properties of the game says enableShaders=true. */
static int ali_screen_shaders(const char* game){
 char path[600],line[300];int n=game?snprintf(path,sizeof(path),"%s/config/iris.properties",game):-1,on=0;if(n<=0||(size_t)n>=sizeof(path))return 0;
 FILE* f=fopen(path,"rb");if(!f)return 0;while(fgets(line,sizeof(line),f))if(!strncmp(line,"enableShaders=",14))on=!strncmp(line+14,"true",4);
 fclose(f);return on;
}
static const char* ali_screen_mode(const char* game){
 static const char*const modes[]={0,"1280x720","1600x900","1920x1080"};char text[32]={0};int known=0;FILE* f=fopen(ALI_SCREEN_FILE,"rb");
 if(f){if(fgets(text,sizeof(text),f))known=ali_screen_known(text);fclose(f);}
 return modes[known?known:ali_screen_shaders(game)?1:3];
}
#endif
