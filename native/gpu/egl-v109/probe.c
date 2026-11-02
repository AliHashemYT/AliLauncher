/* Genuine EGL/OpenGL calls only; requires the statically linked native Zink path. */
#include "probe.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <EGL/eglmesaext.h>
#include <GL/glcorearb.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <ctype.h>
#include <orbis/libkernel.h>
#include "gl_api.h"
extern void ps4java_gpu_trace(const char*,int,int);
enum { WIDTH=640, HEIGHT=360 };
static int text(char* dst,size_t bytes,const GLubyte* value){
    if(!value)return EPROTO;
    size_t n=strnlen((const char*)value,bytes);if(!n)return EPROTO;if(n==bytes)return EOVERFLOW;
    memcpy(dst,value,n+1);return 0;
}
static int lowercase_contains(const char* value,const char* needle){
    size_t n=strlen(needle);for(;*value;++value){size_t i=0;while(i<n && value[i] && tolower((unsigned char)value[i])==(unsigned char)needle[i])++i;if(i==n)return 1;}return 0;
}
static int native_renderer(const char* renderer){
    return !strncmp(renderer,"zink Vulkan ",12) && lowercase_contains(renderer,"liverpool") && strstr(renderer,"MESA_RADV") &&
        !lowercase_contains(renderer,"llvmpipe") && !lowercase_contains(renderer,"softpipe") &&
        !lowercase_contains(renderer,"software") && !lowercase_contains(renderer,"swrast") && !lowercase_contains(renderer,"lavapipe");
}
static int environment(void){
    const char* reject[]={"MESA_GL_VERSION_OVERRIDE","MESA_GLES_VERSION_OVERRIDE","MESA_GLSL_VERSION_OVERRIDE","MESA_EXTENSION_OVERRIDE","ZINK_USE_LAVAPIPE"};
    for(unsigned i=0;i<sizeof(reject)/sizeof(reject[0]);++i)if(getenv(reject[i]))return EINVAL;
    const char* names[]={"LIBGL_ALWAYS_SOFTWARE","D3D_ALWAYS_SOFTWARE","LIBGL_KOPPER_DISABLE"};
    for(unsigned i=0;i<sizeof(names)/sizeof(names[0]);++i){if(setenv(names[i],"0",1))return errno?errno:EIO;if(!getenv(names[i]) || strcmp(getenv(names[i]),"0"))return EPROTO;}
    if(setenv("MESA_LOADER_DRIVER_OVERRIDE","zink",1))return errno?errno:EIO;
    return getenv("MESA_LOADER_DRIVER_OVERRIDE") && !strcmp(getenv("MESA_LOADER_DRIVER_OVERRIDE"),"zink")?0:EPROTO;
}
static GLuint shader(GLenum type,const char* source,Ps4JavaEglReport* report){
    GLuint object=glCreateShader(type);if(!object)return 0;
    glShaderSource(object,1,&source,NULL);glCompileShader(object);
    GLint compiled=0;glGetShaderiv(object,GL_COMPILE_STATUS,&compiled);
    if(!compiled){glGetShaderInfoLog(object,sizeof(report->diagnostic),NULL,report->diagnostic);glDeleteShader(object);return 0;}return object;
}
static int wait_gpu(void){
    GLsync fence=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);if(!fence)return EIO;
    uint64_t deadline=sceKernelGetProcessTime()+UINT64_C(2000000);int code=ETIMEDOUT;
    do {GLenum status=glClientWaitSync(fence,GL_SYNC_FLUSH_COMMANDS_BIT,UINT64_C(1000000));
        if(status==GL_ALREADY_SIGNALED || status==GL_CONDITION_SATISFIED){code=0;break;}
        if(status==GL_WAIT_FAILED){code=EIO;break;}
    }while(sceKernelGetProcessTime()<deadline);
    /* Retain in-flight GL objects on a timeout; process shutdown owns them. */
    if(!code)glDeleteSync(fence);return code;
}
int ps4java_egl_probe(Ps4JavaEglReport* r){
    if(!r)return EINVAL;memset(r,0,sizeof(*r));int code=environment();
    EGLDisplay display=EGL_NO_DISPLAY;EGLContext context=EGL_NO_CONTEXT;EGLSurface surface=EGL_NO_SURFACE;
    GLuint vertex=0,fragment=0,program=0,vao=0,vbo=0,ebo=0,texture=0,color=0,depth=0,fbo=0;
    int initialized=0,current=0,in_flight=0;EGLint major=0,minor=0,count=0;EGLConfig config;
    ps4java_gpu_trace("egl-environment-check",0,code);
    if(code)return code;r->stage=1;ps4java_gpu_trace("before-eglGetPlatformDisplay",1,0);
    display=eglGetPlatformDisplay(EGL_PLATFORM_ORBIS_MESA,EGL_DEFAULT_DISPLAY,NULL);
    if(display==EGL_NO_DISPLAY){code=ENODEV;goto cleanup;}
    ps4java_gpu_trace("before-eglInitialize",1,0);
    if(!eglInitialize(display,&major,&minor)){code=ENODEV;goto cleanup;}initialized=1;
    if(!eglBindAPI(EGL_OPENGL_API)){code=ENOTSUP;goto cleanup;}
    const EGLint attributes[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_BIT,
        EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_SAMPLE_BUFFERS,0,EGL_SAMPLES,0,EGL_NONE};
    if(!eglChooseConfig(display,attributes,&config,1,&count) || count!=1){code=ENOTSUP;goto cleanup;}
    const EGLint context_attributes[]={EGL_CONTEXT_MAJOR_VERSION_KHR,3,EGL_CONTEXT_MINOR_VERSION_KHR,2,
        EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR,EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR,EGL_NONE};
    ps4java_gpu_trace("before-eglCreateContext",2,0);context=eglCreateContext(display,config,EGL_NO_CONTEXT,context_attributes);
    if(context==EGL_NO_CONTEXT){code=ENOTSUP;goto cleanup;}r->context_created=true;
    const EGLint pbuffer_attributes[]={EGL_WIDTH,WIDTH,EGL_HEIGHT,HEIGHT,EGL_NONE};
    surface=eglCreatePbufferSurface(display,config,pbuffer_attributes);if(surface==EGL_NO_SURFACE){code=ENOTSUP;goto cleanup;}
    if(!eglMakeCurrent(display,surface,surface,context)){code=EIO;goto cleanup;}current=1;r->stage=2;
    EGLint surface_width=0,surface_height=0;
    if(eglGetCurrentContext()!=context || eglGetCurrentDisplay()!=display ||
       eglGetCurrentSurface(EGL_DRAW)!=surface || eglGetCurrentSurface(EGL_READ)!=surface ||
       !eglQuerySurface(display,surface,EGL_WIDTH,&surface_width) || !eglQuerySurface(display,surface,EGL_HEIGHT,&surface_height) ||
       surface_width!=WIDTH || surface_height!=HEIGHT){code=EPROTO;goto cleanup;}
    ps4java_gpu_trace("egl-current-context-and-size",2,0);
    code=resolve_gl_api();if(code)goto cleanup;
    if((code=text(r->vendor,sizeof(r->vendor),glGetString(GL_VENDOR))) || (code=text(r->renderer,sizeof(r->renderer),glGetString(GL_RENDERER))) ||
       (code=text(r->version,sizeof(r->version),glGetString(GL_VERSION))) || (code=text(r->glsl,sizeof(r->glsl),glGetString(GL_SHADING_LANGUAGE_VERSION))))goto cleanup;
    glGetIntegerv(GL_MAJOR_VERSION,&r->gl_major);glGetIntegerv(GL_MINOR_VERSION,&r->gl_minor);glGetIntegerv(GL_CONTEXT_PROFILE_MASK,&r->profile_mask);
    if((r->gl_major<3 || r->gl_minor<0 || (r->gl_major==3 && r->gl_minor<2)) ||
       !(r->profile_mask&GL_CONTEXT_CORE_PROFILE_BIT) || (r->profile_mask&GL_CONTEXT_COMPATIBILITY_PROFILE_BIT)){code=ENOTSUP;goto cleanup;}
    r->native_renderer=native_renderer(r->renderer);if(!r->native_renderer){code=ENODEV;goto cleanup;}
    if(glGetError()!=GL_NO_ERROR){code=EIO;goto cleanup;}
    const char* vs="#version 150 core\nin vec2 position;in vec2 uv;uniform float z;out vec2 texcoord;void main(){texcoord=uv;gl_Position=vec4(position,z,1.0);}\n";
    const char* fs="#version 150 core\nin vec2 texcoord;uniform sampler2D image;uniform int textured;uniform vec4 solid;out vec4 color;void main(){color=textured!=0?texture(image,texcoord):solid;}\n";
    vertex=shader(GL_VERTEX_SHADER,vs,r);fragment=shader(GL_FRAGMENT_SHADER,fs,r);if(!vertex || !fragment){code=EPROTO;goto cleanup;}
    program=glCreateProgram();glAttachShader(program,vertex);glAttachShader(program,fragment);glBindAttribLocation(program,0,"position");glBindAttribLocation(program,1,"uv");glBindFragDataLocation(program,0,"color");glLinkProgram(program);
    GLint linked=0;glGetProgramiv(program,GL_LINK_STATUS,&linked);if(!linked){glGetProgramInfoLog(program,sizeof(r->diagnostic),NULL,r->diagnostic);code=EPROTO;goto cleanup;}r->shaders_linked=true;r->stage=3;
    GLint z=glGetUniformLocation(program,"z"),textured=glGetUniformLocation(program,"textured"),solid=glGetUniformLocation(program,"solid"),image=glGetUniformLocation(program,"image");
    if(z<0 || textured<0 || solid<0 || image<0){code=EPROTO;goto cleanup;}
    const GLfloat vertices[]={-1,-1,0,0, 1,-1,1,0, 1,1,1,1, -1,1,0,1};const GLushort indices[]={0,1,2,0,2,3};
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);
    glGenBuffers(1,&ebo);glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,ebo);glBufferData(GL_ELEMENT_ARRAY_BUFFER,sizeof(indices),indices,GL_STATIC_DRAW);
    glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,4*sizeof(GLfloat),(void*)0);
    glEnableVertexAttribArray(1);glVertexAttribPointer(1,2,GL_FLOAT,GL_FALSE,4*sizeof(GLfloat),(void*)(2*sizeof(GLfloat)));
    glGenTextures(1,&texture);glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glGenTextures(1,&color);glBindTexture(GL_TEXTURE_2D,color);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,WIDTH,HEIGHT,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glGenRenderbuffers(1,&depth);glBindRenderbuffer(GL_RENDERBUFFER,depth);glRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,WIDTH,HEIGHT);
    glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,color,0);glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_RENDERBUFFER,depth);
    if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE){code=EPROTO;goto cleanup;}r->framebuffer_complete=true;r->stage=4;
    glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_FRAMEBUFFER_SRGB);glDisable(GL_CULL_FACE);glEnable(GL_DEPTH_TEST);glDepthFunc(GL_LESS);glDepthMask(GL_TRUE);
    glViewport(0,0,WIDTH,HEIGHT);glUseProgram(program);glUniform1i(image,0);glPixelStorei(GL_UNPACK_ALIGNMENT,1);glPixelStorei(GL_PACK_ALIGNMENT,1);
    const uint8_t patterns[2][4][4]={{{255,0,0,255},{0,255,0,255},{0,0,255,255},{255,255,0,255}},{{0,255,255,255},{255,0,255,255},{255,128,0,255},{64,128,192,255}}};
    const GLint positions[4][2]={{WIDTH/4,HEIGHT/4},{3*WIDTH/4,HEIGHT/4},{WIDTH/4,3*HEIGHT/4},{3*WIDTH/4,3*HEIGHT/4}};
    const uint64_t guard=UINT64_C(0x153482765a3bcde9);struct {uint64_t before;uint8_t rgba[4];uint32_t pad;uint64_t after;} sample={guard,{0},0x27c61a94,guard};
    for(unsigned scene=0;scene<2;++scene){
        glBindTexture(GL_TEXTURE_2D,texture);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,2,2,0,GL_RGBA,GL_UNSIGNED_BYTE,patterns[scene]);
        glClearColor(0.5f,0.25f,0.75f,1);glClearDepth(1);glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        glUniform1i(textured,0);glUniform4f(solid,0,0,1,1);glUniform1f(z,0.5f);glDrawElements(GL_TRIANGLES,6,GL_UNSIGNED_SHORT,NULL);
        glUniform1i(textured,1);glUniform1f(z,-0.5f);glDrawElements(GL_TRIANGLES,6,GL_UNSIGNED_SHORT,NULL);
        glUniform1i(textured,0);glUniform4f(solid,1,0,0,1);glUniform1f(z,0.75f);glDrawElements(GL_TRIANGLES,6,GL_UNSIGNED_SHORT,NULL);
        ps4java_gpu_trace(scene?"before-egl-scene-2-fence":"before-egl-scene-1-fence",5,0);in_flight=1;code=wait_gpu();if(code)goto cleanup;in_flight=0;
        for(unsigned i=0;i<4;++i){glReadPixels(positions[i][0],positions[i][1],1,1,GL_RGBA,GL_UNSIGNED_BYTE,sample.rgba);
            if(sample.before!=guard || sample.after!=guard || sample.pad!=0x27c61a94){code=EFAULT;goto cleanup;}
            memcpy(r->pixels[scene][i],sample.rgba,4);if(memcmp(sample.rgba,patterns[scene][i],4)){code=EPROTO;goto cleanup;}}
        if(glGetError()!=GL_NO_ERROR){code=EIO;goto cleanup;}
        ps4java_gpu_trace(scene?"after-egl-scene-2-readback":"after-egl-scene-1-readback",5,0);
    }
    r->readback_guards=true;r->texture_readback=true;r->depth_readback=true;r->stage=6;
