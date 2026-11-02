package org.lwjgl.glfw;
import java.io.File;
import java.nio.ByteBuffer;
import org.lwjgl.opengl.GL;
import org.lwjgl.system.ThreadLocalUtil;
import static org.lwjgl.glfw.GLFW.*;
import static org.lwjgl.opengl.GL32C.*;
import static org.lwjgl.system.MemoryUtil.*;
/** Automatic genuine GL3.2 texture/readback/swap test; no input exercise. */
public final class Ps4JavaFrameSession {
    private static void require(boolean ok,String name){if(!ok)throw new AssertionError(name);}
    private static final int[] COLORS={0xff0000ff,0xff00ff00,0xffff0000,0xff00ffff};
    private static void pixel(ByteBuffer out,int x,int y,int expected){
        out.clear();glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,out);
        require((out.get(0)&255)==(expected&255) && (out.get(1)&255)==((expected>>>8)&255) &&
            (out.get(2)&255)==((expected>>>16)&255) && (out.get(3)&255)==255,"frame pixel readback");
    }
    private static int worker(String jar)throws Exception {
        require("Orbis".equals(System.getProperty("os.name")) && "amd64".equals(System.getProperty("os.arch")),"frame platform");
        require(Ps4JavaFrameSession.class.getClassLoader()==ClassLoader.getSystemClassLoader() &&
            Ps4JavaFrameSession.class.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(jar).toURI()),"frame class origin");
        int mask=0,tex=0,fbo=0,draws=0;long window=0;
        boolean initialized=false,attempted=false,gl=false;ByteBuffer texture=null,readback=null;
        long firstFlip=0,firstComplete=0,firstBuffer=0;
        try {
            long hold=Long.getLong("ps4java.frameHoldMillis",500L);require(hold>=0 && hold<=500,"bounded frame duration");
            glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);require(glfwInit(),"frame GLFW init");initialized=true;
            attempted=true;require(Ps4JavaFrame.installHooks()==0,"frame source install");
            firstFlip=Ps4JavaFrame.metric(102);firstComplete=Ps4JavaFrame.metric(100);firstBuffer=Ps4JavaFrame.metric(103);
            require(firstFlip>0 && firstComplete>=0 && Ps4JavaFrame.metric(101)==0,"frame initial ownership");
            glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
            glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
            glfwWindowHint(GLFW_CONTEXT_CREATION_API,GLFW_OSMESA_CONTEXT_API);
            window=glfwCreateWindow(640,360,"PS4 Java automatic VideoOut",0,0);require(window!=0,"frame 640x360 context");
            glfwMakeContextCurrent(window);GL.create(GLFW::glfwGetProcAddress);gl=true;
            require(GL.createCapabilities().OpenGL32,"frame genuine GL3.2");mask|=1;
            texture=memAlloc(16);readback=memAlloc(4);
            tex=glGenTextures();require(tex!=0,"frame texture");glBindTexture(GL_TEXTURE_2D,tex);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
            fbo=glGenFramebuffers();require(fbo!=0,"frame framebuffer");
            for(int frame=0;frame<4;++frame){
                texture.clear();for(int corner=0;corner<4;++corner){int color=COLORS[(corner+frame)%4];
                    texture.put((byte)color).put((byte)(color>>>8)).put((byte)(color>>>16)).put((byte)255);}texture.flip();
                glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,2,2,0,GL_RGBA,GL_UNSIGNED_BYTE,texture);
                glBindFramebuffer(GL_READ_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_READ_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
                require(glCheckFramebufferStatus(GL_READ_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE,"frame complete FBO");
                for(int corner=0;corner<4;++corner)pixel(readback,corner%2,corner/2,COLORS[(corner+frame)%4]);
                glBindFramebuffer(GL_DRAW_FRAMEBUFFER,0);glBlitFramebuffer(0,0,2,2,0,0,640,360,GL_COLOR_BUFFER_BIT,GL_NEAREST);
                glBindFramebuffer(GL_READ_FRAMEBUFFER,0);
                for(int corner=0;corner<4;++corner)pixel(readback,corner%2==0?0:639,corner/2==0?0:359,COLORS[(corner+frame)%4]);
                require(glGetError()==GL_NO_ERROR,"frame clean GL/readback");mask|=2;++draws;
                glfwSwapBuffers(window);
                if(Ps4JavaFrame.metric(5)!=0 || Ps4JavaFrame.metric(6)!=0 || Ps4JavaFrame.metric(101)!=0 ||
                   Ps4JavaFrame.metric(4)!=frame+1 || Ps4JavaFrame.metric(100)!=firstComplete+frame+1)break;
                if(hold>0)Thread.sleep(hold);
            }
            if(draws==4 && Ps4JavaFrame.metric(4)==4 && Ps4JavaFrame.metric(5)==0 && Ps4JavaFrame.metric(6)==0 &&
               Ps4JavaFrame.metric(100)==firstComplete+4 && Ps4JavaFrame.metric(101)==0)mask|=4;
            if((mask&4)!=0 && Ps4JavaFrame.metric(102)==firstFlip+4 && Ps4JavaFrame.metric(103)==firstBuffer)mask|=8;
            require(Ps4JavaFrame.metric(-1)<0 && Ps4JavaFrame.metric(108)<0,"frame invalid metrics rejected");
        }finally{
            if(gl){if(fbo!=0)glDeleteFramebuffers(fbo);if(tex!=0)glDeleteTextures(tex);
                GL.setCapabilities(null);GL.destroy();ThreadLocalUtil.setCapabilities(0);}
            if(initialized){glfwMakeContextCurrent(0);if(window!=0)glfwDestroyWindow(window);glfwTerminate();}
            memFree(readback);memFree(texture);
            if(attempted && Ps4JavaFrame.closeDevices()==0)mask|=16;
        }
        return mask;
    }
    public static int run(String jar)throws Exception {
        int[] value={-1};Throwable[] failure={null};
        Thread thread=new Thread(()->{try{value[0]=worker(jar);}catch(Throwable e){failure[0]=e;}},"PS4-Java-VideoOut");
        thread.start();thread.join();
        if(failure[0] instanceof Error)throw (Error)failure[0];if(failure[0] instanceof Exception)throw (Exception)failure[0];
        require(failure[0]==null && value[0]>=0 && value[0]<=31,"bounded frame result");return value[0];
    }
}
