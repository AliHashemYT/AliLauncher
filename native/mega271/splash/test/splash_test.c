/* AliLauncher, created and maintained by AliHashemYT. PC check of the start screen with a pretend VideoOut. Run by run_splash_test.py. */
#undef NDEBUG
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <assert.h>
#include "ali_splash.h"
static uint64_t now=1000000;static int opened,closed,registered,closeErr,openErr,pendingStuck;static int64_t last;static void* fr[2];static int idx;static void* mem;
uint64_t sceKernelGetProcessTime(void){return now;}
int32_t sceKernelUsleep(uint32_t u){now+=u;return 0;}
size_t sceKernelGetDirectMemorySize(void){return 1ull<<32;}
int32_t sceSysmoduleLoadModuleInternal(uint32_t m){return 0;}
int32_t sceKernelAllocateDirectMemory(long long a,long long b,size_t n,size_t al,int t,long long*o){return 0;}
int32_t sceKernelMapDirectMemory(void**p,size_t n,int pr,int f,long long o,size_t a){*p=mem=malloc(n);return 0;}
int32_t sceKernelMunmap(void*p,size_t n){free(p);mem=0;return 0;}
int32_t sceKernelReleaseDirectMemory(long long o,size_t n){return 0;}
void sceVideoOutSetBufferAttribute(void*a,uint32_t b,uint32_t c,uint32_t d,uint32_t e,uint32_t f,uint32_t g){}
int32_t sceVideoOutSetFlipRate(int32_t h,int32_t r){return 0;}
int32_t __real_sceVideoOutOpen(int32_t u,int32_t b,int32_t i,const void*p){if(openErr)return openErr;opened++;return 77;}
int32_t __real_sceVideoOutClose(int32_t h){if(closeErr)return closeErr;closed++;return 0;}
int32_t __real_sceVideoOutRegisterBuffers(int32_t h,int32_t s,void*const*a,int32_t n,const void*t){fr[0]=a[0];fr[1]=a[1];registered++;return 0;}
int32_t __real_sceVideoOutSubmitFlip(int32_t h,int32_t i,uint32_t m,int64_t a){idx=i;if(!pendingStuck)last=a;return 0;}
#include <orbis/VideoOut.h>
int32_t __real_sceVideoOutGetFlipStatus(int32_t h,OrbisVideoOutFlipStatus*s){memset(s,0,sizeof*s);s->flipArg=last;s->numFlipPending=pendingStuck;return 0;}
static void bmp(const char*p){char out[99];snprintf(out,99,"%s.bmp",p);FILE*f=fopen(out,"wb");uint8_t h[54]={'B','M'};*(uint32_t*)(h+2)=54+1280*720*4;*(uint32_t*)(h+10)=54;*(uint32_t*)(h+14)=40;*(int32_t*)(h+18)=1280;*(int32_t*)(h+22)=-720;*(uint16_t*)(h+26)=1;*(uint16_t*)(h+28)=32;fwrite(h,1,54,f);fwrite(fr[idx],1,1280*720*4,f);fclose(f);}
static void wait(unsigned ms){for(unsigned n=0;n<ms/50;n++){now+=50000;ali_splash_tick();}}
static int count(uint32_t c){const uint32_t*p=fr[idx];int n=0;for(int i=0;i<1280*720;i++)n+=p[i]==c;return n;}
static void write(const char*s){FILE*f=fopen("hist.ini","wb");fputs(s,f);fclose(f);}
static unsigned seconds(void){unsigned s=0;FILE*f=fopen("hist.ini","rb");if(f){if(fscanf(f,"seconds=%u",&s)!=1)s=0;fclose(f);}return s;}
int main(void){
 remove("hist.ini");
 /* Nothing may go wrong when it never started or cannot start. */
 ali_splash_tick();ali_splash_stage("configure-java25",0);ali_splash_progress(0x4100c034);ali_splash_stage(0,0);assert(ali_splash_end(1)==0&&!opened);
 openErr=-5;assert(ali_splash_start("x","hist.ini",1)==-5);ali_splash_tick();assert(!ali_splash_end(1)&&!registered&&seconds()==0);openErr=0;
 rename("font.bin","font.off");assert(ali_splash_start("x","hist.ini",1));rename("font.off","font.bin");assert(!opened&&!mem);
 /* First start: no time from before, so no filled bar. */
 assert(!ali_splash_start("Minecraft 26.4","hist.ini",1));assert(ali_splash_start("again","hist.ini",1)==16&&opened==1);
 ali_splash_files(31,51);wait(3100);bmp("1-files");
 ali_splash_stage("public-discovery-begin",0);ali_splash_stage("configure-java25",0);wait(5000);bmp("2-connecting");
 ali_splash_stage("actual-Minecraft-bootstrap-begin",0);ali_splash_progress(0x41000000|12<<12|52);wait(9000);bmp("3-mods");
 ali_splash_progress(0x42000000);ali_splash_progress(0x41000000|52<<12|52);ali_splash_progress(304);wait(12000);bmp("4-game");
 const void*old=fr[idx];ali_splash_stage("sdl-create-window-enter",0);wait(1000);bmp("5-open");assert(old);
 assert(!ali_splash_end(1)&&closed==1&&!mem&&seconds()==30);assert(!ali_splash_end(1)&&seconds()==30);ali_splash_tick();
 /* Second start: the bar follows the time of the first one and never gets full. */
 assert(!ali_splash_start("Minecraft 26.4.1-rc-3","hist.ini",1));ali_splash_stage("actual-Minecraft-bootstrap-begin",0);ali_splash_progress(0x42000000);
 wait(1000);const int little=count(0xff78edbc);wait(15000);bmp("6-second-start");assert(count(0xff78edbc)>little+6000);wait(60000);bmp("7-longer");
 assert(((uint32_t*)fr[idx])[530*1280+1190]==0xff192230||((uint32_t*)fr[idx])[530*1280+1190]!=0xff78edbc);
 /* A start that ends early keeps the last good time. */
 assert(!ali_splash_end(0)&&seconds()==30);
 write("seconds=999999999");assert(!ali_splash_start("Minecraft 26.3","hist.ini",0));ali_splash_stage("actual-Minecraft-bootstrap-begin",0);wait(2000);bmp("8-263");assert(!ali_splash_end(0));
 write("rubbish");assert(!ali_splash_start("Minecraft with a very long name that does not fit anywhere at all",NULL,1));wait(500);
 /* The display hangs: stop drawing, and never free memory that it may still read. */
 pendingStuck=1;wait(30000);closeErr=-9;assert(ali_splash_end(1)==-9&&mem);closeErr=0;assert(!ali_splash_end(1)&&!mem&&closed==4);
 puts("SPLASH271_TEST ok");return 0;}