cleanup:
    r->egl_error=eglGetError();if(current && gl_api.GetError)r->gl_error=(int)glGetError();
    if(in_flight)return code; /* Preserve ownership while queued work may still run. */
    if(current){if(program)glDeleteProgram(program);if(vertex)glDeleteShader(vertex);if(fragment)glDeleteShader(fragment);
        if(fbo)glDeleteFramebuffers(1,&fbo);if(depth)glDeleteRenderbuffers(1,&depth);if(color)glDeleteTextures(1,&color);if(texture)glDeleteTextures(1,&texture);
        if(ebo)glDeleteBuffers(1,&ebo);if(vbo)glDeleteBuffers(1,&vbo);if(vao)glDeleteVertexArrays(1,&vao);
        if(gl_api.GetError && glGetError()!=GL_NO_ERROR && !code)code=EIO;if(!eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT) && !code)code=EIO;}
    if(surface!=EGL_NO_SURFACE && !eglDestroySurface(display,surface) && !code)code=EIO;
    if(context!=EGL_NO_CONTEXT && !eglDestroyContext(display,context) && !code)code=EIO;
    if(initialized && !eglTerminate(display) && !code)code=EIO;
    if(!eglReleaseThread() && !code)code=EIO;r->cleanup_complete=!code;return code;
}
