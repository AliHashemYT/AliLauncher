/* Project reference probe; the GLFW implementation is genuine upstream code. */
#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#define GLFW_EXPOSE_NATIVE_OSMESA
#include <GLFW/glfw3native.h>
#include "module_loader.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int checks,errors;
static void require(int value,const char* label){if(!value){fprintf(stderr,"GLFW_FAIL %s\n",label);exit(47);}++checks;}
static void error_callback(int code,const char* message){(void)code;(void)message;++errors;}
int main(void){
    require(!ps4java_glfw_load_module("libvulkan.so.1"),"unavailable module rejected");
    void* mesa=ps4java_glfw_load_module("libOSMesa.so.8");require(mesa!=NULL,"bounded Mesa module");
    require(!ps4java_glfw_module_symbol((void*)(uintptr_t)1234,"OSMesaMakeCurrent"),"foreign module handle rejected");
    require(!ps4java_glfw_module_symbol(mesa,"malloc"),"foreign module symbol rejected");
    require(ps4java_glfw_module_symbol(mesa,"OSMesaCreateContextAttribs")!=NULL,"genuine context entry");
    glfwSetErrorCallback(error_callback);require(glfwInit()==GLFW_TRUE,"GLFW init");
    int major,minor,revision;glfwGetVersion(&major,&minor,&revision);require(major==3&&minor==3&&revision==6,"pinned version");
    require(glfwGetTimerFrequency()>0,"timer frequency");glfwSetTime(3.0);require(glfwGetTime()>=3.0,"timer state");
    require(glfwVulkanSupported()==GLFW_FALSE,"Vulkan unavailable");
    require(!glfwGetProcAddress("glClear"),"no current context rejected");require(glfwGetError(NULL)==GLFW_NO_CURRENT_CONTEXT&&errors==1,"actual error callback");
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
    glfwWindowHint(GLFW_CONTEXT_CREATION_API,GLFW_OSMESA_CONTEXT_API);
    glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);glfwWindowHint(GLFW_DEPTH_BITS,24);
    GLFWwindow* window=glfwCreateWindow(64,32,"Orbis foundation reference",NULL,NULL);require(window!=NULL,"genuine OSMesa context window");
    int w,h;glfwGetWindowSize(window,&w,&h);require(w==64&&h==32,"window size");
    glfwMakeContextCurrent(window);require(glfwGetCurrentContext()==window,"context TLS");
    typedef void (*ClearColor)(float,float,float,float);typedef void (*Clear)(unsigned);typedef void (*Finish)(void);
    ClearColor color=(ClearColor)glfwGetProcAddress("glClearColor");Clear clear=(Clear)glfwGetProcAddress("glClear");Finish finish=(Finish)glfwGetProcAddress("glFinish");
    require(color&&clear&&finish,"genuine GL resolver");color(0,1,0,1);clear(0x4000);finish();glfwSwapBuffers(window);
    int format;void* pixels;require(glfwGetOSMesaColorBuffer(window,&w,&h,&format,&pixels)==GLFW_TRUE&&w==64&&h==32&&pixels,"actual color buffer");
    unsigned char* p=pixels;require(p[0]==0&&p[1]==255&&p[2]==0&&p[3]==255,"actual rendered pixel");
    glfwSetWindowSize(window,32,64);glfwMakeContextCurrent(window);color(1,0,0,1);clear(0x4000);finish();
    require(glfwGetOSMesaColorBuffer(window,&w,&h,&format,&pixels)==GLFW_TRUE&&w==32&&h==64,"context framebuffer resized");
    p=pixels;require(p[0]==255&&p[1]==0&&p[2]==0&&p[3]==255,"resized rendered pixel");
    glfwSetWindowUserPointer(window,(void*)(uintptr_t)0x1267);require(glfwGetWindowUserPointer(window)==(void*)(uintptr_t)0x1267,"window user data");
    glfwSetWindowShouldClose(window,GLFW_TRUE);require(glfwWindowShouldClose(window)==GLFW_TRUE,"window close state");
    glfwPollEvents();glfwMakeContextCurrent(NULL);require(!glfwGetCurrentContext(),"current context cleared");
    glfwDestroyWindow(window);glfwTerminate();require(glfwInit()==GLFW_TRUE,"reinitialize after cleanup");glfwTerminate();
    printf("GLFW_FOUNDATION_PASS checks=%d errors=%d version=3.3.6\n",checks,errors);return 0;
}
