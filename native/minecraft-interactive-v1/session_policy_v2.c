#include "session_policy.h"
#include <stdatomic.h>
#include <string.h>
static _Atomic uint64_t start,last_progress,last_frame,first_frame,title,world,frames,intervals,total,max_frame,buckets[32];
static _Atomic int loop,world_seen,world_cleared;
void ps4java_session_begin(uint64_t now){atomic_store(&start,now);atomic_store(&last_progress,now);}
void ps4java_session_poll(uint64_t now){atomic_store(&last_progress,now);}
void ps4java_session_frame(uint64_t now){
 if(!atomic_load(&start))return;
 uint64_t expected=0;atomic_compare_exchange_strong(&first_frame,&expected,now);
 uint64_t previous=atomic_exchange(&last_frame,now);atomic_store(&last_progress,now);atomic_fetch_add(&frames,1);
 if(previous && now>=previous){uint64_t dt=now-previous;atomic_fetch_add(&total,dt);atomic_fetch_add(&intervals,1);
  uint64_t old=atomic_load(&max_frame);while(old<dt&&!atomic_compare_exchange_weak(&max_frame,&old,dt)){}
  unsigned b=0;uint64_t upper=1;while(upper<dt&&b<31){upper<<=1;++b;}atomic_fetch_add(&buckets[b],1);
 }
}
void ps4java_session_phase(int phase,uint64_t now){
 if(phase==3)atomic_store(&loop,1);
 if(phase==4||phase==8){uint64_t expected=0;atomic_compare_exchange_strong(&title,&expected,now);}
 if(phase==6){uint64_t expected=0;atomic_compare_exchange_strong(&world,&expected,now);atomic_store(&world_seen,1);}
 if(phase==7)atomic_store(&world_cleared,1);
}
int ps4java_session_startup_timeout(uint64_t now){
 uint64_t begun=atomic_load(&start),progress=atomic_load(&last_progress);
 // Responsive startup extends recovery. The render loop permanently disarms forced termination.
 return begun && !atomic_load(&loop) && now>=begun && now-begun>=UINT64_C(900000000) && now>=progress && now-progress>=UINT64_C(120000000);
}
int ps4java_session_stalled(uint64_t now){uint64_t progress=atomic_load(&last_progress);return atomic_load(&loop)&&now>=progress&&now-progress>=UINT64_C(120000000);}
void ps4java_session_stats(Ps4JavaSessionStats* out){
 if(!out)return;memset(out,0,sizeof(*out));
 out->start_us=atomic_load(&start);out->last_progress_us=atomic_load(&last_progress);out->first_frame_us=atomic_load(&first_frame);out->title_us=atomic_load(&title);out->world_us=atomic_load(&world);
 out->frames=atomic_load(&frames);out->intervals=atomic_load(&intervals);out->total_frame_us=atomic_load(&total);out->max_frame_us=atomic_load(&max_frame);
 out->render_loop=atomic_load(&loop);out->world_seen=atomic_load(&world_seen);out->world_cleared=atomic_load(&world_cleared);
 uint64_t counts[32],sum=0;for(unsigned i=0;i<32;++i){counts[i]=atomic_load(&buckets[i]);sum+=counts[i];}
 uint64_t target=sum-sum/20,seen=0;if(sum)for(unsigned i=0;i<32;++i){seen+=counts[i];if(seen>=target){out->p95_frame_upper_us=UINT64_C(1)<<i;break;}}
}
