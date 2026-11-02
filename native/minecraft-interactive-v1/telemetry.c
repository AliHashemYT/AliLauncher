#include "session_policy.h"
#include "../lwjgl/glfw/devices/hid_hooks.h"
#include <stdio.h>
#include <stdatomic.h>
static _Atomic unsigned keys,mouse,scroll,key_errors,mouse_errors;
static uint64_t next_write,last_frames,last_time;static unsigned records;
// Called by GLFW's owner thread, immediately after the existing input poll.
void ps4java_session_input_snapshot(void){Ps4JavaHidStats input=ps4java_glfw_hid_stats();atomic_store(&keys,input.key_events);atomic_store(&mouse,input.mouse_events);atomic_store(&scroll,input.scroll_events);atomic_store(&key_errors,input.keyboard_errors);atomic_store(&mouse_errors,input.mouse_errors);}
void ps4java_session_json(FILE* file){Ps4JavaSessionStats s;ps4java_session_stats(&s);
 fprintf(file,",\"interactiveSession\":{\"mode\":\"interactive\",\"automaticMenuExit\":false,\"gameplayDeadlineEnabled\":false,\"renderLoopObserved\":%s,\"frameCompletions\":%llu,\"firstFrameMs\":%llu,\"firstTitleMs\":%llu,\"worldAndPlayerObserved\":%s,\"worldClearedObserved\":%s,\"keyEvents\":%u,\"mouseEvents\":%u,\"scrollEvents\":%u,\"videoOutAckInference\":false}",
 s.render_loop?"true":"false",(unsigned long long)s.frames,(unsigned long long)(s.first_frame_us>=s.start_us?(s.first_frame_us-s.start_us)/1000:0),(unsigned long long)(s.title_us>=s.start_us?(s.title_us-s.start_us)/1000:0),s.world_seen?"true":"false",s.world_cleared?"true":"false",atomic_load(&keys),atomic_load(&mouse),atomic_load(&scroll));
}
void ps4java_session_telemetry(FILE* file,uint64_t now){
 if(!file||now<next_write||records>=8640)return;
 Ps4JavaSessionStats s;ps4java_session_stats(&s);if(!s.start_us)return;
 uint64_t dt=last_time&&now>=last_time?now-last_time:0,count=s.frames-last_frames;
 fprintf(file,"{\"elapsedMs\":%llu,\"frames\":%llu,\"intervalMs\":%llu,\"intervalFrames\":%llu,\"fps\":%.3f,\"meanFrameMs\":%.3f,\"maxFrameMs\":%.3f,\"p95FrameUpperMs\":%.3f,\"worldAndPlayerObserved\":%s,\"worldClearedObserved\":%s,\"inputKeyEvents\":%u,\"inputMouseEvents\":%u,\"inputScrollEvents\":%u,\"keyboardErrors\":%u,\"mouseErrors\":%u,\"stalledGameplayReportOnly\":%s}\n",
 (unsigned long long)((now-s.start_us)/1000),(unsigned long long)s.frames,(unsigned long long)(dt/1000),(unsigned long long)count,dt?count*1000000.0/dt:0.0,s.intervals?s.total_frame_us/(1000.0*s.intervals):0.0,s.max_frame_us/1000.0,s.p95_frame_upper_us/1000.0,s.world_seen?"true":"false",s.world_cleared?"true":"false",atomic_load(&keys),atomic_load(&mouse),atomic_load(&scroll),atomic_load(&key_errors),atomic_load(&mouse_errors),ps4java_session_stalled(now)?"true":"false");
 fflush(file);++records;last_time=now;last_frames=s.frames;next_write=now+UINT64_C(10000000);
}
