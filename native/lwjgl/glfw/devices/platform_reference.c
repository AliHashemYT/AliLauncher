/* Supplied kernel results for failure-path checks; not console execution. */
#include "orbis_video_consumer.h"
#include "orbis_pad_source.h"
#include "clock_reference_api.h"
#include <orbis/VideoOut.h>
#include <orbis/Pad.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
static int checks,submit_code,status_code,timeout,backwards,pad_code;
static unsigned sleeps,submits;
static uint64_t micros;
static int64_t submitted;
static OrbisPadData pad;
static void require(int value,const char* name){++checks;if(!value){fprintf(stderr,"FAIL %s\n",name);exit(1);}}
uint64_t sceKernelGetProcessTime(void){return micros;}
int32_t sceKernelUsleep(uint32_t value){++sleeps;if(backwards)micros=0;else micros+=value;return 0;}
int32_t sceVideoOutSubmitFlip(int32_t handle,int32_t index,uint32_t type,int64_t id){
    require(handle==7 && (index==0 || index==1) && type==ORBIS_VIDEO_OUT_FLIP_VSYNC && id>=1,"submit arguments");
    ++submits;if(submit_code)return submit_code;submitted=id;return 0;
}
int32_t sceVideoOutGetFlipStatus(int32_t handle,OrbisVideoOutFlipStatus* status){
    require(handle==7,"status handle");if(status_code)return status_code;
    memset(status,0,sizeof(*status));if(!timeout && sleeps)status->flipArg=submitted;return 0;
}
int32_t scePadReadState(int32_t handle,OrbisPadData* out){require(handle==9,"Pad source handle");if(pad_code)return pad_code;*out=pad;return 0;}
static void reset_driver(void){submit_code=status_code=timeout=backwards=pad_code=0;sleeps=submits=0;submitted=0;micros=1000;memset(&pad,0,sizeof(pad));}
int main(void){
    uint8_t green[]={0,255,0,255},red[]={255,0,0,255};uint32_t a[8],b[8];
    reset_driver();for(int i=0;i<8;++i)a[i]=b[i]=0x12345678;
    Ps4JavaVideoConsumer video={7,2,2,2,0,{a,b},8,1,0,0};
    require(ps4java_glfw_present_orbis(NULL,green,4,1,1)==EINVAL,"null VideoOut consumer");
    require(ps4java_glfw_present_orbis(&video,green,3,1,1)==EINVAL && submits==0,"invalid source no submission");
    require(ps4java_glfw_present_orbis(&video,green,4,1,1)==0,"successful flip");
    require(sleeps==1 && submitted==1 && video.current_buffer==1 && video.pending_flip_id==0 && video.completed_frames==1,"zero initial flip does not complete id one");
    for(int i=0;i<4;++i)require(a[i]==0xff00ff00 && b[i]==0x12345678,"correct owned buffer");
    require(a[4]==0x12345678,"VideoOut copy canary");
    submit_code=-EIO;require(ps4java_glfw_present_orbis(&video,red,4,1,1)==-EIO && video.pending_flip_id==0 && video.current_buffer==1,"submit failure preserves buffer ownership");
    reset_driver();video=(Ps4JavaVideoConsumer){7,2,2,2,0,{a,b},8,1,0,0};status_code=-EIO;
    require(ps4java_glfw_present_orbis(&video,green,4,1,1)==-EIO && video.pending_flip_id==1,"status failure preserves pending flip");
    require(ps4java_glfw_present_orbis(&video,red,4,1,1)==-EIO && submits==1 && a[0]==0xff00ff00,"never overwrite pending buffer");
    reset_driver();video=(Ps4JavaVideoConsumer){7,2,2,2,0,{a,b},8,1,0,0};timeout=1;
    require(ps4java_glfw_present_orbis(&video,green,4,1,1)==ETIMEDOUT && sleeps<=2000 && video.current_buffer==0 && video.pending_flip_id==1,"finite timeout preserves pending ownership");
    timeout=0;
    require(ps4java_glfw_present_orbis(&video,red,4,1,1)==0 && submits==2 && video.completed_frames==2 && video.current_buffer==0,"late completion then next flip");
    require(a[0]==0xff00ff00 && b[0]==0xffff0000,"late recovery copies next buffer only");
    reset_driver();video=(Ps4JavaVideoConsumer){7,2,2,2,0,{a,b},8,1,0,0};timeout=backwards=1;
    require(ps4java_glfw_present_orbis(&video,red,4,1,1)==EIO && sleeps==1 && video.pending_flip_id==1,"backwards clock stops wait");
    reset_driver();video=(Ps4JavaVideoConsumer){7,2,2,2,0,{a,b},8,0,0,0};
    require(ps4java_glfw_present_orbis(&video,red,4,1,1)==EINVAL && submits==0,"zero flip id rejected");
    video.next_flip_id=INT64_MAX;require(ps4java_glfw_present_orbis(&video,red,4,1,1)==EINVAL,"flip id overflow rejected");
    Ps4JavaPadSample output;int handle=9;
    require(ps4java_glfw_read_orbis_pad(NULL,&output)==EINVAL,"missing Pad handle");
    handle=-1;require(ps4java_glfw_read_orbis_pad(&handle,&output)==ENODEV,"invalid Pad handle");handle=9;
    pad.connected=1;pad.buttons=ORBIS_PAD_BUTTON_CROSS;pad.leftStick.x=123;pad.leftStick.y=134;
    pad.rightStick.x=125;pad.rightStick.y=136;pad.analogButtons.l2=55;pad.analogButtons.r2=77;
    require(ps4java_glfw_read_orbis_pad(&handle,&output)==0 && output.connected==1 && output.buttons==ORBIS_PAD_BUTTON_CROSS,"actual Pad struct conversion");
    require(output.sticks[0]==123 && output.sticks[1]==134 && output.sticks[2]==125 && output.sticks[3]==136 && output.triggers[0]==55 && output.triggers[1]==77,"all sticks and triggers preserved");
    require(output.received_micros==micros,"sample receive clock");
    pad.connected=0;require(ps4java_glfw_read_orbis_pad(&handle,&output)==0 && !output.connected,"native disconnect converted");
    pad_code=-EIO;require(ps4java_glfw_read_orbis_pad(&handle,&output)==-EIO && !output.connected && output.buttons==0,"native error leaves no held input");
    printf("GLFW_PLATFORM_REFERENCE_PASS checks=%d physicalPad=0 videoOut=0\n",checks);return 0;
}
