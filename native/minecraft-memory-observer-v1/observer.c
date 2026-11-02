#include <stddef.h>
#include <stdint.h>
#include <errno.h>
extern void* __real_ps4java_game_reserve(size_t);
extern void* __real_ps4java_game_attempt_reserve_at(void*,size_t);
extern int __real_ps4java_game_protect(void*,size_t,int,int,int);
extern int __real_ps4java_game_release(void*,size_t);
extern int __real_ps4java_game_uncommit(void*,size_t);
extern void ps4java_game_memory_event(const char*,void*,size_t,int,int);
static unsigned observed[5];
static void event(unsigned kind,const char* name,void* address,size_t bytes,int flags,int code){
    int saved=errno;unsigned n=__atomic_fetch_add(&observed[kind],1,__ATOMIC_RELAXED);
    if(code||n<4)ps4java_game_memory_event(name,address,bytes,flags,code);
    errno=saved;
}
void* __wrap_ps4java_game_reserve(size_t bytes){
    void* value=__real_ps4java_game_reserve(bytes);int code=value?0:errno>0?errno:ENOMEM;
    event(0,"reserve",value,bytes,0,code);return value;
}
void* __wrap_ps4java_game_attempt_reserve_at(void* address,size_t bytes){
    void* value=__real_ps4java_game_attempt_reserve_at(address,bytes);int code=value?0:errno>0?errno:ENOMEM;
    event(1,"attempt-at",address,bytes,0,code);return value;
}
int __wrap_ps4java_game_protect(void* address,size_t bytes,int r,int w,int x){
    int code=__real_ps4java_game_protect(address,bytes,r,w,x);event(2,"protect",address,bytes,(r?1:0)|(w?2:0)|(x?4:0),code);return code;
}
int __wrap_ps4java_game_release(void* address,size_t bytes){
    int code=__real_ps4java_game_release(address,bytes);event(3,"release",address,bytes,0,code);return code;
}
int __wrap_ps4java_game_uncommit(void* address,size_t bytes){
    int code=__real_ps4java_game_uncommit(address,bytes);event(4,"uncommit",address,bytes,0,code);return code;
}
