/* Invoke the previously verified Java bootstrap/GL session through real JNI. */
#include "../../openjdk/zero_bootstrap_probe.h"
#include "../../lwjgl/opengl/gl_runner.h"
#include <errno.h>
extern Ps4JavaGLReport ps4jvm_java_gl_report;
extern "C" void ps4java_gpu_java_stage(const char*);
static Ps4jvmZeroBootstrapReport report;
extern "C" int ps4java_gpu_java_probe(void){
    ps4java_gpu_java_stage("Native GPU Java bootstrap begin");
    int code=ps4jvm_zero_bootstrap_probe(&report,ps4java_gpu_java_stage);
    ps4java_gpu_java_stage("Native GPU Java bootstrap returned");return code;
}
extern "C" int ps4java_gpu_java_verified(void){
    const Ps4LwjglJavaReport& gl=ps4jvm_java_gl_report.invocation;
    return !report.code && report.create_returned && !report.create_code && report.vm_present && report.env_present &&
        report.java_executed && report.destroy_attempted && report.destroy_returned && !report.destroy_code &&
        ps4jvm_java_gl_report.fixtures_verified && !gl.code && gl.call_attempted && gl.call_returned &&
        gl.result==511 && gl.input_verified && gl.frame_pushed && gl.frame_popped;
}
extern "C" void ps4java_gpu_java_json(FILE* out){
    const Ps4LwjglJavaReport& gl=ps4jvm_java_gl_report.invocation;
    fprintf(out,",\"javaGpu\":{\"code\":%d,\"vmCreateReturned\":%s,\"vmCreateCode\":%d,\"vmPresent\":%s,\"envPresent\":%s,\"javaExecuted\":%s,\"destroyAttempted\":%s,\"destroyReturned\":%s,\"destroyCode\":%d,\"glCode\":%d,\"glStage\":%d,\"glExceptionStage\":%d,\"glInputVerified\":%s,\"glFixturesVerified\":%s,\"glCallAttempted\":%s,\"glCallReturned\":%s,\"glResult\":%d,\"glLocalFramePushed\":%s,\"glLocalFramePopped\":%s}",
        report.code,report.create_returned?"true":"false",report.create_code,report.vm_present?"true":"false",report.env_present?"true":"false",
        report.java_executed?"true":"false",report.destroy_attempted?"true":"false",report.destroy_returned?"true":"false",report.destroy_code,
        gl.code,gl.stage,gl.exception_stage,gl.input_verified?"true":"false",ps4jvm_java_gl_report.fixtures_verified?"true":"false",
        gl.call_attempted?"true":"false",gl.call_returned?"true":"false",gl.result,gl.frame_pushed?"true":"false",gl.frame_popped?"true":"false");
}
