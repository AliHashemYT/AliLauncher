/* AliLauncher by AliHashemYT. 2.71: the picture between PLAY and Minecraft's first frame (game25.bin, game263.bin).
 * CPU-drawn, its own VideoOut lease and 8 MiB of direct memory; both are gone before the game opens VideoOut.
 * __real_ calls: these frames must not count as Minecraft's frames in video_trace. */
#include "ali_splash.h"
typedef struct LcGlyph LcGlyph; /* font.h is C++ */
#include "font.h"
#include <orbis/VideoOut.h>
#include <orbis/Sysmodule.h>
#include <orbis/libkernel.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
extern int32_t __real_sceVideoOutOpen(OrbisUserServiceUserId,int32_t,int32_t,const void*);
extern int32_t __real_sceVideoOutClose(int32_t);
extern int32_t __real_sceVideoOutRegisterBuffers(int32_t,int32_t,void* const*,int32_t,const OrbisVideoOutBufferAttribute*);
extern int32_t __real_sceVideoOutSubmitFlip(int32_t,int32_t,uint32_t,int64_t);
extern int32_t __real_sceVideoOutGetFlipStatus(int32_t,OrbisVideoOutFlipStatus*);
enum{W=1280,H=720};
#define FRAME ((size_t)W*H*4)
#define STRIDE ((FRAME+0x1fffff)&~(size_t)0x1fffff)
#define BYTES (2*STRIDE)
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
static int handle=-1,current,mapped,allocated,stuck;static int64_t flip;
static void* memory;static off_t offset;static unsigned char* font;static uint32_t* canvas;
static uint64_t began,nextFrame,usual;static char title[64],history[200];
static atomic_int running,step;static atomic_uint filesDone,filesTotal,modsDone,modsTotal;static int withMods;
enum{FILES,JAVA,CONNECT,MODS,GAME,OPEN,STEPS};
static const char* const steps[STEPS]={"Checking the game files","Starting Java","Connecting","Loading mods","Loading Minecraft","Opening the game"};
static const struct{const char* marker;int step;}markers[]={
 {"configure-java25",JAVA},{"public-discovery-begin",CONNECT},{"actual-Minecraft-bootstrap-begin",MODS},{"sdl-create-window-enter",OPEN}};
