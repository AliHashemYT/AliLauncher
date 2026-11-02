package org.lwjgl.glfw;
import java.io.File;
import java.nio.ByteBuffer;
import java.nio.IntBuffer;
import org.lwjgl.system.*;
import org.lwjgl.opengl.*;
import static org.lwjgl.glfw.GLFW.*;
import static org.lwjgl.opengl.GL32C.*;
import static org.lwjgl.system.MemoryUtil.*;
/** Genuine GLFW functions and libffi callbacks, not replacement Java APIs. */
public final class Ps4JavaGlfwProbe {
    private static void require(boolean pass,String stage){if(!pass)throw new AssertionError(stage);}
    private static void origin(Class<?> cls,String jar) throws Exception {
        require(cls.getClassLoader()==ClassLoader.getSystemClassLoader() &&
            cls.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(jar).toURI()),"GLFW class origin");
    }
    public static int run(String glfwJar) throws Exception {
        require(Platform.get()==Platform.ORBIS && "Orbis".equals(System.getProperty("os.name")),"Orbis platform");
        origin(GLFW.class,glfwJar); origin(GLFWErrorCallback.class,glfwJar); origin(GLFWWindowSizeCallback.class,glfwJar);
        int[] errors={0},sizes={0},frames={0},cursor={0};
        long[] observedWindow={0};int[] width={0},height={0};
        GLFWErrorCallback error=null;GLFWWindowSizeCallback size=null;GLFWFramebufferSizeCallback frame=null;GLFWCursorPosCallback move=null;
        long window=0;boolean initialized=false,glCreated=false;ByteBuffer pixel=null;
        int mask=0;
        try {
            error=GLFWErrorCallback.create((code,description)->{if(code==GLFW_NO_CURRENT_CONTEXT)errors[0]++;});
            glfwSetErrorCallback(error);glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);
            require(glfwInit(),"GLFW initialization");initialized=true;
            require(glfwGetPlatform()==GLFW_PLATFORM_NULL && glfwPlatformSupported(GLFW_PLATFORM_NULL),"selected real backend");
            try(MemoryStack stack=MemoryStack.stackPush()) {
                IntBuffer a=stack.mallocInt(1),b=stack.mallocInt(1),c=stack.mallocInt(1);glfwGetVersion(a,b,c);
                require(a.get(0)==3 && b.get(0)==4 && c.get(0)==0,"native GLFW version");
            }
            require(glfwGetProcAddress("glClear")==0 && glfwGetError((org.lwjgl.PointerBuffer)null)==GLFW_NO_CURRENT_CONTEXT && errors[0]==1,"real Java error callback");mask|=1;
            glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
            glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);glfwWindowHint(GLFW_CONTEXT_CREATION_API,GLFW_OSMESA_CONTEXT_API);
            window=glfwCreateWindow(64,32,"PS4 Java GLFW probe",0,0);require(window!=0,"window/context creation");observedWindow[0]=window;
            glfwMakeContextCurrent(window);require(glfwGetCurrentContext()==window,"context TLS");mask|=2;
            require(GL.getFunctionProvider()==null,"GL provider ownership");GL.create(GLFW::glfwGetProcAddress);glCreated=true;
            require(GL.createCapabilities().OpenGL32,"GLFW-resolved actual OpenGL");
            pixel=memAlloc(4);glClearColor(0,1,0,1);glClear(GL_COLOR_BUFFER_BIT);glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            require((pixel.get(0)&255)==0 && (pixel.get(1)&255)==255 && (pixel.get(2)&255)==0 && (pixel.get(3)&255)==255,"rendered green pixel");mask|=4;
            size=GLFWWindowSizeCallback.create((w,x,y)->{if(w==observedWindow[0]){sizes[0]++;width[0]=x;height[0]=y;}});
            frame=GLFWFramebufferSizeCallback.create((w,x,y)->{if(w==observedWindow[0]&&x==32&&y==64)frames[0]++;});
            move=GLFWCursorPosCallback.create((w,x,y)->{if(w==observedWindow[0]&&x==9&&y==13)cursor[0]++;});
            glfwSetWindowSizeCallback(window,size);glfwSetFramebufferSizeCallback(window,frame);glfwSetCursorPosCallback(window,move);
            glfwSetWindowSize(window,32,64);require(sizes[0]==1 && frames[0]==1 && width[0]==32 && height[0]==64,"native-to-Java resize callbacks");mask|=8;
            glfwMakeContextCurrent(window);glClearColor(1,0,0,1);glClear(GL_COLOR_BUFFER_BIT);glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            require((pixel.get(0)&255)==255 && (pixel.get(1)&255)==0,"resized framebuffer pixel");mask|=16;
            require(!OrbisGlfwLibrary.dispatchCursorEvent(0,9,13),"foreign event window rejected");
            require(OrbisGlfwLibrary.dispatchCursorEvent(window,9,13) && cursor[0]==1,"native-to-Java cursor callback");mask|=32;
            glfwSetWindowUserPointer(window,0x1267);require(glfwGetWindowUserPointer(window)==0x1267,"window user pointer");
            glfwSetTime(3);require(glfwGetTime()>=3 && glfwGetTimerFrequency()>0,"native timer");mask|=64;
            glfwSwapBuffers(window);glfwPollEvents();glfwSetWindowShouldClose(window,true);require(glfwWindowShouldClose(window),"close state");mask|=128;
        } finally {
            if(window!=0) {glfwSetWindowSizeCallback(window,(GLFWWindowSizeCallbackI)null);glfwSetFramebufferSizeCallback(window,(GLFWFramebufferSizeCallbackI)null);glfwSetCursorPosCallback(window,(GLFWCursorPosCallbackI)null);}
            if(glCreated){GL.setCapabilities(null);GL.destroy();ThreadLocalUtil.setCapabilities(0);}
            if(initialized) {glfwMakeContextCurrent(0);if(window!=0)glfwDestroyWindow(window);glfwTerminate();}
            glfwSetErrorCallback((GLFWErrorCallbackI)null);
            if(move!=null)move.free();if(frame!=null)frame.free();if(size!=null)size.free();if(error!=null)error.free();memFree(pixel);
        }
        mask|=256;require(mask==511,"complete GLFW/callback result");return mask;
    }
}
