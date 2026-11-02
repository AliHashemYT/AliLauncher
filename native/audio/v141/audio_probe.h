#pragma once
#include "orbis_pcm.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int attempted,hardware_source,code,open_code,tone_code,mute_code,close_code;
    int completed,handle_released,canaries_valid,did_open,no_handles;
    unsigned tone_blocks,tone_frames,peak_sample;
    Ps4JavaPcmStats sink;
} Ps4JavaAudioProbeReport;
/* Automatic low-amplitude ~0.52sec 440Hz triangle tone; no input exercise.
 * Static native PCM storage survives cleanup failures. The owner must call on
 * the diagnostic thread. Successful API submission cannot prove audibility.
 * did_open records acquisition; no_handles/handle_released mean no retained
 * handle or queued PCM remains, including guarded failed-open cleanup. */
int ps4java_audio_probe(int user,Ps4JavaAudioProbeReport*,void(*trace)(const char*));
int ps4java_audio_probe_format(const Ps4JavaAudioProbeReport*,char*,size_t);
#ifdef __cplusplus
}
#endif