/* The colours of the launcher's own start screen (front/ui/ui.cpp, startup). */
enum{BACK=0xff10151f,TRACK=0xff192230};static const uint32_t GREEN=0xff78edbc,WHITE=0xffedf3fb,MUTED=0xff96a7bd,LATER=0xff53627a;
static void reach(int to){int old=atomic_load(&step);while(to>old&&!atomic_compare_exchange_weak(&step,&old,to)){}}
static uint32_t mix(uint32_t old,uint32_t color,unsigned alpha){uint32_t v=0xff000000;for(int s=0;s<24;s+=8)v|=((((color>>s)&255)*alpha+((old>>s)&255)*(255-alpha))/255)<<s;return v;}
static void rect(int x,int y,int w,int h,uint32_t c){for(int b=y;b<y+h;b++)for(int a=x;a<x+w;a++)if(a>=0&&a<W&&b>=0&&b<H)canvas[b*W+a]=c;}
static int width(const char* s,int size){int n=0;for(;*s;s++){unsigned c=(unsigned char)*s;n+=LC_GLYPHS[size][(c<32||c>126?'?':c)-32].advance;}return n;}
/* scale 2: smoothed and sharpened again, the font has no bigger size. */
static int text(int x,int y,const char* s,int size,int scale,uint32_t color){
 for(;*s;s++){unsigned c=(unsigned char)*s;if(c<32||c>126)c='?';const struct LcGlyph* g=&LC_GLYPHS[size][c-32];if(x+g->advance*scale>W)return x;
  for(int b=0;b<g->h*scale;b++)for(int a=0;a<g->w*scale;a++){const int xx=x+g->left*scale+a,yy=y+g->top*scale+b;if(xx<0||xx>=W||yy<0||yy>=H)continue;
   int alpha;const unsigned char* p=font+g->offset;
   if(scale==1)alpha=p[b*g->w+a];
   else{int sum=0;const int qa=a*2-1,qb=b*2-1; /* quarter pixels */
    for(int v=0;v<2;v++)for(int u=0;u<2;u++){const int ga=(qa>>2)+u,gb=(qb>>2)+v;if(ga<0||gb<0||ga>=g->w||gb>=g->h)continue;sum+=p[gb*g->w+ga]*(u?(qa&3):4-(qa&3))*(v?(qb&3):4-(qb&3));}
    alpha=(sum/16-128)*2+128;if(alpha<0)alpha=0;if(alpha>255)alpha=255;}
   if(alpha)canvas[yy*W+xx]=mix(canvas[yy*W+xx],color,(unsigned)alpha);}
  x+=g->advance*scale;}
 return x;
}
static void tick(int x,int y,uint32_t c){for(int n=0;n<5;n++)rect(x+n,y+6+n,3,3,c);for(int n=0;n<10;n++)rect(x+4+n,y+10-n,3,3,c);}
/* A grass block of our own, drawn from three 8 x 8 faces. */
static void block(int cx,int cy){
 enum{A=104,C=52,D=104};uint32_t grain=0x2545f491;unsigned char top[64],side[64],grass[8];
 for(int n=0;n<64;n++){grain^=grain<<13;grain^=grain>>17;grain^=grain<<5;top[n]=grain>>8&3;side[n]=grain>>16&3;if(n<8)grass[n]=(unsigned char)(2+(grain>>24&1));}
 static const uint32_t green[4]={0xff5fd39f,0xff6ce0ae,0xff78edbc,0xff55c492},earth[4]={0xff6b5544,0xff765f4d,0xff5f4b3c,0xff826a56};
 for(int y=-C;y<C+D;y++)for(int x=-A;x<A;x++){
  const int px=cx+x,py=cy+y;if(px<0||px>=W||py<0||py>=H)continue;
  const int u=x+2*y+2*C-A,v=2*y-x+2*C-A; /* top: both in 0..2A */
  uint32_t c=0;const int tu=u+A,tv=v+A;
  if(tu>=0&&tu<2*A&&tv>=0&&tv<2*A&&y<C)c=green[top[(tv*8/(2*A))*8+tu*8/(2*A)]];
  else{const int left=x<0,h=y-(left?(x+A)/2:(A-x)/2);if(h<0||h>=D)continue;
   const int a=(left?x+A:x)*8/A,b=h*8/D;c=b<grass[(a+(left?0:3))&7]?green[side[b*8+a]]:earth[side[(b*8+a+(left?0:17))&63]];
   c=mix(c,0xff10151f,left?70:125);}
  canvas[py*W+px]=c;}
}
static const int wave[16]={0,1,3,5,7,9,11,12,12,11,9,7,5,3,1,0};
static void draw(uint64_t now){
 const uint64_t elapsed=now-began;const unsigned seconds=(unsigned)(elapsed/1000000),frame=(unsigned)(elapsed/50000);char line[96];const int at=atomic_load(&step);
 rect(0,0,W,H,BACK);rect(0,0,W,7,GREEN);
 text(82,44,"AliLauncher",2,1,GREEN);
 snprintf(line,sizeof line,"Starting %s",title);text(82,104,line,2,width(line,2)*2<=1116?2:1,WHITE);
 const int lift=wave[frame/3&15],shade=96-lift*2;
 for(int y=-14;y<=14;y++){int half=shade;while(half>0&&half*half*196+y*y*shade*shade>shade*shade*196)half-=2;rect(1040-half,498+y,2*half,1,0xff0b0f17);}
 block(1040,324-lift);
 int y=220;
 for(int n=0;n<STEPS;n++){
  if(n==MODS&&!withMods)continue;
  const unsigned mods=atomic_load(&modsDone),all=atomic_load(&modsTotal);const char* name=n==MODS&&at>MODS&&!mods&&!all?"No mods":steps[n];
  if(n<at)tick(84,y+8,GREEN);
  else if(n==at){const int grow=(int)(frame/2%8),s=grow<4?grow:7-grow;rect(84-s+3,y+11-s,8+2*s,8+2*s,GREEN);}
  else rect(88,y+12,6,6,LATER);
  int x=text(122,y,name,1,1,n==at?WHITE:n<at?MUTED:LATER);*line=0;
  if(n==at&&n==FILES&&atomic_load(&filesTotal))snprintf(line,sizeof line,"%u of %u",atomic_load(&filesDone),atomic_load(&filesTotal));
  if(n==at&&n==MODS&&all)snprintf(line,sizeof line,"%u of %u",mods,all);else if(n==at&&n==MODS&&mods)snprintf(line,sizeof line,"%u",mods);
  if(*line)text(x+18,y,line,1,1,GREEN);
  y+=44;}
 rect(82,520,1116,16,TRACK);
 int full=0;
 if(usual>=5){const uint64_t w=1116*elapsed/(usual*1000000);full=w>1082?1082:(int)w;rect(82,520,full,16,GREEN);} /* never full before the game is there */
 /* A light that always moves: the PS4 is alive, also when a step takes long. */
 for(int n=0,x=(int)(elapsed/2500%1236)-120;n<120;n++){const int px=82+x+n;if(px>=82&&px<1198)for(int b=520;b<536;b++)canvas[b*W+px]=mix(canvas[b*W+px],px<82+full?WHITE:GREEN,(unsigned)(n<60?n:119-n)*(px<82+full?3:2));}
 if(usual>=5&&seconds>usual)snprintf(line,sizeof line,"%u:%02u so far. A bit longer than last time (%u:%02u).",seconds/60,seconds%60,(unsigned)usual/60,(unsigned)usual%60);
 else if(usual>=5)snprintf(line,sizeof line,"%u:%02u so far. Last time it took %u:%02u.",seconds/60,seconds%60,(unsigned)usual/60,(unsigned)usual%60);
 else snprintf(line,sizeof line,"%u:%02u so far",seconds/60,seconds%60);
 text(82,552,line,1,1,WHITE);
 text(82,638,"The first start of a version, or a start with new mods, takes longer.",1,1,MUTED);
}
static int closeLocked(void){
 int c=0;
 if(handle>=0){
  for(int n=0;n<50;n++){OrbisVideoOutFlipStatus s={0};if(__real_sceVideoOutGetFlipStatus(handle,&s)||s.numFlipPending<=0)break;sceKernelUsleep(2000);}
  for(int n=0;n<5;n++){c=__real_sceVideoOutClose(handle);if(!c){handle=-1;break;}sceKernelUsleep(10000);}
 }
 /* A buffer the display may still own is never freed. */
 if(handle<0){if(mapped&&!sceKernelMunmap(memory,BYTES)){mapped=0;memory=NULL;}if(!mapped&&allocated&&!sceKernelReleaseDirectMemory(offset,BYTES))allocated=0;}
 free(font);font=NULL;free(canvas);canvas=NULL;return c;
}
int ali_splash_start(const char* name,const char* historyFile,int mods){
 pthread_mutex_lock(&lock);
 if(atomic_load(&running)||handle>=0){pthread_mutex_unlock(&lock);return EBUSY;}
 snprintf(title,sizeof title,"%s",name&&*name?name:"Minecraft");snprintf(history,sizeof history,"%s",historyFile?historyFile:"");
 began=sceKernelGetProcessTime();nextFrame=0;flip=0;current=stuck=0;usual=0;withMods=mods;atomic_store(&step,0);atomic_store(&modsDone,0);atomic_store(&modsTotal,0);
 if(*history){FILE* f=fopen(history,"rb");if(f){unsigned s=0;if(fscanf(f,"seconds=%u",&s)==1&&s<1800)usual=s;fclose(f);}}
 int c=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_VIDEO_OUT);
 if(!c){font=malloc(LC_FONT_BYTES);canvas=malloc(FRAME);if(!font||!canvas)c=ENOMEM;}
 if(!c){FILE* f=fopen("/app0/launcher/font.bin","rb");if(!f)c=EIO;else{if(fread(font,1,LC_FONT_BYTES,f)!=LC_FONT_BYTES)c=EIO;fclose(f);}}
 if(!c){handle=__real_sceVideoOutOpen(ORBIS_VIDEO_USER_MAIN,ORBIS_VIDEO_OUT_BUS_MAIN,0,NULL);if(handle<0){c=handle;handle=-1;}}
 if(!c){c=sceKernelAllocateDirectMemory(0,sceKernelGetDirectMemorySize(),BYTES,0x200000,3,&offset);allocated=!c;}
 if(!c){c=sceKernelMapDirectMemory(&memory,BYTES,0x33,0,offset,0x200000);mapped=!c;}
 if(!c){void* frames[2]={memory,(char*)memory+STRIDE};OrbisVideoOutBufferAttribute a;memset(&a,0,sizeof a);
  sceVideoOutSetBufferAttribute(&a,0x80000000,1,0,W,H,W);c=__real_sceVideoOutRegisterBuffers(handle,0,frames,2,&a);}
 if(!c){(void)sceVideoOutSetFlipRate(handle,0);atomic_store(&running,1);}else(void)closeLocked();
 pthread_mutex_unlock(&lock);if(!c)ali_splash_tick();return c;
}
void ali_splash_stage(const char* marker,int value){
 (void)value;if(!marker||!atomic_load_explicit(&running,memory_order_relaxed))return;
 for(unsigned n=0;n<sizeof markers/sizeof*markers;n++)if(*marker==*markers[n].marker&&!strcmp(marker,markers[n].marker)){
reach(markers[n].step==MODS&&!withMods?GAME:markers[n].step);return;}
}
void ali_splash_files(unsigned done,unsigned total){atomic_store(&filesTotal,total);atomic_store(&filesDone,done);}
void ali_splash_progress(int code){
 if(!atomic_load_explicit(&running,memory_order_relaxed))return;
 const int at=code>>24&0x3f;const unsigned done=(unsigned)code>>12&0xfff,total=(unsigned)code&0xfff;
 if(at==1){atomic_store(&modsTotal,total);atomic_store(&modsDone,done);reach(MODS);}else if(at==2)reach(GAME);
}
void ali_splash_tick(void){
 if(!atomic_load(&running)||pthread_mutex_trylock(&lock))return;
 const uint64_t now=sceKernelGetProcessTime();
 if(atomic_load(&running)&&now>=nextFrame){
  OrbisVideoOutFlipStatus s={0};int c=flip?__real_sceVideoOutGetFlipStatus(handle,&s):0;
  if(c||(flip&&s.flipArg<flip)){if(++stuck>200)atomic_store(&running,0);} /* never wait for the display; the lease is closed by end() */
  else{stuck=0;nextFrame=now+45000;draw(now);memcpy((char*)memory+current*STRIDE,canvas,FRAME);
   if(__real_sceVideoOutSubmitFlip(handle,current,ORBIS_VIDEO_OUT_FLIP_VSYNC,flip+1))atomic_store(&running,0);else{flip++;current=1-current;}}
 }
 pthread_mutex_unlock(&lock);
}
int ali_splash_end(int record){
 pthread_mutex_lock(&lock);int c=0;
 if(handle>=0){const unsigned seconds=(unsigned)((sceKernelGetProcessTime()-began)/1000000);atomic_store(&running,0);c=closeLocked();
  if(record&&*history){FILE* f=fopen(history,"wb");if(f){fprintf(f,"seconds=%u\n",seconds);fclose(f);}}}
 pthread_mutex_unlock(&lock);return c;
}
