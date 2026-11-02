/* Read-only query of the driver-owned VideoOut handle. Never opens another handle. */
#include <stdio.h>
#include <stdint.h>
#include <errno.h>
#include <orbis/VideoOut.h>
#include "../gpu/window-v117/video_trace.h"
void ps4java_output_status_json(FILE* f){
 int saved=errno;Ps4JavaGpuVideoStats s={0};ps4java_gpu_video_stats(&s);
 const uint64_t guard=UINT64_C(0x5ac39d027e1468bf);
 struct {uint64_t a;OrbisVideoOutResolutionStatus value;uint64_t b;} r={guard,{0},guard};
 int code=s.handle>=0?sceVideoOutGetResolutionStatus(s.handle,&r.value):ENODEV;
 int valid=code==0&&r.a==guard&&r.b==guard&&r.value.width>0&&r.value.width<=8192&&r.value.height>0&&r.value.height<=8192;
 fprintf(f,",\"videoOutput\":{\"queryCode\":%d,\"canaries\":%s,\"validSnapshot\":%s,\"scanoutWidth\":%d,\"scanoutHeight\":%d,\"outputWidth\":%u,\"outputHeight\":%u,\"paneWidth\":%u,\"paneHeight\":%u,\"pitchPixels\":%d,\"registeredBuffers\":%d,\"pixelFormat\":%u,\"tiling\":%u,\"openCalls\":%llu,\"successfulOpens\":%llu,\"closeCalls\":%llu,\"successfulCloses\":%llu,\"registrationFailures\":%llu,\"submittedFlips\":%llu,\"acknowledgedFlips\":%llu,\"lastNativeCode\":%d,\"pendingFlips\":%d,\"scope\":\"existing_driver_handle_snapshot_no_mode_change\"}",code,r.a==guard&&r.b==guard?"true":"false",valid?"true":"false",s.width,s.height,valid?r.value.width:0,valid?r.value.height:0,valid?r.value.paneWidth:0,valid?r.value.paneHeight:0,s.pitch,s.buffers,(unsigned)s.format,(unsigned)s.tiling,(unsigned long long)s.open_calls,(unsigned long long)s.opened,(unsigned long long)s.close_calls,(unsigned long long)s.closed,(unsigned long long)s.registration_failures,(unsigned long long)s.submitted,(unsigned long long)s.acknowledged,s.last_code,s.last_pending);errno=saved;
}
