#pragma once
#include <stdint.h>
#include <string>
// UI-thread calls only queue work or composite cached pixels. Decoding and disk I/O
// run on a bounded worker, independently of the game renderer.
void ali_art(uint32_t*,const std::string& path,int x,int y,int w,int h);
void ali_art_stop();
std::string ali_asset(const char* name);
