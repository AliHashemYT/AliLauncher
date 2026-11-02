#pragma once
#include <stddef.h>
#include <stdint.h>
#include <pthread.h>
#ifdef __cplusplus
#define PS4JAVA_PCM_ALIGN alignas(16)
extern "C" {
#else
#define PS4JAVA_PCM_ALIGN _Alignas(16)
#endif
enum { PS4JAVA_PCM_FRAMES=256, PS4JAVA_PCM_CHANNELS=2, PS4JAVA_PCM_RATE=48000 };
typedef struct {
    int module_code,init_code,open_code,write_code,drain_code,close_code;
    int requested_user_id,selected_user_id,open_attempted,did_open;
    unsigned submitted_blocks,submitted_frames,silence_blocks,drain_calls,output_errors;
} Ps4JavaPcmStats;
/* Zero-initialize once. A single owning thread calls every operation. Keep the
 * device and its PCM storage alive until Close succeeds; failed drain/Close
 * never releases or overwrites memory that firmware may still consume. */
typedef struct {
    int state,handle,pending,muted,faulted;
    pthread_t owner;
    Ps4JavaPcmStats stats;
    uint64_t before;
    PS4JAVA_PCM_ALIGN int16_t pcm[PS4JAVA_PCM_FRAMES*PS4JAVA_PCM_CHANNELS];
    uint64_t after;
} Ps4JavaPcmDevice;
/* requested_user is recorded for diagnosis. The single 1.41 route opens MAIN
 * with public ORBIS_USER_SERVICE_USER_ID_SYSTEM, matching OpenOrbis audio-wav. */
int ps4java_pcm_open(Ps4JavaPcmDevice*,int requested_user);
int ps4java_pcm_write(Ps4JavaPcmDevice*,const int16_t*,size_t stereo_frames);
int ps4java_pcm_drain(Ps4JavaPcmDevice*);
int ps4java_pcm_set_muted(Ps4JavaPcmDevice*,int muted);
int ps4java_pcm_close(Ps4JavaPcmDevice*);
int ps4java_pcm_hardware_source(void);
#ifdef __cplusplus
}
#endif
#undef PS4JAVA_PCM_ALIGN
