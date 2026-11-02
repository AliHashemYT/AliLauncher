import java.nio.ByteBuffer;
import org.lwjgl.glfw.*;
import org.lwjgl.opengl.*;
import org.lwjgl.system.ThreadLocalUtil;
import static org.lwjgl.glfw.GLFW.*;
import static org.lwjgl.opengl.GL32C.*;
import static org.lwjgl.system.MemoryUtil.*;

/** Real Java -> GLFW -> Mesa -> production frame consumer, with PC VideoOut. */
public final class JavaFrameReference {
    static native int install();
    static native void mode(int value);
    static native long metric(int item);
    static int checks;
    static void check(boolean ok,String why){++checks;if(!ok)throw new AssertionError(why);}
    static void corners(){
        check(metric(10)==0xff0000ffL,"top-left blue / BGRA orientation");
        check(metric(11)==0xffffff00L,"top-right yellow");
        check(metric(12)==0xffff0000L,"bottom-left red");
        check(metric(13)==0xff00ff00L,"bottom-right green");
        check(metric(6)==1 && metric(7)==0,"pixel bounds and retained flip ownership");
    }
    public static void main(String[] args)throws Exception{
        System.loadLibrary("lwjgl_glfw");
        for(int repeat=0;repeat<2;repeat++){
            long window=0;boolean gl=false,initialized=false;int tex=0,fbo=0;ByteBuffer pixels=null;
            try{
                glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);check(glfwInit(),"init");initialized=true;
                check(install()==0,"install real consumer");
                glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
                glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
                glfwWindowHint(GLFW_CONTEXT_CREATION_API,GLFW_OSMESA_CONTEXT_API);
                window=glfwCreateWindow(640,360,"Java frame consumer reference",0,0);check(window!=0,"640x360 context");
                glfwMakeContextCurrent(window);GL.create(GLFW::glfwGetProcAddress);gl=true;
                check(GL.createCapabilities().OpenGL32,"real GL32 dispatch");
                pixels=memAlloc(16);pixels.put(new byte[]{(byte)255,0,0,(byte)255,0,(byte)255,0,(byte)255,
                    0,0,(byte)255,(byte)255,(byte)255,(byte)255,0,(byte)255}).flip();
                tex=glGenTextures();glBindTexture(GL_TEXTURE_2D,tex);
                glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
                glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
                glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,2,2,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
                fbo=glGenFramebuffers();glBindFramebuffer(GL_READ_FRAMEBUFFER,fbo);
                glFramebufferTexture2D(GL_READ_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
                check(glCheckFramebufferStatus(GL_READ_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE,"texture framebuffer");
                glBindFramebuffer(GL_DRAW_FRAMEBUFFER,0);
                glBlitFramebuffer(0,0,2,2,0,0,640,360,GL_COLOR_BUFFER_BIT,GL_NEAREST);
                check(glGetError()==GL_NO_ERROR,"actual texture draw");
                glfwSwapBuffers(window);check(metric(0)==1 && metric(3)==1 && metric(5)==0,"Java swap reaches acknowledged consumer");corners();
                mode(1);glfwSwapBuffers(window);
                check(metric(1)==1 && metric(2)!=0 && metric(5)>0 && metric(0)==1,"timeout is reported without false success");corners();
                glClearColor(0,1,1,1);glClear(GL_COLOR_BUFFER_BIT);
                mode(0);glfwSwapBuffers(window);
                check(metric(0)==2 && metric(3)==3 && metric(5)==0 && metric(4)==3,"pending flip recovered before next frame");
                for(int corner=10;corner<=13;corner++)check(metric(corner)==0xff00ffffL,"new cyan frame after acknowledgment");
                check(metric(6)==1 && metric(7)==0,"pending textured buffer was not overwritten by cyan frame");
                glBlitFramebuffer(0,0,2,2,0,0,640,360,GL_COLOR_BUFFER_BIT,GL_NEAREST);
                mode(2);glfwSwapBuffers(window);
                check(metric(1)==2 && metric(5)==0 && metric(0)==2,"submit failure retains no false pending frame");
                mode(0);glfwSwapBuffers(window);
                check(metric(0)==3 && metric(3)==4 && metric(4)==5 && metric(8)==6,"submit retry uses distinct flip ID");corners();
                glBindFramebuffer(GL_READ_FRAMEBUFFER,0);glBindFramebuffer(GL_DRAW_FRAMEBUFFER,0);
                glDeleteFramebuffers(fbo);fbo=0;glDeleteTextures(tex);tex=0;
            }finally{
                if(gl){if(fbo!=0)glDeleteFramebuffers(fbo);if(tex!=0)glDeleteTextures(tex);
                    GL.setCapabilities(null);GL.destroy();ThreadLocalUtil.setCapabilities(0);}
                if(initialized){glfwMakeContextCurrent(0);if(window!=0)glfwDestroyWindow(window);glfwTerminate();}
                memFree(pixels);
            }
            check(metric(6)==1 && metric(7)==0,"cleanup preserves canaries");
        }
        System.out.println("JAVA_FRAME_REFERENCE_PASS checks="+checks+" console=0");
    }
}
