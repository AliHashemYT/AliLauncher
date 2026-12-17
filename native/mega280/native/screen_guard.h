/* AliLauncher - created and maintained by AliHashemYT. 2.80, 26.x only: a way back from 1920x1080. When a start of this build in the normal size
 * ended before 900 pictures were shown, the next one draws in 1280x720. After a good start in 1280x720 the normal size gets one more try; if that
 * fails too, this build stays in 1280x720. A size the player wrote into alilauncher-screen.ini is never changed. */
#ifndef ALI_SCREEN_GUARD_H
#define ALI_SCREEN_GUARD_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct AliScreenGuard{char path[200]={},build[160]={};int fails=0,small=0;};
static void ali_guard_write(const AliScreenGuard& s,const char* state){
 char next[220];snprintf(next,sizeof(next),"%s.new",s.path);FILE* f=fopen(next,"wb");if(!f)return;
 const bool good=fprintf(f,"build=%s\nsize=%s\nstate=%s\nfails=%d\n",s.build,s.small?"small":"normal",state,s.fails)>0;
 if(!fclose(f)&&good){remove(s.path);rename(next,s.path);}
}
/* True: draw this start in 1280x720. */
static bool ali_guard_begin(AliScreenGuard& s,const char* path,const char* build){
 snprintf(s.path,sizeof(s.path),"%s",path);snprintf(s.build,sizeof(s.build),"%s",build);s.fails=s.small=0;
 char line[300],state[16]={};bool same=false,small=false;int fails=0;
 if(FILE* f=fopen(path,"rb")){
  while(fgets(line,sizeof(line),f)){line[strcspn(line,"\r\n")]=0;char* v=strchr(line,'=');if(!v)continue;*v++=0;
   if(!strcmp(line,"build"))same=!strcmp(v,s.build);else if(!strcmp(line,"size"))small=!strcmp(v,"small");
   else if(!strcmp(line,"state"))snprintf(state,sizeof(state),"%s",v);else if(!strcmp(line,"fails"))fails=atoi(v)<0?0:atoi(v);}
  fclose(f);
 }
 if(same){
  const bool bad=!strcmp(state,"started");
  if(small){s.fails=fails;s.small=bad||fails>=2;}
  else if(bad){s.fails=fails>8?9:fails+1;s.small=1;}
 }
 ali_guard_write(s,"started");return s.small;
}
#endif
