/* Native EGL window -> kopper -> real WSI/VideoOut. No software fallback. */
#include "window.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <EGL/eglmesaext.h>
#define GLFW_INCLUDE_NONE
#define GLFW_EXPOSE_NATIVE_EGL
#include <GLFW/glfw3.h>
#include <GLFW/glfw3native.h>
extern int ps4java_gpu_glfw_quarantined(void);
extern void ps4java_gpu_trace(const char*,int,int);
static void glfw_error(int code,const char* text){(void)text;ps4java_gpu_trace("window-glfw-error",0,code);}
#include <GL/glcorearb.h>
#include <orbis/libkernel.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include "../egl-v109/gl_api.h"
extern void ps4java_gpu_trace(const char*,int,int);
static int fence(void){
    GLsync sync=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);if(!sync)return EIO;
    uint64_t start=sceKernelGetProcessTime();int code=ETIMEDOUT;
    for(unsigned i=0;i<2000;++i){GLenum value=glClientWaitSync(sync,GL_SYNC_FLUSH_COMMANDS_BIT,UINT64_C(1000000));
        if(value==GL_ALREADY_SIGNALED||value==GL_CONDITION_SATISFIED){code=0;break;}if(value==GL_WAIT_FAILED){code=EIO;break;}
        uint64_t now=sceKernelGetProcessTime();if(now<start){code=EIO;break;}if(now-start>=UINT64_C(2000000))break;}
    if(!code)glDeleteSync(sync);return code;
}
static GLuint shader(GLenum type,const char* text,Ps4JavaGpuWindowReport* r){
    GLuint id=glCreateShader(type);if(!id)return 0;glShaderSource(id,1,&text,NULL);glCompileShader(id);
    GLint ok=0;glGetShaderiv(id,GL_COMPILE_STATUS,&ok);if(!ok){glGetShaderInfoLog(id,sizeof(r->diagnostic),NULL,r->diagnostic);glDeleteShader(id);return 0;}return id;
}
int ps4java_gpu_window_verified(const Ps4JavaGpuWindowReport* r){
    const Ps4JavaGpuVideoStats* v=&r->video;
    return r->attempted&&!r->code&&r->stage==6&&r->context_created&&r->surface_created&&r->native_renderer&&r->shaders_linked&&
        r->frames_drawn==4&&r->frames_presented==4&&r->guards&&r->cleanup_complete&&r->width==1280&&r->height==720&&
        r->egl_error==EGL_SUCCESS&&!r->gl_error&&v->registered>=1&&v->width==1280&&v->height==720&&v->pitch>=1280&&
        v->buffers>=2&&v->buffers<=16&&v->format==(int)0x80002200&&v->tiling==1&&v->submitted==5&&v->acknowledged==5&&
        v->last_submitted==v->last_acknowledged&&v->last_submitted==5&&!v->last_pending&&v->registration_failures>=0&&v->registration_failures<=1&&v->opened==v->closed&&v->opened==1+v->registration_failures&&v->handle==-1&&!v->errors;
}
int ps4java_gpu_window_probe(Ps4JavaGpuWindowReport* r){
    if(!r)return EINVAL;memset(r,0,sizeof(*r));r->attempted=1;ps4java_gpu_video_reset();
    EGLDisplay display=EGL_NO_DISPLAY;EGLContext context=EGL_NO_CONTEXT;EGLSurface surface=EGL_NO_SURFACE;
    int initialized=0,current=0,in_flight=0,code=0;GLFWwindow* window=NULL;
    GLuint vertex=0,fragment=0,program=0,vao=0,vbo=0,ebo=0,texture=0;
    const char* reject[]={"ORBIS_WSI_NO_COPY","ORBIS_WSI_POISON","ORBIS_WSI_FAIL_FLIP","ORBIS_WSI_DUMP_BAR","ORBIS_RASTER_AB","ORBIS_SUBMIT_DONE"};
    for(unsigned i=0;i<sizeof(reject)/sizeof(reject[0]);++i)if(getenv(reject[i])){code=EINVAL;goto cleanup;}
    if(setenv("ORBIS_EGL_MODE","1280x720",1)||setenv("ORBIS_WSI_NO_DEFER","1",1)){code=EIO;goto cleanup;}
    r->stage=1;ps4java_gpu_trace("window-egl-display",1,0);
    glfwSetErrorCallback(glfw_error);if(!glfwInit()){code=ENODEV;goto cleanup;}initialized=1;
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
    glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
    ps4java_gpu_trace("window-egl-create-surface",2,0);
    window=glfwCreateWindow(1280,720,"PS4 Java GPU GLFW",NULL,NULL);if(!window){code=ENOTSUP;goto cleanup;}
    r->context_created=1;r->surface_created=1;
    display=glfwGetEGLDisplay();context=glfwGetEGLContext(window);surface=glfwGetEGLSurface(window);
    if(display==EGL_NO_DISPLAY||context==EGL_NO_CONTEXT||surface==EGL_NO_SURFACE){code=EPROTO;goto cleanup;}
    ps4java_gpu_trace("window-egl-surface-created",2,0);
    /* Genuine upstream GLFW clears and swaps the initial framebuffer. Keep
     * that real flip in the evidence; the four sampled frames follow it. */
    in_flight=1;code=ps4java_gpu_video_wait(1);if(code)goto cleanup;in_flight=0;
    ps4java_gpu_trace("glfw-initial-window-flip-acknowledged",2,0);
    ps4java_gpu_trace("window-before-make-current",2,0);glfwMakeContextCurrent(window);
    if(glfwGetCurrentContext()!=window){code=EIO;goto cleanup;}current=1;ps4java_gpu_trace("window-after-make-current",2,0);
    if(eglGetCurrentContext()!=context||eglGetCurrentDisplay()!=display||eglGetCurrentSurface(EGL_DRAW)!=surface||eglGetCurrentSurface(EGL_READ)!=surface||
       !eglQuerySurface(display,surface,EGL_WIDTH,&r->width)||!eglQuerySurface(display,surface,EGL_HEIGHT,&r->height)||r->width!=1280||r->height!=720){code=EPROTO;goto cleanup;}
    ps4java_gpu_trace("window-current-size-validated",2,0);glfwSwapInterval(1);if(glfwGetError(NULL)!=GLFW_NO_ERROR){code=EIO;goto cleanup;}
    ps4java_gpu_trace("window-before-api-resolve",2,0);code=resolve_gl_api();ps4java_gpu_trace("window-after-api-resolve",2,code);if(code)goto cleanup;
    ps4java_gpu_trace("window-before-renderer-query",2,0);const char* renderer=(const char*)glGetString(GL_RENDERER);if(!renderer||strnlen(renderer,sizeof(r->renderer))==sizeof(r->renderer)){code=EPROTO;goto cleanup;}strcpy(r->renderer,renderer);
    r->native_renderer=!strncmp(renderer,"zink Vulkan ",12)&&strstr(renderer,"Liverpool")&&strstr(renderer,"MESA_RADV")&&!strstr(renderer,"llvmpipe")&&!strstr(renderer,"softpipe")&&!strstr(renderer,"lavapipe");
    GLint gl_major=0,gl_minor=0,profile=0;glGetIntegerv(GL_MAJOR_VERSION,&gl_major);glGetIntegerv(GL_MINOR_VERSION,&gl_minor);glGetIntegerv(GL_CONTEXT_PROFILE_MASK,&profile);
    if(!r->native_renderer||gl_major<3||(gl_major==3&&gl_minor<2)||!(profile&1)||(profile&2)||glGetError()!=GL_NO_ERROR){code=ENOTSUP;goto cleanup;}
    ps4java_gpu_trace("window-before-shaders",3,0);vertex=shader(GL_VERTEX_SHADER,"#version 150\nin vec2 position;in vec2 uv;out vec2 texcoord;void main(){texcoord=uv;gl_Position=vec4(position,0,1);}",r);
    fragment=shader(GL_FRAGMENT_SHADER,"#version 150\nin vec2 texcoord;uniform sampler2D image;out vec4 color;void main(){color=texture(image,texcoord);}",r);
    if(!vertex||!fragment){code=EPROTO;goto cleanup;}
    program=glCreateProgram();glAttachShader(program,vertex);glAttachShader(program,fragment);glBindAttribLocation(program,0,"position");glBindAttribLocation(program,1,"uv");glBindFragDataLocation(program,0,"color");glLinkProgram(program);
    GLint linked=0;glGetProgramiv(program,GL_LINK_STATUS,&linked);if(!linked){glGetProgramInfoLog(program,sizeof(r->diagnostic),NULL,r->diagnostic);code=EPROTO;goto cleanup;}r->shaders_linked=1;r->stage=3;
    const GLfloat vertices[]={-1,-1,0,0,1,-1,1,0,1,1,1,1,-1,1,0,1};const GLushort indices[]={0,1,2,0,2,3};
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);
    glGenBuffers(1,&ebo);glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,ebo);glBufferData(GL_ELEMENT_ARRAY_BUFFER,sizeof(indices),indices,GL_STATIC_DRAW);
    glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,4*sizeof(GLfloat),NULL);glEnableVertexAttribArray(1);glVertexAttribPointer(1,2,GL_FLOAT,GL_FALSE,4*sizeof(GLfloat),(void*)(2*sizeof(GLfloat)));
    glGenTextures(1,&texture);glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glBindFramebuffer(GL_FRAMEBUFFER,0);glViewport(0,0,1280,720);glUseProgram(program);GLint image=glGetUniformLocation(program,"image");if(image<0){code=EPROTO;goto cleanup;}glUniform1i(image,0);
    glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_FRAMEBUFFER_SRGB);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glPixelStorei(GL_PACK_ALIGNMENT,1);glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    const uint8_t colors[4][4]={{255,0,0,255},{0,255,0,255},{0,0,255,255},{255,255,0,255}};
    const int points[4][2]={{320,180},{960,180},{320,540},{960,540}};
    const uint64_t guard=UINT64_C(0x634ca7296429558c);struct {uint64_t a;uint8_t rgba[4];uint32_t pad;uint64_t b;} sample={guard,{0},0x61424651,guard};
    for(unsigned frame=0;frame<4;++frame){uint8_t pattern[4][4];for(unsigned i=0;i<4;++i)memcpy(pattern[i],colors[(i+frame)%4],4);
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,2,2,0,GL_RGBA,GL_UNSIGNED_BYTE,pattern);glClearColor(0,0,0,1);glClear(GL_COLOR_BUFFER_BIT);glDrawElements(GL_TRIANGLES,6,GL_UNSIGNED_SHORT,NULL);
        r->stage=4;ps4java_gpu_trace("window-before-frame-fence",4,(int)frame);in_flight=1;code=fence();if(code)goto cleanup;in_flight=0;
        for(unsigned i=0;i<4;++i){glReadPixels(points[i][0],points[i][1],1,1,GL_RGBA,GL_UNSIGNED_BYTE,sample.rgba);
            if(sample.a!=guard||sample.b!=guard||sample.pad!=0x61424651){code=EFAULT;goto cleanup;}memcpy(r->pixels[frame][i],sample.rgba,4);if(memcmp(sample.rgba,pattern[i],4)){code=EPROTO;goto cleanup;}}
        if(glGetError()!=GL_NO_ERROR){code=EIO;goto cleanup;}++r->frames_drawn;r->guards=1;
        ps4java_gpu_trace("window-after-frame-readback",4,(int)frame);
        r->stage=5;ps4java_gpu_trace("window-before-swap",5,(int)frame);in_flight=1;
        glfwSwapBuffers(window);if(glfwGetError(NULL)!=GLFW_NO_ERROR){code=EIO;goto cleanup;}code=ps4java_gpu_video_wait(frame+2);if(code)goto cleanup;in_flight=0;
        ++r->frames_presented;ps4java_gpu_trace("window-after-swap-acknowledged",5,(int)frame);
        code=sceKernelUsleep(600000);if(code)goto cleanup;
    }r->stage=6;
