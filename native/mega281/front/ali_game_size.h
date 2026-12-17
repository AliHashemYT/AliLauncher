// AliLauncher - created and maintained by AliHashemYT. 2.81: the size games draw in, chosen in Settings. native/ali_screen.h of the games reads the file.
#pragma once
#include <stdio.h>
#include <string.h>
#ifndef ALI_GAME_SIZE_FILE
#define ALI_GAME_SIZE_FILE "/data/ps4java/alilauncher-screen.ini"
#endif
inline const char*ali_game_size_text(int n){static const char*const t[]={"","1920x1080","1600x900","1280x720"};return t[n&3];}
inline const char*ali_game_size_label(int n){static const char*const t[]={"Now: Automatic (1080p, with shaders 720p)","Now: 1080p","Now: 900p","Now: 720p"};return t[n&3];}
// Read once; 0 is automatic: no file.
inline int&ali_game_size(){
 static int now=-1;if(now>=0)return now;now=0;char t[32]={};FILE*f=fopen(ALI_GAME_SIZE_FILE,"rb");if(!f)return now;
 if(fgets(t,sizeof(t),f))for(int n=1;n<4;n++)if(!strncmp(t,ali_game_size_text(n),strlen(ali_game_size_text(n))))now=n;
 fclose(f);return now;
}
// Automatic, 1080p, 900p, 720p and round again. False: it could not be written, nothing changed.
inline bool ali_game_size_next(){
 const int next=(ali_game_size()+1)&3;
 if(!next){if(remove(ALI_GAME_SIZE_FILE))return false;ali_game_size()=0;return true;}
 FILE*f=fopen(ALI_GAME_SIZE_FILE,"wb");if(!f)return false;const bool good=fprintf(f,"%s\n",ali_game_size_text(next))>0;
 if(fclose(f)||!good)return false;ali_game_size()=next;return true;
}
