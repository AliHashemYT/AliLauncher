/* Optional bounded frame-time overlay. No per-frame allocation, formatting or disk I/O. */
#include "fps.h"
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
extern int ps4java_runtime_overlay(void);
static uint32_t ring[600];static unsigned head,count;static uint64_t last,updated;
static _Atomic unsigned current,average,low,mode;static unsigned initialized,held;
static char text[48];
static int width,height;
void ps4java_fps_resolution(int w,int h){
 if(w==width&&h==height)return;
 width=w;height=h;head=count=0;last=updated=0;text[0]=0;
 atomic_store(&current,0);atomic_store(&average,0);atomic_store(&low,0);
}
static int compare(const void* a,const void* b){uint32_t x=*(const uint32_t*)a,y=*(const uint32_t*)b;return (x>y)-(x<y);}
void ps4java_fps_frame(uint64_t now){
 if(!initialized){atomic_store(&mode,ps4java_runtime_overlay());initialized=1;}
 if(last&&now>last){uint64_t d=now-last;ring[head++%600]=(uint32_t)(d>UINT32_MAX?UINT32_MAX:d);if(count<600)++count;}last=now;
 if(now-updated<1000000||!count)return;updated=now;
 uint32_t sorted[600];uint64_t sum=0;for(unsigned i=0;i<count;i++){sorted[i]=ring[i];sum+=ring[i];}qsort(sorted,count,sizeof(*sorted),compare);
 unsigned tail=(count+99)/100;uint64_t worst=0;for(unsigned i=0;i<tail;i++)worst+=sorted[count-1-i];
 unsigned c=ring[(head-1)%600]?10000000ULL/ring[(head-1)%600]:0,a=sum?10000000ULL*count/sum:0,l=worst?10000000ULL*tail/worst:0;
 atomic_store(&current,c);atomic_store(&average,a);atomic_store(&low,l);
 unsigned m=atomic_load(&mode);if(m==2)snprintf(text,sizeof(text),"FPS %u.%u AVG %u.%u LOW %u.%u",c/10,c%10,a/10,a%10,l/10,l%10);else snprintf(text,sizeof(text),"FPS %u.%u",c/10,c%10);
}
void ps4java_fps_toggle(int down){if(down&&!held){atomic_store(&mode,(atomic_load(&mode)+1)%3);updated=0;}held=!!down;}
/* Three-by-five glyphs; runs are batched per row. The GL state contract is the
 * same proven default-framebuffer scissor path as the application cursor. */
static unsigned glyph(char c){switch(c){
case '0':return 0x7b6f;case '1':return 0x2492;case '2':return 0x73e7;case '3':return 0x73cf;case '4':return 0x5bc9;
case '5':return 0x79cf;case '6':return 0x79ef;case '7':return 0x7249;case '8':return 0x7bef;case '9':return 0x7bcf;
case 'F':return 0x79a4;case 'P':return 0x7be4;case 'S':return 0x79cf;case 'A':return 0x2bef;case 'V':return 0x5b6a;
case 'G':return 0x792f;case 'L':return 0x4927;case 'O':return 0x7b6f;case 'W':return 0x5b7f;case '.':return 1;default:return 0;}}
void ps4java_fps_draw(const Ps4JavaCursorGl* g,int fw,int fh){
 if(!atomic_load(&mode)||!text[0]||fw<160||fh<32||!g||!g->get_integer||!g->get_float||!g->get_boolean||!g->is_enabled||!g->enable||!g->disable||!g->bind_framebuffer||!g->draw_buffer||!g->color_mask||!g->clear_color||!g->scissor||!g->clear)return;
 int fbo=0,draw=0,box[4];float color[4];unsigned char mask[4],dbl=0;
 g->get_integer(0x8ca6,&fbo);g->get_integer(0xc10,box);g->get_float(0xc22,color);g->get_boolean(0xc23,mask);unsigned char scissor=g->is_enabled(0xc11);
 g->bind_framebuffer(0x8ca9,0);g->get_integer(0xc01,&draw);g->get_boolean(0xc32,&dbl);g->draw_buffer(dbl?0x405:0x404);g->color_mask(1,1,1,1);g->enable(0xc11);
 int n=(int)strlen(text),scale=2;g->clear_color(0,0,0,1);g->scissor(3,fh-17,n*8+4,14);g->clear(0x4000);g->clear_color(1,1,1,1);
 for(int i=0;i<n;i++){unsigned bits=glyph(text[i]);for(int y=0;y<5;y++)for(int x=0;x<3;){if(!(bits&(1u<<(14-y*3-x)))){++x;continue;}int end=x+1;while(end<3&&(bits&(1u<<(14-y*3-end))))++end;g->scissor(5+i*8+x*scale,fh-5-(y+1)*scale,(end-x)*scale,scale);g->clear(0x4000);x=end;}}
 g->draw_buffer(draw);g->bind_framebuffer(0x8ca9,fbo);g->scissor(box[0],box[1],box[2],box[3]);if(!scissor)g->disable(0xc11);g->color_mask(mask[0],mask[1],mask[2],mask[3]);g->clear_color(color[0],color[1],color[2],color[3]);
}
void ps4java_fps_json(FILE* f){fprintf(f,",\"frameOverlay\":{\"mode\":%u,\"currentTenths\":%u,\"averageTenths\":%u,\"onePercentLowTenths\":%u,\"windowFrames\":600,\"updatePeriodMs\":1000,\"scope\":\"present_intervals_not_GPU_busy_time\"}",atomic_load(&mode),atomic_load(&current),atomic_load(&average),atomic_load(&low));}
