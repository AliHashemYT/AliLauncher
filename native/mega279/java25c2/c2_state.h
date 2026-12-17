/* AliLauncher - created and maintained by AliHashemYT. 2.79: Java's optimizing compiler (C2) is on for 26.x, with a way back. When the last start with
 * it ended in a crash of Java itself, or never got to a picture, that is a strike; a crash inside a compiler thread counts twice. With two strikes the
 * next start uses the old compiler only. A good start with the old one gives the new one another try. One small text file holds all of that. */
#ifndef ALI_C2_STATE_H
#define ALI_C2_STATE_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct AliC2State{char path[300]={},build[160]={};int strikes=0,old=0;};
static void ali_c2_write(const AliC2State& s,const char* error,const char* state){
 char next[320];snprintf(next,sizeof(next),"%s.new",s.path);FILE* f=fopen(next,"wb");if(!f)return;
 const bool good=fprintf(f,"build=%s\nerror=%s\nmode=%s\nstate=%s\nstrikes=%d\n",s.build,error,s.old?"old":"new",state,s.strikes)>0;
 if(!fclose(f)&&good){remove(s.path);rename(next,s.path);}
}
/* 0: no crash file or an empty one, 1: a crash, 2: in a thread of the compiler. */
static int ali_c2_crash(const char* path){
 FILE* f=*path?fopen(path,"rb"):nullptr;if(!f)return 0;static char text[16385];const size_t n=fread(text,1,sizeof(text)-1,f);fclose(f);text[n]=0;
 return !n?0:strstr(text,"C2 CompilerThread")?2:1;
}
/* True: start with the new compiler. error: the crash file this start would write. */
static bool ali_c2_begin(AliC2State& s,const char* path,const char* build,const char* error){
 snprintf(s.path,sizeof(s.path),"%s",path);snprintf(s.build,sizeof(s.build),"%s",build);s.strikes=s.old=0;
 char line[400],last[300]={},state[16]={};bool same=false,old=false;int strikes=0;
 if(FILE* f=fopen(path,"rb")){
  while(fgets(line,sizeof(line),f)){line[strcspn(line,"\r\n")]=0;char* v=strchr(line,'=');if(!v)continue;*v++=0;
   if(!strcmp(line,"build"))same=!strcmp(v,s.build);else if(!strcmp(line,"error"))snprintf(last,sizeof(last),"%s",v);
   else if(!strcmp(line,"mode"))old=!strcmp(v,"old");else if(!strcmp(line,"state"))snprintf(state,sizeof(state),"%s",v);
   else if(!strcmp(line,"strikes"))strikes=atoi(v)<0?0:atoi(v);}
  fclose(f);
 }
 if(same){
  const int crash=ali_c2_crash(last);
  if(old)strikes=!crash&&strcmp(state,"started")?1:strikes;
  else strikes=crash?strikes+crash:!strcmp(state,"started")?strikes+1:!strcmp(state,"clean")?0:strikes;
  s.strikes=strikes>9?9:strikes;s.old=s.strikes>=2;
 }
 ali_c2_write(s,error,"started");return !s.old;
}
#endif
