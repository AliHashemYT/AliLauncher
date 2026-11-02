#include "cursor.h"
#include <errno.h>
#include <math.h>
enum {DRAW_FRAMEBUFFER=0x8ca9,DRAW_FRAMEBUFFER_BINDING=0x8ca6,DRAW_BUFFER=0xc01,DOUBLEBUFFER=0xc32,SCISSOR_TEST=0xc11,SCISSOR_BOX=0xc10,COLOR_CLEAR_VALUE=0xc22,COLOR_WRITEMASK=0xc23,COLOR_BUFFER_BIT=0x4000,BACK=0x405,FRONT=0x404};
static const char* arrow[]={"X","XX","XOX","XOOX","XOOOX","XOOOOX","XOOOOOX","XOOOOOOX","XOOOOOOOX","XOOOOOOOOX","XOOOOXXXXX","XOOXOX","XOX XOX","XX  XOX","X    XOX","     XOX","      X"};
int ps4java_cursor_draw(const Ps4JavaCursorGl* g,int ww,int wh,int fw,int fh,double x,double y,int visible){
 if(!visible)return 0;
 if(!g||!g->get_integer||!g->get_float||!g->get_boolean||!g->is_enabled||!g->enable||!g->disable||!g->bind_framebuffer||!g->draw_buffer||!g->color_mask||!g->clear_color||!g->scissor||!g->clear)return -ENOSYS;
 if(ww<=0||wh<=0||fw<=0||fh<=0||ww>16384||wh>16384||fw>16384||fh>16384||!isfinite(x)||!isfinite(y))return -EINVAL;
 if(x<0)x=0;if(y<0)y=0;if(x>ww-1)x=ww-1;if(y>wh-1)y=wh-1;
 int px=(int)(x*fw/ww),py=(int)(y*fh/wh),previous_fbo=0,draw=0,box[4]={0};float color[4]={0};unsigned char mask[4]={0},double_buffer=0;
 g->get_integer(DRAW_FRAMEBUFFER_BINDING,&previous_fbo);g->get_integer(SCISSOR_BOX,box);g->get_float(COLOR_CLEAR_VALUE,color);g->get_boolean(COLOR_WRITEMASK,mask);unsigned char scissor=g->is_enabled(SCISSOR_TEST);
 g->bind_framebuffer(DRAW_FRAMEBUFFER,0);g->get_integer(DRAW_BUFFER,&draw);g->get_boolean(DOUBLEBUFFER,&double_buffer);g->draw_buffer(double_buffer?BACK:FRONT);g->color_mask(1,1,1,1);g->enable(SCISSOR_TEST);
 int rectangles=0;
 for(int row=0;row<(int)(sizeof(arrow)/sizeof(arrow[0]));++row){
  const char* text=arrow[row];
  for(int col=0;text[col];){char c=text[col];int end=col+1;while(text[end]&&text[end]==c)++end;
   if(c!=' '&&py+row<fh&&px+col<fw){int width=end-col;if(px+col+width>fw)width=fw-px-col;float v=c=='O'?1.0f:0.0f;g->clear_color(v,v,v,1);g->scissor(px+col,fh-1-(py+row),width,1);g->clear(COLOR_BUFFER_BIT);++rectangles;}
   col=end;
  }
 }
 g->draw_buffer((unsigned)draw);g->bind_framebuffer(DRAW_FRAMEBUFFER,(unsigned)previous_fbo);g->scissor(box[0],box[1],box[2],box[3]);if(!scissor)g->disable(SCISSOR_TEST);g->color_mask(mask[0],mask[1],mask[2],mask[3]);g->clear_color(color[0],color[1],color[2],color[3]);return rectangles;
}
