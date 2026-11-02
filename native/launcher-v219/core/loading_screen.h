#pragma once
#ifdef __cplusplus
extern "C" {
#endif
int orbiscraft_loading_start(int fabric);
void orbiscraft_loading_stage(const char*);
void orbiscraft_loading_tick(void);
int orbiscraft_loading_active(void);
int orbiscraft_loading_end(void);
int orbiscraft_loading_before_game_video(void);
#ifdef __cplusplus
}
#endif
