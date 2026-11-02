#define GL_GLEXT_PROTOTYPES 1
#include <GL/osmesa.h>
#include <GL/gl.h>
#include <GL/glext.h>
#include <cstdio>
#include <cstdlib>
#include <chrono>
#include <string>
#include <vector>

namespace {
std::string json(const char* value) {
    std::string result="\"";
    for(const char* p=value?value:"";*p;++p) {
        if(*p=='"' || *p=='\\') result+='\\';
        if(static_cast<unsigned char>(*p)<32) result+=' '; else result+=*p;
    }
    return result+'"';
}
GLuint shader(GLenum type,const char* source) {
    GLuint s=glCreateShader(type); glShaderSource(s,1,&source,nullptr); glCompileShader(s);
    GLint ok=0; glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
    if(!ok) { char log[4096]{}; glGetShaderInfoLog(s,sizeof(log),nullptr,log); std::fprintf(stderr,"Shader: %s\n",log); glDeleteShader(s); return 0; }
    return s;
}
bool pixel(const std::vector<unsigned char>& pixels,int x,int y,unsigned char r,unsigned char g,unsigned char b) {
    const unsigned char* p=&pixels[(y*640+x)*4];
    return std::abs(int(p[0])-r)<=2 && std::abs(int(p[1])-g)<=2 && std::abs(int(p[2])-b)<=2 && p[3]>=253;
}
}

