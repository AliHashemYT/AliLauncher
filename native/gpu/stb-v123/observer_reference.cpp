/* Actual observer source, supplied JNI/EGL/video values; no console or real GPU evidence. */
#include <algorithm>
#include <array>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include "stb_session.cpp"

struct Trace {std::string operation;int phase,code;};
static std::vector<Trace> traces;
static Ps4JavaGpuVideoStats supplied_video;
static EGLContext supplied_context;
static int quarantine,wait_code,release_result,proc_present,push_code,register_code,array_length;
static bool exception_pending,popped,fail_class,fail_method,fail_string,fail_pointer,fail_run,fail_phase;
static const char* supplied_renderer;
static const char* default_renderer="zink Vulkan 1.3(Liverpool (MESA_RADV))";
static const char* atlas_hash="8ddd7e6a71f300f5f511f52ddf1f861242ee5be52d5b0549cb40d8fdba0a08c6";
static const char* canvas_hash="a71c97c010c807b088af40bdc807e592168e14d46eeccd8669a0c82b9d84bb27";
static const char* supplied_atlas;
static const char* supplied_canvas;
static const char* exception_name="java.lang.InternalError";
static const char* exception_message="Error loading java.security file";
static jint supplied_statistics[8];
static int checks,cases;
static JNINativeInterface_ table;
static JNIEnv_ supplied_env={&table};
static JNIEnv* env=&supplied_env;
struct Buffer {jlong capacity;unsigned char* address;};
static std::array<unsigned char,32> bytes;
static Buffer buffer;
static jobject object(){return reinterpret_cast<jobject>(&buffer);}
static void require(bool value,const char* message){++checks;if(!value){fprintf(stderr,"OBSERVER_REFERENCE_FAILURE %s\n",message);std::exit(1);}}
extern "C" void ps4java_gpu_trace(const char* operation,int phase,int code){traces.push_back({operation,phase,code});}
extern "C" int ps4java_gpu_glfw_quarantined(void){return quarantine;}
extern "C" void ps4java_gpu_video_reset(void){supplied_video={};supplied_video.handle=-1;}
extern "C" void ps4java_gpu_video_stats(Ps4JavaGpuVideoStats* output){*output=supplied_video;}
extern "C" int ps4java_gpu_video_wait(unsigned expected){if(wait_code)return wait_code;supplied_video.submitted=expected;supplied_video.acknowledged=expected;supplied_video.last_submitted=expected;supplied_video.last_acknowledged=expected;return 0;}
extern "C" EGLContext eglGetCurrentContext(void){return supplied_context;}
extern "C" EGLBoolean eglReleaseThread(void){return release_result;}
static const unsigned char* string_query(unsigned name){require(name==0x1f01,"native renderer GLenum");return reinterpret_cast<const unsigned char*>(supplied_renderer);}
extern "C" __eglMustCastToProperFunctionPointerType eglGetProcAddress(const char* name){require(!strcmp(name,"glGetString"),"native renderer query name");return proc_present?reinterpret_cast<__eglMustCastToProperFunctionPointerType>(&string_query):nullptr;}
static jlong JNICALL capacity(JNIEnv*,jobject value){return reinterpret_cast<Buffer*>(value)->capacity;}
static void* JNICALL address(JNIEnv*,jobject value){return fail_pointer?nullptr:reinterpret_cast<Buffer*>(value)->address;}
static jint JNICALL push(JNIEnv*,jint count){require(count>=16,"bounded local frame capacity");return push_code;}
static jobject JNICALL pop(JNIEnv*,jobject value){require(!value,"pop does not leak a reference");popped=true;return nullptr;}
static jclass JNICALL find_class(JNIEnv*,const char* name){if(!strcmp(name,"java/lang/Class"))return reinterpret_cast<jclass>(3);require(!strcmp(name,"org/lwjgl/stb/gpu/Ps4JavaGpuStbSession"),"exact joined worker class");return fail_class?nullptr:reinterpret_cast<jclass>(1);}
static jthrowable JNICALL exception_occurred(JNIEnv*){return reinterpret_cast<jthrowable>(7);}
static jclass JNICALL object_class(JNIEnv*,jobject){return reinterpret_cast<jclass>(8);}
static jmethodID JNICALL instance_method(JNIEnv*,jclass,const char* name,const char* signature){require(!strcmp(signature,"()Ljava/lang/String;"),"bounded diagnostic descriptor");return reinterpret_cast<jmethodID>(!strcmp(name,"getName")?901:902);}
static jobject JNICALL instance_call(JNIEnv*,jobject,jmethodID id,va_list){return reinterpret_cast<jobject>(const_cast<char*>(id==reinterpret_cast<jmethodID>(901)?exception_name:exception_message));}
static jboolean JNICALL exception_check(JNIEnv*){return exception_pending;}
static void JNICALL exception_describe(JNIEnv*){}
static void JNICALL exception_clear(JNIEnv*){exception_pending=false;}
static jint JNICALL register_natives(JNIEnv*,jclass,const JNINativeMethod* methods,jint count){require(count==1&&!strcmp(methods[0].name,"observe")&&!strcmp(methods[0].signature,"(ILjava/nio/ByteBuffer;)I")&&methods[0].fnPtr==reinterpret_cast<void*>(&observe),"actual native observer registration");return register_code;}
static jmethodID JNICALL method(JNIEnv*,jclass,const char* name,const char* signature){
    if(fail_method)return nullptr;
    if(!strcmp(name,"run")){require(!strcmp(signature,"(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I"),"exact five-JAR run descriptor");return reinterpret_cast<jmethodID>(1);}
    if(!strcmp(name,"statistics")){require(!strcmp(signature,"()[I"),"statistics descriptor");return reinterpret_cast<jmethodID>(2);}
    if(!strcmp(name,"atlasSha256")){require(!strcmp(signature,"()Ljava/lang/String;"),"atlas hash descriptor");return reinterpret_cast<jmethodID>(3);}
    if(!strcmp(name,"canvasSha256")){require(!strcmp(signature,"()Ljava/lang/String;"),"canvas hash descriptor");return reinterpret_cast<jmethodID>(4);}
    require(false,"unknown requested Java method");return nullptr;
}
static jstring JNICALL new_string(JNIEnv*,const char* value){return fail_string?nullptr:reinterpret_cast<jstring>(const_cast<char*>(value));}
static void pixels(int frame){
    bytes.fill(0);uint64_t canary=UINT64_C(0x634ca7296429558c);memcpy(bytes.data(),&canary,8);memcpy(bytes.data()+24,&canary,8);
    const unsigned char expected[2][16]={{255,0,0,255,0,255,0,255,0,0,255,255,255,255,255,255},{10,22,36,255,80,255,190,255,80,255,190,255,255,0,0,255}};
    memcpy(bytes.data()+8,expected[frame],16);buffer={32,bytes.data()};
}
static void opened(){supplied_video.opened=1;supplied_video.handle=7;supplied_video.registered=1;supplied_video.width=1280;supplied_video.height=720;supplied_video.pitch=1280;supplied_video.buffers=3;supplied_video.format=(int)0x80002200;supplied_video.tiling=1;}
static void closed(){supplied_context=EGL_NO_CONTEXT;supplied_video.closed=1;supplied_video.handle=-1;}
static void begin(){require(observe(env,nullptr,0,nullptr)==0,"valid phase0");opened();require(observe(env,nullptr,1,nullptr)==0,"valid phase1");supplied_context=reinterpret_cast<EGLContext>(1);pixels(0);}
static void render(){require(observe(env,nullptr,2,object())==0,"valid PNG phase");pixels(1);require(observe(env,nullptr,3,object())==0,"valid font phase");closed();}
static jint JNICALL call_run(JNIEnv*,jclass,jmethodID id,va_list args){
    require(id==reinterpret_cast<jmethodID>(1),"run invocation method");
    const char* names[]={"/app0/runtime/lwjgl-orbis-core-3.3.1.jar","/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar","/app0/runtime/lwjgl-opengl-3.3.1.jar","/app0/runtime/lwjgl-orbis-stb-3.3.1.jar","/app0/runtime/ps4-java-gpu-stb.jar"};
    for(const char* name:names){auto argument=va_arg(args,jstring);require(argument&&!strcmp(reinterpret_cast<const char*>(argument),name),"exact native run JAR argument");}
    if(fail_run)return -1;begin();render();if(!fail_phase)require(observe(env,nullptr,4,nullptr)==0,"valid close phase");return 511;
}
static jobject JNICALL call_object(JNIEnv*,jclass,jmethodID id,va_list){
    if(id==reinterpret_cast<jmethodID>(2))return reinterpret_cast<jobject>(supplied_statistics);
    if(id==reinterpret_cast<jmethodID>(3))return reinterpret_cast<jobject>(const_cast<char*>(supplied_atlas));
    if(id==reinterpret_cast<jmethodID>(4))return reinterpret_cast<jobject>(const_cast<char*>(supplied_canvas));
    require(false,"unknown object method");return nullptr;
}
static jsize JNICALL length(JNIEnv*,jarray value){require(value==reinterpret_cast<jarray>(supplied_statistics),"statistics exact array");return array_length;}
static void JNICALL region(JNIEnv*,jintArray value,jsize start,jsize count,jint* out){require(value==reinterpret_cast<jintArray>(supplied_statistics)&&start==0&&count==8,"bounded statistics copy");memcpy(out,supplied_statistics,8*sizeof(jint));}
static jsize JNICALL string_length(JNIEnv*,jstring value){return (jsize)strlen(reinterpret_cast<const char*>(value));}
static const char* JNICALL utf_chars(JNIEnv*,jstring value,jboolean*){return reinterpret_cast<const char*>(value);}
static void JNICALL release_chars(JNIEnv*,jstring value,const char* text){require(reinterpret_cast<const char*>(value)==text,"hash UTF chars released");}
static void reset(){
    report=decltype(report){};traces.clear();ps4java_gpu_video_reset();supplied_context=EGL_NO_CONTEXT;
    quarantine=wait_code=push_code=register_code=0;release_result=proc_present=1;array_length=8;exception_pending=popped=fail_class=fail_method=fail_string=fail_pointer=fail_run=fail_phase=false;
    supplied_renderer=default_renderer;supplied_atlas=atlas_hash;supplied_canvas=canvas_hash;
    const jint stats[]={1,1,1,1,15089,10298,95,350};memcpy(supplied_statistics,stats,sizeof(stats));pixels(0);
}
template<typename Mutation> static void rejected_frame(const char* name,Mutation mutation){reset();begin();mutation();require(observe(env,nullptr,2,object())!=0,name);require(report.phase==1&&!report.guards&&!ps4java_gpu_java_stb_verified(),"rejected frame does not advance");++cases;}
template<typename Mutation> static void rejected_close(const char* name,Mutation mutation){reset();begin();render();mutation();require(observe(env,nullptr,4,nullptr)!=0,name);require(report.phase==3&&!ps4java_gpu_java_stb_verified(),"rejected close does not verify");++cases;}
template<typename Mutation> static void rejected_invoke(const char* name,Mutation mutation){reset();mutation();require(ps4java_gpu_java_stb(env)!=0&&!ps4java_gpu_java_stb_verified(),name);require(popped==(push_code==0),"local frame balance on invocation failure");++cases;}
int main(int argc,char** argv){
    require(argc==2,"reference output JSON path");
    table.GetDirectBufferCapacity=capacity;table.GetDirectBufferAddress=address;table.PushLocalFrame=push;table.PopLocalFrame=pop;table.FindClass=find_class;table.ExceptionCheck=exception_check;table.ExceptionDescribe=exception_describe;table.ExceptionClear=exception_clear;table.RegisterNatives=register_natives;table.GetStaticMethodID=method;table.NewStringUTF=new_string;table.CallStaticIntMethodV=call_run;table.CallStaticObjectMethodV=call_object;table.GetArrayLength=length;table.GetIntArrayRegion=region;table.GetStringLength=string_length;table.GetStringUTFChars=utf_chars;table.ReleaseStringUTFChars=release_chars;
    table.ExceptionOccurred=exception_occurred;table.GetObjectClass=object_class;table.GetMethodID=instance_method;table.CallObjectMethodV=instance_call;
    reset();require(observe(env,nullptr,1,nullptr)==EINVAL,"out-of-order phase");++cases;
    reset();require(observe(env,nullptr,-1,nullptr)==EINVAL&&observe(env,nullptr,5,nullptr)==EINVAL,"phase bounds");++cases;
    reset();require(observe(env,nullptr,0,object())==EINVAL,"begin rejects buffer");++cases;
    for(int mode=0;mode<6;mode++){reset();if(mode==0)quarantine=1;if(mode==1)supplied_context=reinterpret_cast<EGLContext>(1);if(mode==2)supplied_video.handle=7;if(mode==3)supplied_video.last_pending=1;if(mode==4)supplied_video.errors=1;if(mode==5)supplied_video.opened=1;require(observe(env,nullptr,0,nullptr)!=0,"dirty prior region rejected");++cases;}
    reset();require(observe(env,nullptr,0,nullptr)==0,"begin beforebadinitialflip");require(observe(env,nullptr,1,object())==EINVAL,"initial flip rejects buffer");wait_code=ETIMEDOUT;require(observe(env,nullptr,1,nullptr)==ETIMEDOUT,"initial flip timeout");cases+=2;
    reset();begin();require(observe(env,nullptr,2,nullptr)==EINVAL,"missing frame buffer");++cases;
    rejected_frame("31B buffer rejected",[]{buffer.capacity=31;});rejected_frame("33B buffer rejected",[]{buffer.capacity=33;});rejected_frame("non-direct buffer rejected",[]{buffer.capacity=-1;});rejected_frame("null pointer rejected",[]{fail_pointer=true;});
    rejected_frame("prefix canary rejected",[]{bytes[0]^=1;});rejected_frame("suffix canary rejected",[]{bytes[31]^=1;});rejected_frame("wrong texture sample rejected",[]{bytes[9]^=1;});rejected_frame("no context rejected",[]{supplied_context=EGL_NO_CONTEXT;});
    rejected_frame("missing gl query rejected",[]{proc_present=0;});rejected_frame("null renderer rejected",[]{supplied_renderer=nullptr;});rejected_frame("software renderer rejected",[]{supplied_renderer="zink Vulkan Liverpool MESA_RADV softpipe";});rejected_frame("wrong renderer rejected",[]{supplied_renderer="Mesa GPU";});rejected_frame("GPU flip timeout rejected",[]{wait_code=ETIMEDOUT;});
    reset();begin();require(observe(env,nullptr,2,object())==0,"PNG before renderer mismatch");pixels(1);supplied_renderer="zink Vulkan 1.4(Liverpool (MESA_RADV))";require(observe(env,nullptr,3,object())==EPROTO,"renderer changes rejected");++cases;
    reset();begin();render();require(observe(env,nullptr,4,object())==EPROTO,"close buffer rejected");++cases;
    rejected_close("context stillcurrent",[]{supplied_context=reinterpret_cast<EGLContext>(1);});rejected_close("backend quarantined",[]{quarantine=1;});rejected_close("egl thread release failed",[]{release_result=0;});rejected_close("excess flips",[]{supplied_video.submitted=4;});rejected_close("missing acknowledgement",[]{supplied_video.acknowledged=2;});rejected_close("pendingflip",[]{supplied_video.last_pending=1;});rejected_close("videoerrors",[]{supplied_video.errors=1;});rejected_close("unclosedhandle",[]{supplied_video.handle=7;});rejected_close("unbalancedopen",[]{supplied_video.closed=0;});rejected_close("wrong dimensions",[]{supplied_video.width=640;});rejected_close("insufficientbuffers",[]{supplied_video.buffers=1;});rejected_close("excessbuffers",[]{supplied_video.buffers=17;});rejected_close("wrongformat",[]{supplied_video.format=0;});rejected_close("wrongtiling",[]{supplied_video.tiling=0;});rejected_close("badregistrationretry",[]{supplied_video.registration_failures=2;});
    rejected_invoke("PushLocalFrame failure",[]{push_code=JNI_ERR;});rejected_invoke("FindClass failure",[]{fail_class=true;});rejected_invoke("registration failure",[]{register_code=JNI_ERR;});rejected_invoke("method lookup failure",[]{fail_method=true;});rejected_invoke("JAR string allocation failure",[]{fail_string=true;});rejected_invoke("pending Java exception",[]{exception_pending=true;});rejected_invoke("Java method failure",[]{fail_run=true;});rejected_invoke("missing closed phase",[]{fail_phase=true;});
    rejected_invoke("wrong stats length",[]{array_length=7;});rejected_invoke("unfreed decoded image",[]{supplied_statistics[1]=0;});rejected_invoke("unclosed font pack",[]{supplied_statistics[3]=0;});rejected_invoke("empty font raster",[]{supplied_statistics[4]=0;});rejected_invoke("no antialiasing",[]{supplied_statistics[5]=0;});rejected_invoke("wrong glyph count",[]{supplied_statistics[6]=94;});rejected_invoke("incomplete checks",[]{supplied_statistics[7]=199;});rejected_invoke("invalid hash length",[]{supplied_atlas="bad";});rejected_invoke("invalid hash alphabet",[]{supplied_canvas="g71c97c010c807b088af40bdc807e592168e14d46eeccd8669a0c82b9d84bb27";});
    reset();exception_pending=true;require(ps4java_gpu_java_stb(env)!=0&&report.exception_cleared&&!strcmp(report.exception_type,"java.lang.InternalError")&&report.exception_hint==1,"missing security exception captured");++cases;
    reset();exception_pending=true;exception_message="private arbitrary exception contents";require(ps4java_gpu_java_stb(env)!=0&&report.exception_hint==0,"unrecognized exception message not exported");++cases;
    reset();exception_pending=true;exception_name="java.lang.Error\"unsafe";require(ps4java_gpu_java_stb(env)!=0&&!strcmp(report.exception_type,"java.lang.Error"),"exception type stops before unsafe JSON characters");++cases;
    reset();require(ps4java_gpu_java_stb(env)==0&&ps4java_gpu_java_stb_verified()&&popped,"supplied complete observer acceptance");require(report.frames==2&&report.guards&&report.renderer_checked&&report.video.acknowledged==3,"supplied complete counters");++cases;
    FILE* output=fopen(argv[1],"wb");require(output!=nullptr,"open observer fragment");fputs("{\"referenceOnly\":true",output);ps4java_gpu_java_stb_json(output);fputs("}\n",output);require(!fclose(output),"close observer fragment");
    require(traces.size()==7,"exact invocation/phase/return trace count");for(int i=0;i<5;i++)require(traces[i+1].operation=="java-stb-phase"&&traces[i+1].phase==i&&!traces[i+1].code,"ordered successful observer phases");
    printf("STB_OBSERVER_REFERENCE_PASS cases=%d checks=%d suppliedJni=true actualJava=false actualGpu=false\n",cases,checks);return 0;
}
