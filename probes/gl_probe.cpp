#include <nlohmann/json.hpp>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

// Minimal Khronos ABI declarations. All functions come from the selected OSMesa DLL.
using GLenum=unsigned; using GLuint=unsigned; using GLint=int; using GLsizei=int;
using GLboolean=unsigned char; using GLfloat=float; using GLsizeiptr=ptrdiff_t;
namespace fs=std::filesystem;
using Json=nlohmann::json;
constexpr GLenum RGBA=0x1908,UBYTE=0x1401,GL_FLOAT_VALUE=0x1406,TEXTURE=0x0DE1;

int main(int argc,char** argv) {
    Json report{{"host","windows-x64"},{"target","desktop-reference"},{"status","failed"},
                {"width",640},{"height",360},{"ps4_verified",false},{"requested_driver","softpipe"}};
    HMODULE library=nullptr;
    void* context=nullptr;
    using DestroyContext=void(APIENTRY*)(void*);
    DestroyContext destroy=nullptr;
    int result=1;
    try {
        if(argc!=3) throw std::runtime_error("Usage: gl_probe.exe <absolute osmesa.dll> <output.ppm>");
        fs::path dll=fs::absolute(fs::u8path(argv[1]));
        fs::path image=fs::absolute(fs::u8path(argv[2]));
        SetEnvironmentVariableW(L"GALLIUM_DRIVER",L"softpipe");
        SetEnvironmentVariableW(L"LIBGL_ALWAYS_SOFTWARE",L"true");
        library=LoadLibraryExW(dll.c_str(),nullptr,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
        if(!library) throw std::runtime_error("OSMesa DLL load failed (Windows error "+std::to_string(GetLastError())+").");
        auto direct=[&](const char* name){auto p=GetProcAddress(library,name);if(!p)throw std::runtime_error(std::string("Missing OSMesa export: ")+name);return p;};
        auto create=reinterpret_cast<void*(APIENTRY*)(const int*,void*)>(direct("OSMesaCreateContextAttribs"));
        auto makecurrent=reinterpret_cast<GLboolean(APIENTRY*)(void*,void*,GLenum,GLsizei,GLsizei)>(direct("OSMesaMakeCurrent"));
        destroy=reinterpret_cast<DestroyContext>(direct("OSMesaDestroyContext"));
        auto getproc=reinterpret_cast<void*(APIENTRY*)(const char*)>(direct("OSMesaGetProcAddress"));
        const int attributes[]={0x22,static_cast<int>(RGBA),0x30,24,0x31,8,0x33,0x34,0x36,3,0x37,2,0};
        context=create(attributes,nullptr);
        if(!context) throw std::runtime_error("A genuine OpenGL 3.2 core OSMesa context could not be created.");
        std::vector<unsigned char> pixels(640*360*4),backbuffer(pixels.size());
        if(!makecurrent(context,backbuffer.data(),UBYTE,640,360)) throw std::runtime_error("OSMesaMakeCurrent failed.");
        auto address=[&](const char* name){auto p=getproc(name);if(!p)throw std::runtime_error(std::string("Missing GL function: ")+name);return p;};
#define GLPROC(ret,name,args) using name##_type=ret(APIENTRY*)args; auto name=reinterpret_cast<name##_type>(address(#name))
        GLPROC(const unsigned char*,glGetString,(GLenum)); GLPROC(void,glGetIntegerv,(GLenum,GLint*));
        GLPROC(GLenum,glGetError,()); GLPROC(GLuint,glCreateShader,(GLenum));
        GLPROC(void,glShaderSource,(GLuint,GLsizei,const char*const*,const GLint*));
        GLPROC(void,glCompileShader,(GLuint)); GLPROC(void,glGetShaderiv,(GLuint,GLenum,GLint*));
        GLPROC(void,glGetShaderInfoLog,(GLuint,GLsizei,GLsizei*,char*));
        GLPROC(GLuint,glCreateProgram,()); GLPROC(void,glAttachShader,(GLuint,GLuint));
        GLPROC(void,glBindAttribLocation,(GLuint,GLuint,const char*)); GLPROC(void,glLinkProgram,(GLuint));
        GLPROC(void,glGetProgramiv,(GLuint,GLenum,GLint*)); GLPROC(void,glGetProgramInfoLog,(GLuint,GLsizei,GLsizei*,char*));
        GLPROC(void,glUseProgram,(GLuint)); GLPROC(GLint,glGetUniformLocation,(GLuint,const char*));
        GLPROC(void,glUniform1i,(GLint,GLint)); GLPROC(void,glUniform1f,(GLint,GLfloat));
        GLPROC(void,glGenVertexArrays,(GLsizei,GLuint*)); GLPROC(void,glBindVertexArray,(GLuint));
        GLPROC(void,glGenBuffers,(GLsizei,GLuint*)); GLPROC(void,glBindBuffer,(GLenum,GLuint));
        GLPROC(void,glBufferData,(GLenum,GLsizeiptr,const void*,GLenum));
        GLPROC(void,glVertexAttribPointer,(GLuint,GLint,GLenum,GLboolean,GLsizei,const void*));
        GLPROC(void,glEnableVertexAttribArray,(GLuint)); GLPROC(void,glGenTextures,(GLsizei,GLuint*));
        GLPROC(void,glBindTexture,(GLenum,GLuint)); GLPROC(void,glTexParameteri,(GLenum,GLenum,GLint));
        GLPROC(void,glTexImage2D,(GLenum,GLint,GLint,GLsizei,GLsizei,GLint,GLenum,GLenum,const void*));
        GLPROC(void,glActiveTexture,(GLenum)); GLPROC(void,glGenFramebuffers,(GLsizei,GLuint*));
        GLPROC(void,glBindFramebuffer,(GLenum,GLuint));
        GLPROC(void,glFramebufferTexture2D,(GLenum,GLenum,GLenum,GLuint,GLint));
        GLPROC(GLenum,glCheckFramebufferStatus,(GLenum));
        GLPROC(void,glGenRenderbuffers,(GLsizei,GLuint*)); GLPROC(void,glBindRenderbuffer,(GLenum,GLuint));
        GLPROC(void,glRenderbufferStorage,(GLenum,GLenum,GLsizei,GLsizei));
        GLPROC(void,glFramebufferRenderbuffer,(GLenum,GLenum,GLenum,GLuint));
        GLPROC(void,glViewport,(GLint,GLint,GLsizei,GLsizei)); GLPROC(void,glClearColor,(GLfloat,GLfloat,GLfloat,GLfloat));
        GLPROC(void,glClear,(GLenum)); GLPROC(void,glEnable,(GLenum)); GLPROC(void,glDepthFunc,(GLenum));
        GLPROC(void,glDrawArrays,(GLenum,GLint,GLsizei)); GLPROC(void,glFinish,());
        GLPROC(void,glReadPixels,(GLint,GLint,GLsizei,GLsizei,GLenum,GLenum,void*));
        GLPROC(void,glDeleteShader,(GLuint)); GLPROC(void,glDeleteProgram,(GLuint));
        GLPROC(void,glDeleteTextures,(GLsizei,const GLuint*)); GLPROC(void,glDeleteBuffers,(GLsizei,const GLuint*));
        GLPROC(void,glDeleteVertexArrays,(GLsizei,const GLuint*)); GLPROC(void,glDeleteFramebuffers,(GLsizei,const GLuint*));
        GLPROC(void,glDeleteRenderbuffers,(GLsizei,const GLuint*));
#undef GLPROC
        auto string=[&](GLenum key){auto s=glGetString(key);return s?std::string(reinterpret_cast<const char*>(s)):std::string();};
        report["gl_version"]=string(0x1F02); report["renderer"]=string(0x1F01);
        report["vendor"]=string(0x1F00); report["glsl_version"]=string(0x8B8C);
        GLint major=0,minor=0; glGetIntegerv(0x821B,&major);glGetIntegerv(0x821C,&minor);
        if(major<3||(major==3&&minor<2)) throw std::runtime_error("The context is below OpenGL 3.2.");
        if(report["renderer"].get<std::string>().find("softpipe")==std::string::npos) throw std::runtime_error("Mesa did not select softpipe; this is not the required software reference.");
        if(report["gl_version"].get<std::string>().find("25.0.7")==std::string::npos) throw std::runtime_error("OSMesa version does not match pinned Mesa 25.0.7.");
        auto shader=[&](GLenum type,const char* code){GLuint s=glCreateShader(type);glShaderSource(s,1,&code,nullptr);glCompileShader(s);GLint ok=0;glGetShaderiv(s,0x8B81,&ok);if(!ok){char error[2048]{};glGetShaderInfoLog(s,sizeof(error),nullptr,error);throw std::runtime_error(std::string("GLSL compilation failed: ")+error);}return s;};
        const char* vertex="#version 150\nin vec2 position; in vec2 uv; out vec2 texcoord; uniform float depth; void main(){gl_Position=vec4(position,depth,1.0);texcoord=uv;}";
        const char* fragment="#version 150\nin vec2 texcoord; out vec4 color; uniform sampler2D checker; uniform float behind; void main(){color=mix(texture(checker,texcoord),vec4(1.0,0.0,0.0,1.0),behind);}";
        GLuint vs=shader(0x8B31,vertex),fs_shader=shader(0x8B30,fragment),program=glCreateProgram();
        glAttachShader(program,vs);glAttachShader(program,fs_shader);glBindAttribLocation(program,0,"position");glBindAttribLocation(program,1,"uv");glLinkProgram(program);
        GLint linked=0;glGetProgramiv(program,0x8B82,&linked);if(!linked){char error[2048]{};glGetProgramInfoLog(program,sizeof(error),nullptr,error);throw std::runtime_error(std::string("GLSL program link failed: ")+error);}
        const float vertices[]={-.8f,-.8f,0,0,.8f,-.8f,1,0,0,.8f,.5f,1};
        GLuint vao=0,vbo=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);glGenBuffers(1,&vbo);glBindBuffer(0x8892,vbo);glBufferData(0x8892,sizeof(vertices),vertices,0x88E4);
        glVertexAttribPointer(0,2,GL_FLOAT_VALUE,0,4*sizeof(float),nullptr);glEnableVertexAttribArray(0);
        glVertexAttribPointer(1,2,GL_FLOAT_VALUE,0,4*sizeof(float),reinterpret_cast<void*>(2*sizeof(float)));glEnableVertexAttribArray(1);
        GLuint checker=0,color=0,depth=0,fbo=0;glGenTextures(1,&checker);glBindTexture(TEXTURE,checker);
        const unsigned char texels[]={30,220,245,255,40,170,210,255,30,220,245,255,40,170,210,255};
        glTexParameteri(TEXTURE,0x2801,0x2600);glTexParameteri(TEXTURE,0x2800,0x2600);glTexImage2D(TEXTURE,0,0x8058,2,2,0,RGBA,UBYTE,texels);
        glGenTextures(1,&color);glBindTexture(TEXTURE,color);glTexParameteri(TEXTURE,0x2801,0x2600);glTexParameteri(TEXTURE,0x2800,0x2600);glTexImage2D(TEXTURE,0,0x8058,640,360,0,RGBA,UBYTE,nullptr);
        glGenRenderbuffers(1,&depth);glBindRenderbuffer(0x8D41,depth);glRenderbufferStorage(0x8D41,0x81A6,640,360);
        glGenFramebuffers(1,&fbo);glBindFramebuffer(0x8D40,fbo);glFramebufferTexture2D(0x8D40,0x8CE0,TEXTURE,color,0);glFramebufferRenderbuffer(0x8D40,0x8D00,0x8D41,depth);
        if(glCheckFramebufferStatus(0x8D40)!=0x8CD5) throw std::runtime_error("Color/depth framebuffer is incomplete.");
        glViewport(0,0,640,360);glClearColor(12.f/255,16.f/255,24.f/255,1);glEnable(0x0B71);glDepthFunc(0x0201);glUseProgram(program);glActiveTexture(0x84C0);glBindTexture(TEXTURE,checker);glUniform1i(glGetUniformLocation(program,"checker"),0);
        const auto start=std::chrono::steady_clock::now();
        for(int frame=0;frame<20;++frame){glClear(0x4000|0x0100);glUniform1f(glGetUniformLocation(program,"depth"),-.5f);glUniform1f(glGetUniformLocation(program,"behind"),0);glDrawArrays(0x0004,0,3);glUniform1f(glGetUniformLocation(program,"depth"),.5f);glUniform1f(glGetUniformLocation(program,"behind"),1);glDrawArrays(0x0004,0,3);glFinish();}
        const auto elapsed=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
        glReadPixels(0,0,640,360,RGBA,UBYTE,pixels.data());
        if(glGetError()!=0) throw std::runtime_error("OpenGL reported an error during rendering/readback.");
        auto pixel=[&](int x,int y){const auto n=4*(y*640+x);return Json::array({pixels[n],pixels[n+1],pixels[n+2],pixels[n+3]});};
        auto left=pixel(220,140),right=pixel(420,140),centre=pixel(320,180),corner=pixel(0,0);
        const bool texture_ok=left!=right&&left[2].get<int>()>150&&right[2].get<int>()>150;
        const bool depth_ok=centre[2].get<int>()>150&&centre[0].get<int>()<60;
        if(!texture_ok||!depth_ok||corner[2].get<int>()!=24) throw std::runtime_error("Framebuffer pixel validation failed (texture, depth, or clear).");
        fs::create_directories(image.parent_path());std::ofstream ppm(image,std::ios::binary|std::ios::trunc);ppm<<"P6\n640 360\n255\n";
        for(int y=359;y>=0;--y)for(int x=0;x<640;++x)ppm.write(reinterpret_cast<const char*>(pixels.data()+4*(y*640+x)),3);
        if(!ppm) throw std::runtime_error("Could not save graphics probe image.");
        report["status"]="passed";report["context_gl32"]=true;report["shader_glsl150"]=true;report["texture_sample"]=texture_ok;report["depth_occlusion"]=depth_ok;report["framebuffer_complete"]=true;report["centre_pixel"]=centre;report["image_path"]=image.u8string();report["twenty_frames_ms"]=elapsed;report["mean_triangle_frame_ms"]=elapsed/20;report["performance_note"]="Measures two triangles on the Windows host; not Minecraft performance or PS4 performance.";
        glDeleteFramebuffers(1,&fbo);glDeleteRenderbuffers(1,&depth);glDeleteTextures(1,&checker);glDeleteTextures(1,&color);glDeleteBuffers(1,&vbo);glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(vs);glDeleteShader(fs_shader);
        result=0;
    } catch(const std::exception& error) {report["error"]=error.what();}
    if(context&&destroy)destroy(context);if(library)FreeLibrary(library);
    std::cout<<report.dump(2)<<'\n';return result;
}
