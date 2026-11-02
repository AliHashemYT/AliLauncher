package org.lwjgl.stb.gpu;

import java.nio.ByteBuffer;
import java.nio.FloatBuffer;
import org.lwjgl.glfw.*;
import org.lwjgl.opengl.*;
import org.lwjgl.system.*;
import static org.lwjgl.glfw.GLFW.*;
import static org.lwjgl.opengl.GL32C.*;
import static org.lwjgl.system.MemoryUtil.*;

/** A separate joined worker: real STB pixels and font packing through the real GPU window. */
public final class Ps4JavaGpuStbSession {
    private static native int observe(int phase,ByteBuffer pixels);
    private static final long CANARY=0x634ca7296429558cL;
    private static final int[][] PNG_POINTS={{320,180},{960,180},{320,540},{960,540}};
    private static final int[][] FONT_POINTS={{20,20},{112,580},{370,542},{106,160}};
    private static final int[][] FONT_RGBA={{10,22,36,255},{80,255,190,255},{80,255,190,255},{255,0,0,255}};
    private static int pngAllocations,pngFrees,packBegins,packEnds,atlasNonzero,atlasPartial,glyphs,checks;
    private static String atlasSha,canvasSha;
    private static void require(boolean value,String message){if(!value)throw new AssertionError(message);++checks;}
    private static int shader(int type,String source){int id=glCreateShader(type);try{glShaderSource(id,source);glCompileShader(id);require(glGetShaderi(id,GL_COMPILE_STATUS)==GL_TRUE,"STB shader compile");return id;}catch(Throwable failure){glDeleteShader(id);throw failure;}}
    private static int render(String core,String glfw,String gl,String stb,String jar)throws Exception {
        StbTextureData.origin(Ps4JavaGpuStbSession.class,jar);StbTextureData.origin(GLFW.class,glfw);StbTextureData.origin(GL.class,gl);
        require(Platform.get()==Platform.ORBIS&&Configuration.OPENGL_EXPLICIT_INIT.get(false),"Orbis explicit GL");
        require(observe(0,null)==0,"STB observer begin");
        long window=0;boolean initialized=false,provider=false,current=false,safe=true;
        int vertex=0,fragment=0,program=0,vao=0,vbo=0,texture=0;FloatBuffer vertices=null;ByteBuffer samples=null;StbTextureData data=null;
        try {
            data=StbTextureData.prepare(core,stb,jar);
            require(glfwInit(),"STB GLFW init");initialized=true;
            glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
            safe=false;window=glfwCreateWindow(1280,720,"PS4 Java STB GPU",0L,0L);require(window!=0,"STB Java window create");
            require(observe(1,null)==0,"STB initial flip");safe=true;
            glfwPollEvents();require(glfwGetError(null)==GLFW_NO_ERROR,"input polling after window creation");
            glfwMakeContextCurrent(window);require(glfwGetCurrentContext()==window,"STB context current");current=true;
            require(GL.getFunctionProvider()==null,"STB provider absent");GL.create(GLFW::glfwGetProcAddress);provider=true;
            require(GL.createCapabilities().OpenGL32,"STB genuine GL32 capabilities");
            String renderer=glGetString(GL_RENDERER);
            require(renderer!=null&&renderer.startsWith("zink Vulkan ")&&renderer.contains("Liverpool")&&renderer.contains("MESA_RADV")&&!renderer.contains("softpipe")&&!renderer.contains("llvmpipe")&&!renderer.contains("lavapipe"),"STB hardware renderer");
            glfwSwapInterval(1);require(glfwGetError(null)==GLFW_NO_ERROR,"STB swap interval");
            vertex=shader(GL_VERTEX_SHADER,"#version 150\nin vec2 position;out vec2 uv;void main(){uv=position*.5+.5;gl_Position=vec4(position,0,1);}");
            fragment=shader(GL_FRAGMENT_SHADER,"#version 150\nin vec2 uv;uniform sampler2D image;out vec4 color;void main(){color=texture(image,uv);}");
            program=glCreateProgram();glAttachShader(program,vertex);glAttachShader(program,fragment);glBindAttribLocation(program,0,"position");glBindFragDataLocation(program,0,"color");glLinkProgram(program);require(glGetProgrami(program,GL_LINK_STATUS)==GL_TRUE,"STB program link");
            vertices=memAllocFloat(12);vertices.put(new float[]{-1,-1,1,-1,1,1,-1,-1,1,1,-1,1}).flip();
            vao=glGenVertexArrays();glBindVertexArray(vao);vbo=glGenBuffers();glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,vertices,GL_STATIC_DRAW);glVertexAttribPointer(0,2,GL_FLOAT,false,0,0L);glEnableVertexAttribArray(0);
            texture=glGenTextures();glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
            samples=memAlloc(32);glUseProgram(program);int image=glGetUniformLocation(program,"image");require(image>=0,"STB sampler");glUniform1i(image,0);
            glViewport(0,0,1280,720);glBindFramebuffer(GL_FRAMEBUFFER,0);glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_FRAMEBUFFER_SRGB);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glPixelStorei(GL_PACK_ALIGNMENT,1);glPixelStorei(GL_UNPACK_ALIGNMENT,1);
            for(int frame=0;frame<2;frame++) {
                glfwPollEvents();require(glfwGetError(null)==GLFW_NO_ERROR,"input polling before frame");
                ByteBuffer pixels=frame==0?data.image:data.canvas;int width=frame==0?2:StbTextureData.WIDTH,height=frame==0?2:StbTextureData.HEIGHT;
                glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,width,height,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
                safe=false;glClear(GL_COLOR_BUFFER_BIT);glDrawArrays(GL_TRIANGLES,0,6);long fence=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);require(fence!=0,"STB frame fence");
                try {boolean completed=false;long start=System.nanoTime();for(int i=0;i<2000;i++){int result=glClientWaitSync(fence,GL_SYNC_FLUSH_COMMANDS_BIT,1_000_000L);if(result==GL_ALREADY_SIGNALED||result==GL_CONDITION_SATISFIED){completed=true;break;}require(result!=GL_WAIT_FAILED,"STB fence failure");if(System.nanoTime()-start>=2_000_000_000L)break;}require(completed,"STB bounded GPU completion");safe=true;}finally{if(safe)glDeleteSync(fence);}
                samples.putLong(0,CANARY).putLong(24,CANARY);int[][] points=frame==0?PNG_POINTS:FONT_POINTS;
                for(int q=0;q<4;q++){glReadPixels(points[q][0],points[q][1],1,1,GL_RGBA,GL_UNSIGNED_BYTE,memAddress(samples)+8+q*4);
                    for(int c=0;c<4;c++)require((samples.get(8+q*4+c)&255)==(frame==0?StbTextureData.PNG_RGBA[q*4+c]:FONT_RGBA[q][c]),"STB GPU exact texture sample");}
                require(samples.getLong(0)==CANARY&&samples.getLong(24)==CANARY&&glGetError()==GL_NO_ERROR,"STB readback guards");
                safe=false;glfwSwapBuffers(window);require(glfwGetError(null)==GLFW_NO_ERROR&&observe(frame+2,samples)==0,"STB real flip acknowledgement");safe=true;Thread.sleep(frame==0?500:1700);
            }
        } finally {
            // Unacknowledged GPU work owns its resources until process shutdown.
            if(safe) {
                if(current){if(texture!=0)glDeleteTextures(texture);if(vbo!=0)glDeleteBuffers(vbo);if(vao!=0)glDeleteVertexArrays(vao);if(program!=0)glDeleteProgram(program);if(fragment!=0)glDeleteShader(fragment);if(vertex!=0)glDeleteShader(vertex);}
                if(provider){GL.setCapabilities(null);GL.destroy();ThreadLocalUtil.setCapabilities(0);}
                if(window!=0){glfwMakeContextCurrent(0);require(glfwGetCurrentContext()==0,"STB context detach");glfwDestroyWindow(window);require(glfwGetError(null)==GLFW_NO_ERROR,"STB window destroy");}
                if(initialized){glfwTerminate();require(glfwGetError(null)==GLFW_NO_ERROR,"STB GLFW terminate");}
                memFree(samples);memFree(vertices);
                if(data!=null){data.close();pngAllocations=data.pngAllocations;pngFrees=data.pngFrees;packBegins=data.packBegins;packEnds=data.packEnds;atlasNonzero=data.atlasNonzero;atlasPartial=data.atlasPartial;glyphs=data.glyphs;checks+=data.checks;atlasSha=data.atlasSha;canvasSha=data.canvasSha;}
            }
        }
        require(pngAllocations==1&&pngFrees==1&&packBegins==1&&packEnds==1&&glyphs==95,"STB exact resource balance");
        require(observe(4,null)==0,"STB window closed");return 511;
    }
    public static synchronized int run(String core,String glfw,String gl,String stb,String jar)throws Exception {
        pngAllocations=pngFrees=packBegins=packEnds=atlasNonzero=atlasPartial=glyphs=checks=0;atlasSha=canvasSha=null;
        int[] result={-1};Throwable[] failure={null};Thread worker=new Thread(()->{try{result[0]=render(core,glfw,gl,stb,jar);}catch(Throwable problem){failure[0]=problem;}},"PS4-Java-STB-GPU");worker.start();worker.join();
        if(failure[0] instanceof Error)throw (Error)failure[0];if(failure[0] instanceof Exception)throw (Exception)failure[0];require(failure[0]==null&&result[0]==511,"joined STB GPU worker");return result[0];
    }
    public static int[] statistics(){return new int[]{pngAllocations,pngFrees,packBegins,packEnds,atlasNonzero,atlasPartial,glyphs,checks};}
    public static String atlasSha256(){return atlasSha;}
    public static String canvasSha256(){return canvasSha;}
}