cleanup:
    r->egl_error=eglGetError();if(current&&gl_api.GetError)r->gl_error=glGetError();
    if(in_flight){r->code=code;ps4java_gpu_video_stats(&r->video);return code;}
    if(current){if(texture)glDeleteTextures(1,&texture);if(ebo)glDeleteBuffers(1,&ebo);if(vbo)glDeleteBuffers(1,&vbo);if(vao)glDeleteVertexArrays(1,&vao);
        if(program)glDeleteProgram(program);if(fragment)glDeleteShader(fragment);if(vertex)glDeleteShader(vertex);
        if(gl_api.GetError&&glGetError()!=GL_NO_ERROR&&!code)code=EIO;
        glfwMakeContextCurrent(NULL);if(glfwGetCurrentContext()!=NULL||eglGetCurrentContext()!=EGL_NO_CONTEXT){if(!code)code=EIO;goto retained;}current=0;}
    if(window){glfwDestroyWindow(window);if(ps4java_gpu_glfw_quarantined()||glfwGetError(NULL)!=GLFW_NO_ERROR){if(!code)code=EIO;goto retained;}window=NULL;surface=EGL_NO_SURFACE;context=EGL_NO_CONTEXT;}
    if(initialized){glfwTerminate();if(ps4java_gpu_glfw_quarantined()||glfwGetError(NULL)!=GLFW_NO_ERROR){if(!code)code=EIO;goto retained;}initialized=0;}
    if(!eglReleaseThread()){if(!code)code=EIO;goto retained;}r->cleanup_complete=1;
