#include "input_lifecycle.h"
#include <stdio.h>
#include <string.h>
extern int gpu_reference_main(int,char**);
static int closes;
static int open_source(void* p){(void)p;return 0;}
static int close_source(void* p){(void)p;++closes;return 0;}
static int64_t metric(void* p,int n){(void)p;return n;}
static uint64_t now(void* p){(void)p;return 1;}
static int pad(void* p,Ps4JavaPadSample* o){(void)p;memset(o,0,sizeof(*o));return 0;}
static int keyboard(void* p,Ps4JavaKeyboardSample* o){(void)p;memset(o,0,sizeof(*o));return 0;}
static int mouse(void* p,Ps4JavaMouseBatch* o){(void)p;memset(o,0,sizeof(*o));o->received_micros=1;return 0;}
int main(int argc,char** argv){
    Ps4JavaJavaInputSource s={NULL,open_source,close_source,metric,{NULL,pad,now,NULL},{NULL,keyboard,mouse,NULL,now},0};
    if(ps4java_gpu_input_configure(&s)||gpu_reference_main(argc,argv))return 1;
    Ps4JavaGpuInputStats state=ps4java_gpu_input_stats();
    if(!state.active||!state.pending_close||closes){fprintf(stderr,"input handles released while EGL resources retained\n");return 1;}
    puts("{\"status\":\"passed_gpu_cleanup_quarantine_retains_input\",\"consoleTested\":false}");return 0;
}
