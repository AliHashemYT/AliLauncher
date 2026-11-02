#ifndef PS4JAVA_ORBIS_GAME_HEAP_H
#define PS4JAVA_ORBIS_GAME_HEAP_H
#include <stddef.h>
#include <stdio.h>
#ifdef __cplusplus
extern "C" {
#endif
void* ps4java_game_reserve(size_t);
void* ps4java_game_attempt_reserve_at(void*,size_t);
int ps4java_game_protect(void*,size_t,int,int,int);
int ps4java_game_release(void*,size_t);
int ps4java_game_uncommit(void*,size_t);
int ps4java_game_heap_audit(size_t);
void ps4java_game_heap_json(FILE*);
#ifdef __cplusplus
}
#endif
#endif