int main() {
    constexpr int width=640,height=360;
    const int attributes[]={OSMESA_FORMAT,OSMESA_RGBA,OSMESA_DEPTH_BITS,24,OSMESA_STENCIL_BITS,8,
        OSMESA_PROFILE,OSMESA_CORE_PROFILE,OSMESA_CONTEXT_MAJOR_VERSION,3,OSMESA_CONTEXT_MINOR_VERSION,2,0};
    OSMesaContext context=OSMesaCreateContextAttribs(attributes,nullptr);
    if(!context) { std::puts("{\"schema\":1,\"openGL32\":\"failed\",\"reason\":\"OSMesaCreateContextAttribs\"}"); return 1; }
    std::vector<unsigned char> image(width*height*4);
    if(!OSMesaMakeCurrent(context,image.data(),GL_UNSIGNED_BYTE,width,height)) { OSMesaDestroyContext(context); return 1; }
    GLint major=0,minor=0; glGetIntegerv(GL_MAJOR_VERSION,&major); glGetIntegerv(GL_MINOR_VERSION,&minor);
    bool ok=major>3 || (major==3 && minor>=2);
    const char* vs="#version 150\nin vec3 position; in vec2 uv; out vec2 texUV; void main(){gl_Position=vec4(position,1.0);texUV=uv;}";
    const char* fs="#version 150\nuniform sampler2D tex; uniform vec4 tint; in vec2 texUV; out vec4 color; void main(){color=texture(tex,texUV)*tint;}";
    GLuint vertex=shader(GL_VERTEX_SHADER,vs),fragment=shader(GL_FRAGMENT_SHADER,fs),program=glCreateProgram();
    if(vertex)glAttachShader(program,vertex); if(fragment)glAttachShader(program,fragment);
    glBindAttribLocation(program,0,"position"); glBindAttribLocation(program,1,"uv"); glBindFragDataLocation(program,0,"color");
    glLinkProgram(program); GLint linked=0; glGetProgramiv(program,GL_LINK_STATUS,&linked); ok=ok && vertex && fragment && linked;
    // Front green rectangle is drawn before the rear blue rectangle, so passing pixels also establish depth correctness.
    const GLfloat vertices[]={
        -.5f,-.5f,-.5f,0,0, .5f,-.5f,-.5f,1,0, .5f,.5f,-.5f,1,1,
        -.5f,-.5f,-.5f,0,0, .5f,.5f,-.5f,1,1, -.5f,.5f,-.5f,0,1,
        -1,-1,.5f,0,0, 1,-1,.5f,1,0, 1,1,.5f,1,1,
        -1,-1,.5f,0,0, 1,1,.5f,1,1, -1,1,.5f,0,1};
    GLuint vao=0,vbo=0; glGenVertexArrays(1,&vao); glBindVertexArray(vao);
    glGenBuffers(1,&vbo); glBindBuffer(GL_ARRAY_BUFFER,vbo); glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);
    glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,5*sizeof(GLfloat),nullptr); glEnableVertexAttribArray(0);
    glVertexAttribPointer(1,2,GL_FLOAT,GL_FALSE,5*sizeof(GLfloat),reinterpret_cast<void*>(3*sizeof(GLfloat))); glEnableVertexAttribArray(1);
    GLuint sourceTexture=0,colorTexture=0,depth=0,fbo=0;
    glGenTextures(1,&sourceTexture); glBindTexture(GL_TEXTURE_2D,sourceTexture);
    const unsigned char texels[]={255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255};
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,2,2,0,GL_RGBA,GL_UNSIGNED_BYTE,texels);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glGenTextures(1,&colorTexture); glBindTexture(GL_TEXTURE_2D,colorTexture);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,width,height,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glGenRenderbuffers(1,&depth); glBindRenderbuffer(GL_RENDERBUFFER,depth); glRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,width,height);
    glGenFramebuffers(1,&fbo); glBindFramebuffer(GL_FRAMEBUFFER,fbo);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,colorTexture,0);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_RENDERBUFFER,depth);
    ok=ok && glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE;
    glViewport(0,0,width,height); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LESS);
    glUseProgram(program); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D,sourceTexture);
    glUniform1i(glGetUniformLocation(program,"tex"),0); GLint tint=glGetUniformLocation(program,"tint");
    const auto before=std::chrono::steady_clock::now();
    for(int i=0;i<60;++i) {
        glClearColor(0,0,0,1); glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        glUniform4f(tint,.2f,.8f,.4f,1); glDrawArrays(GL_TRIANGLES,0,6);
        glUniform4f(tint,.1f,.2f,.9f,1); glDrawArrays(GL_TRIANGLES,6,6);
    }
    glFinish();
    const auto elapsed=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-before).count();
    glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,image.data());
    ok=ok && pixel(image,320,180,51,204,102) && pixel(image,10,10,26,51,230) && glGetError()==GL_NO_ERROR;
    // A PS4 adapter can blit this default offscreen surface into its VideoOut buffer.
    glBindFramebuffer(GL_READ_FRAMEBUFFER,fbo); glBindFramebuffer(GL_DRAW_FRAMEBUFFER,0);
    glBlitFramebuffer(0,0,width,height,0,0,width,height,GL_COLOR_BUFFER_BIT,GL_NEAREST); glFinish();
    ok=ok && glGetError()==GL_NO_ERROR;
    const std::string renderer=json(reinterpret_cast<const char*>(glGetString(GL_RENDERER)));
    const std::string version=json(reinterpret_cast<const char*>(glGetString(GL_VERSION)));
    std::printf("{\"schema\":1,\"evidence\":\"host-only\",\"openGL32\":\"%s\",\"shaderTextureDepthFbo\":\"%s\",\"renderer\":%s,\"version\":%s,\"width\":640,\"height\":360,\"frames\":60,\"milliseconds\":%.3f}\n",ok?"passed":"failed",ok?"passed":"failed",renderer.c_str(),version.c_str(),elapsed);
    glDeleteFramebuffers(1,&fbo); glDeleteRenderbuffers(1,&depth); glDeleteTextures(1,&sourceTexture); glDeleteTextures(1,&colorTexture);
    glDeleteBuffers(1,&vbo); glDeleteVertexArrays(1,&vao); glDeleteProgram(program); glDeleteShader(vertex); glDeleteShader(fragment);
    OSMesaDestroyContext(context); return ok?0:1;
}
