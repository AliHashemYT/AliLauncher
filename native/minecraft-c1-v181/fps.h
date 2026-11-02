#pragma once
#include <stdint.h>
#include <stdio.h>
#include "cursor.h"
void ps4java_fps_frame(uint64_t now);
void ps4java_fps_toggle(int down);
void ps4java_fps_draw(const Ps4JavaCursorGl*,int,int);
void ps4java_fps_json(FILE*);
void ps4java_fps_resolution(int,int);
