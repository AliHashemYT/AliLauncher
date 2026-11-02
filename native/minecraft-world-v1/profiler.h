#pragma once
#include <stdint.h>
#include <stdio.h>
enum Ps4JavaProfileCategory {PS4J_SWAP,PS4J_POLL_CALLBACKS,PS4J_DRAW_API,PS4J_UPLOAD_API,PS4J_SYNC_API,PS4J_CURSOR,PS4J_TRACE,PS4J_FSYNC,PS4J_PROFILE_COUNT};
uint64_t ps4java_profile_clock(void);
void ps4java_profile_add(unsigned,uint64_t);
void ps4java_profile_json(FILE*);
void ps4java_profile_cursor_result(int,int);
