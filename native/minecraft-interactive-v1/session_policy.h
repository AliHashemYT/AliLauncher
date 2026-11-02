#ifndef PS4JAVA_INTERACTIVE_POLICY_H
#define PS4JAVA_INTERACTIVE_POLICY_H
#include <stdint.h>
typedef struct {
 uint64_t start_us,last_progress_us,first_frame_us,title_us,world_us,frames,intervals,total_frame_us,max_frame_us,p95_frame_upper_us;
 int render_loop,world_seen,world_cleared;
} Ps4JavaSessionStats;
#ifdef __cplusplus
extern "C" {
#endif
void ps4java_session_begin(uint64_t);
void ps4java_session_frame(uint64_t);
void ps4java_session_poll(uint64_t);
void ps4java_session_phase(int,uint64_t);
int ps4java_session_startup_timeout(uint64_t);
int ps4java_session_stalled(uint64_t);
void ps4java_session_stats(Ps4JavaSessionStats*);
#ifdef __cplusplus
}
#endif
#endif
