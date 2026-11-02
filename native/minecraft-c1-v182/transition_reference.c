#include <assert.h>
#include <stdlib.h>
#include "transitions.c"
static uint64_t tick;static Ps4JavaGpuVideoStats video;
uint64_t ps4java_profile_clock(void){return ++tick;}
void ps4java_gpu_video_stats(Ps4JavaGpuVideoStats* out){*out=video;}
static jlong begin(int kind){errno=E2BIG;jlong id=Java_org_ps4java_launch_TransitionHooks_screenBegin(0,0,kind);assert(errno==E2BIG);return id;}
static void assigned(void){Java_org_ps4java_launch_TransitionHooks_screenAssigned(0,0);}
static void end(jlong id,int failed){Java_org_ps4java_launch_TransitionHooks_screenEnd(0,0,id,failed);}
static void frame(void){Java_org_ps4java_launch_TransitionHooks_frameBegin(0,0);ps4java_transition_swap_begin();++video.submitted;ps4java_transition_swap_end();Java_org_ps4java_launch_TransitionHooks_frameEnd(0,0);}
int main(void){
 ps4java_transition_input();jlong id=begin(2);assigned();end(id,0);frame();Row* r=get(id);assert(r&&r->input&&r->assigned>r->requested&&r->frame>r->ended&&r->target==1&&!r->ack);
 video.acknowledged=1;ps4java_transition_swap_end();assert(r->ack>r->swap);
 jlong outer=begin(1),inner=begin(3);assigned();end(inner,0);assert(request_top==(uint64_t)outer&&committed==(uint64_t)inner);end(outer,1);assert(request_top==0&&get(outer)->failed==1);frame();assert(get(inner)->frame&&get(inner)->target==2&&!get(outer)->frame);
 // A screen assigned during an existing frame must wait for the next eligible frame.
 Java_org_ps4java_launch_TransitionHooks_frameBegin(0,0);jlong late=begin(4);assigned();end(late,0);ps4java_transition_swap_begin();++video.submitted;ps4java_transition_swap_end();assert(!get(late)->target);Java_org_ps4java_launch_TransitionHooks_frameEnd(0,0);frame();assert(get(late)->target==4);
 FILE* f=tmpfile();assert(f);fputs("{\"ok\":true",f);ps4java_transitions_json(f);fputs("}",f);fflush(f);rewind(f);char json[32768];size_t n=fread(json,1,sizeof(json)-1,f);json[n]=0;assert(strstr(json,"\"submittedFlipTarget\":4")&&strstr(json,"\"firstAckObservedUs\":0"));fclose(f);
 uint64_t old=sequence;for(unsigned i=0;i<ROWS;i++){jlong q=begin(7);end(q,0);}assert(!get(old));f=tmpfile();assert(f);ps4java_transitions_json(f);fflush(f);assert(ftell(f)>1000);fclose(f);
 for(int i=0;i<20;i++)Java_org_ps4java_launch_TransitionHooks_frameBegin(0,0);for(int i=0;i<20;i++)Java_org_ps4java_launch_TransitionHooks_frameEnd(0,0);assert(depth==0&&overflows>=4);puts("TRANSITION_REFERENCE_PASS nested_failed_setter_pending_ack_frame_eligibility_wraparound_depth_errno");return 0;
}
