#pragma once
#ifdef __cplusplus
extern "C" {
#endif
/* AliLauncher 2.71 start screen. Every call is safe at any time; nothing here can fail the game. */
int  ali_splash_start(const char* title,const char* history,int mods); /* main thread, before the worker; mods: show the mods step */
void ali_splash_stage(const char* marker,int value);          /* any thread, lock-free */
void ali_splash_files(unsigned done,unsigned total);          /* any thread, lock-free */
void ali_splash_progress(int code);                           /* any thread, lock-free: StartProgress.java, 0x40000000|step<<24|done<<12|total */
void ali_splash_tick(void);                                   /* main thread, about 20 times a second */
int  ali_splash_end(int record);                              /* any thread, before the game's VideoOut */
#ifdef __cplusplus
}
#endif
