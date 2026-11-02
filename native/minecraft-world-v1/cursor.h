#pragma once
#include <stdint.h>
typedef struct {
 void (*get_integer)(unsigned,int*);
 void (*get_float)(unsigned,float*);
 void (*get_boolean)(unsigned,unsigned char*);
 unsigned char (*is_enabled)(unsigned);
 void (*enable)(unsigned);void (*disable)(unsigned);
 void (*bind_framebuffer)(unsigned,unsigned);
 void (*draw_buffer)(unsigned);
 void (*color_mask)(unsigned char,unsigned char,unsigned char,unsigned char);
 void (*clear_color)(float,float,float,float);
 void (*scissor)(int,int,int,int);void (*clear)(unsigned);
} Ps4JavaCursorGl;
/* Draw an application-owned pointer; preserve GL state and input coordinates. */
int ps4java_cursor_draw(const Ps4JavaCursorGl*,int,int,int,int,double,double,int);
