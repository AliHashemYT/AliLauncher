#pragma once
#include <stdio.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int opens,closed,open_code,close_code,write_errors,ownership_errors,handle,pending;
    unsigned writes,nonzero_blocks,peak,submitted_blocks,submitted_frames,drain_calls;
    int module_code,init_code,selected_user_id,output_errors;
    uint64_t energy;
} Ps4JavaAudioStats;
void ps4java_gpu_audio_stats(Ps4JavaAudioStats*);
int ps4java_gpu_audio_verified(void);
void ps4java_gpu_audio_json(FILE*);
#ifdef __cplusplus
}
#endif
