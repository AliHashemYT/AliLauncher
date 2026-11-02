package org.lwjgl.glfw;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.FloatBuffer;
import org.lwjgl.opengl.*;
import org.lwjgl.system.*;
import static org.lwjgl.glfw.GLFW.*;
import static org.lwjgl.opengl.GL32C.*;
import static org.lwjgl.system.MemoryUtil.*;

/** Genuine Java GLFW window and LWJGL GPU rendering; no synthetic frame producer. */
public final class Ps4JavaGpuWindowSession {
    private static native int observe(int phase, ByteBuffer pixels);
    private static void require(boolean value, String stage) { if (!value) throw new AssertionError(stage); }
    private static void origin(Class<?> cls, String jar) throws Exception {
        require(cls.getClassLoader()==ClassLoader.getSystemClassLoader() &&
            cls.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(jar).toURI()), "class origin");
    }
    private static int shader(int type, String source) {
        int id=glCreateShader(type);
        try { glShaderSource(id,source); glCompileShader(id); require(glGetShaderi(id,GL_COMPILE_STATUS)==GL_TRUE,"shader compile"); return id; }
        catch(Throwable failure) { glDeleteShader(id); throw failure; }
    }
    private static int render(String core, String glfw, String gl) throws Exception {
        origin(MemoryUtil.class,core); origin(GLFW.class,glfw); origin(GL.class,gl);
        origin(Ps4JavaGpuWindowSession.class,"/app0/runtime/ps4-java-gpu-window.jar");
        require(Platform.get()==Platform.ORBIS && Configuration.OPENGL_EXPLICIT_INIT.get(false),"Orbis explicit GL");
        require(observe(0,null)==0,"observer begin");
        long window=0; boolean initialized=false,provider=false,current=false,safe=true;
        int vertex=0,fragment=0,program=0,vao=0,vbo=0,texture=0;
        ByteBuffer texels=null,samples=null; FloatBuffer vertices=null;
        try {
            require(glfwInit(),"GLFW init"); initialized=true;
            glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3); glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
            glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
            safe=false;window=glfwCreateWindow(1280,720,"PS4 Java GLFW GPU",0L,0L); require(window!=0,"Java window create");
            require(observe(1,null)==0,"initial flip");safe=true;
            glfwPollEvents();require(glfwGetError(null)==GLFW_NO_ERROR,"input polling after window creation");
            glfwMakeContextCurrent(window); require(glfwGetCurrentContext()==window,"Java current context");current=true;
            require(GL.getFunctionProvider()==null,"provider absent"); GL.create(GLFW::glfwGetProcAddress);provider=true;
            require(GL.createCapabilities().OpenGL32,"real GL32 capabilities");
            String renderer=glGetString(GL_RENDERER);
            require(renderer!=null && renderer.startsWith("zink Vulkan ") && renderer.contains("Liverpool") && renderer.contains("MESA_RADV") &&
                !renderer.contains("llvmpipe") && !renderer.contains("softpipe") && !renderer.contains("lavapipe"),"hardware renderer");
            glfwSwapInterval(1);require(glfwGetError(null)==GLFW_NO_ERROR,"swap interval");
            vertex=shader(GL_VERTEX_SHADER,"#version 150\nin vec2 position;out vec2 uv;void main(){uv=position*.5+.5;gl_Position=vec4(position,0,1);}");
            fragment=shader(GL_FRAGMENT_SHADER,"#version 150\nin vec2 uv;uniform sampler2D image;out vec4 color;void main(){color=texture(image,uv);}");
            program=glCreateProgram();glAttachShader(program,vertex);glAttachShader(program,fragment);glBindAttribLocation(program,0,"position");glBindFragDataLocation(program,0,"color");glLinkProgram(program);
            require(glGetProgrami(program,GL_LINK_STATUS)==GL_TRUE,"shader link");
            vertices=memAllocFloat(12);vertices.put(new float[]{-1,-1,1,-1,1,1,-1,-1,1,1,-1,1}).flip();
            vao=glGenVertexArrays();glBindVertexArray(vao);vbo=glGenBuffers();glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,vertices,GL_STATIC_DRAW);
            glVertexAttribPointer(0,2,GL_FLOAT,false,0,0L);glEnableVertexAttribArray(0);
            texture=glGenTextures();glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
            texels=memAlloc(16);samples=memAlloc(32);
            glUseProgram(program);int image=glGetUniformLocation(program,"image");require(image>=0,"sampler uniform");glUniform1i(image,0);
            glViewport(0,0,1280,720);glBindFramebuffer(GL_FRAMEBUFFER,0);
            glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_FRAMEBUFFER_SRGB);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glPixelStorei(GL_PACK_ALIGNMENT,1);
            final int[][] colors={{255,0,0,255},{0,255,0,255},{0,0,255,255},{255,255,0,255}};
            final int[][] points={{320,180},{960,180},{320,540},{960,540}};
            for(int frame=0;frame<4;frame++) {
                glfwPollEvents();require(glfwGetError(null)==GLFW_NO_ERROR,"input polling before frame");
                for(int q=0;q<4;q++)for(int c=0;c<4;c++)texels.put(q*4+c,(byte)colors[(q+frame)%4][c]);
                glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,2,2,0,GL_RGBA,GL_UNSIGNED_BYTE,texels);
                safe=false;glClear(GL_COLOR_BUFFER_BIT);glDrawArrays(GL_TRIANGLES,0,6);
                long sync=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);require(sync!=0,"frame fence");safe=false;
                try {long start=System.nanoTime();boolean signaled=false;
                    for(int i=0;i<2000;i++){int result=glClientWaitSync(sync,GL_SYNC_FLUSH_COMMANDS_BIT,1_000_000L);
                        if(result==GL_ALREADY_SIGNALED||result==GL_CONDITION_SATISFIED){signaled=true;break;}
                        require(result!=GL_WAIT_FAILED,"fence failed");if(System.nanoTime()-start>=2_000_000_000L)break;}
                    require(signaled,"bounded frame completion");safe=true;
                } finally {if(safe)glDeleteSync(sync);}
                samples.putLong(0,0x634ca7296429558cL).putLong(24,0x634ca7296429558cL);
                for(int q=0;q<4;q++){glReadPixels(points[q][0],points[q][1],1,1,GL_RGBA,GL_UNSIGNED_BYTE,memAddress(samples)+8+q*4);
                    for(int c=0;c<4;c++)require((samples.get(8+q*4+c)&255)==colors[(q+frame)%4][c],"Java GPU pixel");}
                require(samples.getLong(0)==0x634ca7296429558cL && samples.getLong(24)==0x634ca7296429558cL && glGetError()==GL_NO_ERROR,"readback guards");
                safe=false;glfwSwapBuffers(window);
                require(glfwGetError(null)==GLFW_NO_ERROR && observe(frame+2,samples)==0,"Java swap acknowledgement");safe=true;
                Thread.sleep(600);
            }
        } finally {
            // Retain live GPU resources on an unacknowledged submission; process exit owns them.
            if(safe) {
                if(current) {if(texture!=0)glDeleteTextures(texture);if(vbo!=0)glDeleteBuffers(vbo);if(vao!=0)glDeleteVertexArrays(vao);
                    if(program!=0)glDeleteProgram(program);if(fragment!=0)glDeleteShader(fragment);if(vertex!=0)glDeleteShader(vertex);}
                if(provider){GL.setCapabilities(null);GL.destroy();ThreadLocalUtil.setCapabilities(0);}
                if(window!=0){glfwMakeContextCurrent(0L);require(glfwGetCurrentContext()==0,"detach");glfwDestroyWindow(window);require(glfwGetError(null)==GLFW_NO_ERROR,"destroy window");}
                if(initialized){glfwTerminate();require(glfwGetError(null)==GLFW_NO_ERROR,"terminate GLFW");}
                memFree(samples);memFree(texels);memFree(vertices);
            }
        }
        require(observe(6,null)==0,"closed Java window"); return 511;
    }
    private static final class Result {int value;Throwable failure;}
    public static int run(String core,String glfw,String gl) throws Exception {
        Result result=new Result();Thread worker=new Thread(()->{try{result.value=render(core,glfw,gl);}catch(Throwable failure){result.failure=failure;}},"PS4-Java-GPU-Window");
        worker.start();worker.join();
        if(result.failure instanceof Error)throw (Error)result.failure;
        if(result.failure instanceof Exception)throw (Exception)result.failure;
        if(result.failure!=null)throw new AssertionError("Java window worker");return result.value;
    }
}