retained:
    r->code=code;ps4java_gpu_video_stats(&r->video);
    if(!code&&!ps4java_gpu_window_verified(r))r->code=code=EPROTO;
    ps4java_gpu_trace("window-probe-returned",r->stage,code);return code;
}
void ps4java_gpu_window_json(FILE* out,const Ps4JavaGpuWindowReport* r){
    const Ps4JavaGpuVideoStats* v=&r->video;
    fprintf(out,",\"window\":{\"attempted\":%s,\"code\":%d,\"stage\":%d,\"width\":%d,\"height\":%d,\"eglError\":%d,\"glError\":%d,\"contextCreated\":%s,\"surfaceCreated\":%s,\"nativeRenderer\":%s,\"shadersLinked\":%s,\"framesDrawn\":%d,\"framesPresented\":%d,\"guards\":%s,\"cleanupComplete\":%s,\"videoOpened\":%d,\"videoClosed\":%d,\"videoRegistered\":%d,\"videoRegistrationFailures\":%d,\"videoErrors\":%d,\"videoHandle\":%d,\"videoWidth\":%d,\"videoHeight\":%d,\"videoPitch\":%d,\"videoBuffers\":%d,\"videoFormat\":%d,\"videoTiling\":%d,\"submitted\":%d,\"acknowledged\":%d,\"lastSubmitted\":%lld,\"lastAcknowledged\":%lld,\"lastPending\":%d,\"pixels\":[",
        r->attempted?"true":"false",r->code,r->stage,r->width,r->height,r->egl_error,r->gl_error,r->context_created?"true":"false",r->surface_created?"true":"false",r->native_renderer?"true":"false",r->shaders_linked?"true":"false",r->frames_drawn,r->frames_presented,r->guards?"true":"false",r->cleanup_complete?"true":"false",v->opened,v->closed,v->registered,v->registration_failures,v->errors,v->handle,v->width,v->height,v->pitch,v->buffers,v->format,v->tiling,v->submitted,v->acknowledged,(long long)v->last_submitted,(long long)v->last_acknowledged,v->last_pending);
    for(unsigned frame=0;frame<4;++frame){if(frame)fputc(',',out);fputc('[',out);for(unsigned i=0;i<4;++i){if(i)fputc(',',out);fprintf(out,"[%u,%u,%u,%u]",r->pixels[frame][i][0],r->pixels[frame][i][1],r->pixels[frame][i][2],r->pixels[frame][i][3]);}fputc(']',out);}fputs("]}",out);
}
