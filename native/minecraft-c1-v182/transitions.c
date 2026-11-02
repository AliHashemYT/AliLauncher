#include <jni.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdatomic.h>
#include <errno.h>
#include "../gpu/window-v117/video_trace.h"
extern uint64_t ps4java_profile_clock(void);
#define ROWS 64
typedef struct {uint64_t seq,parent,version,input,requested,assigned,ended,frame,swap,target,ack;int kind,failed;} Row;
static Row rows[ROWS];static uint64_t sequence,request_top,committed,input_us,frame_count,frame_total_us,frame_max_us,overflows,emitted[ROWS],emitted_sequence[ROWS];
static struct {uint64_t seq,begin,before;} frames[16];static unsigned depth;
static atomic_flag lock=ATOMIC_FLAG_INIT;
static void acquire(void){while(atomic_flag_test_and_set_explicit(&lock,memory_order_acquire)){};}
static void release(void){atomic_flag_clear_explicit(&lock,memory_order_release);}
static Row* get(uint64_t id){Row* r=&rows[id%ROWS];return id&&r->seq==id?r:NULL;}
void ps4java_transition_input(void){int saved=errno;uint64_t now=ps4java_profile_clock();acquire();input_us=now;release();errno=saved;}
JNIEXPORT jlong JNICALL Java_org_ps4java_launch_TransitionHooks_screenBegin(JNIEnv* e,jclass c,jint kind){
 (void)e;(void)c;int saved=errno;uint64_t now=ps4java_profile_clock();acquire();uint64_t id=++sequence;Row* r=&rows[id%ROWS];if(r->seq&&r->target&&!r->ack)++overflows;memset(r,0,sizeof(*r));r->seq=id;r->parent=request_top;r->version=1;r->input=input_us;r->requested=now;r->kind=kind;request_top=id;release();errno=saved;return (jlong)id;
}
JNIEXPORT void JNICALL Java_org_ps4java_launch_TransitionHooks_screenAssigned(JNIEnv* e,jclass c){(void)e;(void)c;int saved=errno;uint64_t now=ps4java_profile_clock();acquire();Row* r=get(request_top);if(r){r->assigned=now;committed=r->seq;++r->version;}release();errno=saved;}
JNIEXPORT void JNICALL Java_org_ps4java_launch_TransitionHooks_screenEnd(JNIEnv* e,jclass c,jlong token,jboolean failed){(void)e;(void)c;int saved=errno;uint64_t now=ps4java_profile_clock();acquire();Row* r=get((uint64_t)token);if(r){r->ended=now;r->failed=failed!=0;++r->version;if(request_top==r->seq)request_top=r->parent;}release();errno=saved;}
JNIEXPORT void JNICALL Java_org_ps4java_launch_TransitionHooks_frameBegin(JNIEnv* e,jclass c){(void)e;(void)c;int saved=errno;uint64_t now=ps4java_profile_clock();acquire();if(depth<16){frames[depth].seq=committed;frames[depth].begin=now;frames[depth].before=0;Row* r=get(committed);if(r&&!r->frame){r->frame=now;++r->version;}}else ++overflows;++depth;release();errno=saved;}
JNIEXPORT void JNICALL Java_org_ps4java_launch_TransitionHooks_frameEnd(JNIEnv* e,jclass c){(void)e;(void)c;int saved=errno;uint64_t now=ps4java_profile_clock();acquire();if(depth){--depth;if(depth<16){uint64_t dt=now>=frames[depth].begin?now-frames[depth].begin:0;frame_count++;frame_total_us+=dt;if(dt>frame_max_us)frame_max_us=dt;}}release();errno=saved;}
void ps4java_transition_swap_begin(void){int saved=errno;Ps4JavaGpuVideoStats v={0};ps4java_gpu_video_stats(&v);acquire();if(depth&&depth<=16)frames[depth-1].before=v.submitted;release();errno=saved;}
void ps4java_transition_swap_end(void){
 int saved=errno;uint64_t now=ps4java_profile_clock();Ps4JavaGpuVideoStats v={0};ps4java_gpu_video_stats(&v);acquire();
 if(depth&&depth<=16){Row* r=get(frames[depth-1].seq);if(r&&!r->target&&v.submitted>frames[depth-1].before){r->swap=now;r->target=v.submitted;++r->version;}}
 for(unsigned i=0;i<ROWS;i++){Row* r=&rows[i];if(r->seq&&r->target&&!r->ack&&v.acknowledged>=r->target){r->ack=now;++r->version;}}
 release();errno=saved;
}
void ps4java_transitions_json(FILE* out){
 int saved=errno;Row copy[ROWS];uint64_t count,total,maximum,lost;acquire();memcpy(copy,rows,sizeof(copy));count=frame_count;total=frame_total_us;maximum=frame_max_us;lost=overflows;release();
 fprintf(out,",\"transitionTimings\":{\"frameCalls\":%llu,\"frameBodyWallUsIncludesPresent\":%llu,\"maxFrameBodyWallUs\":%llu,\"overflow\":%llu,\"inputIsLastCallbackCorrelationNotCausality\":true,\"rows\":[",(unsigned long long)count,(unsigned long long)total,(unsigned long long)maximum,(unsigned long long)lost);
 int first=1;for(unsigned i=0;i<ROWS;i++){Row* r=&copy[i];if(!r->seq||(r->seq==emitted_sequence[i]&&r->version==emitted[i]))continue;emitted_sequence[i]=r->seq;emitted[i]=r->version;
  fprintf(out,"%s{\"sequence\":%llu,\"kind\":%d,\"inputCallbackUs\":%llu,\"requestUs\":%llu,\"fieldAssignedUs\":%llu,\"setterEndUs\":%llu,\"firstEligibleFrameStartUs\":%llu,\"firstSwapReturnUs\":%llu,\"submittedFlipTarget\":%llu,\"firstAckObservedUs\":%llu,\"setterFailed\":%s}",first?"":",",(unsigned long long)r->seq,r->kind,(unsigned long long)r->input,(unsigned long long)r->requested,(unsigned long long)r->assigned,(unsigned long long)r->ended,(unsigned long long)r->frame,(unsigned long long)r->swap,(unsigned long long)r->target,(unsigned long long)r->ack,r->failed?"true":"false");first=0;
 }
 fputs("],\"scope\":\"first_ack_observed_for_a_flip_from_a_frame_begun_after_actual_screen_field_assignment;_upper_bound_not_camera_pixel_measurement\"}",out);errno=saved;
}
