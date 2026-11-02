package org.lwjgl.opengl;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.FloatBuffer;
import org.lwjgl.system.*;
import static org.lwjgl.system.MemoryUtil.*;
import static org.lwjgl.opengl.GL32C.*;

/** Real LWJGL 3.3.1 OpenGL calls into an actual OSMesa core context. */
public final class Ps4JavaGLProbe {
    private static native long createContext(ByteBuffer pixels);
    private static native boolean destroyContext(long handle);
    private static native long getProcAddress(ByteBuffer name);
    private static native long tablePointer();
    private static native long reservedAddress(int slot);
    private static void require(boolean value,String stage) { if(!value) throw new AssertionError(stage); }
    private static void origin(Class<?> cls,String jar) throws Exception {
        require(cls.getClassLoader()==ClassLoader.getSystemClassLoader() &&
            cls.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(jar).toURI()),"class origin");
    }
    private static int shader(int type,String text) {
        int shader=glCreateShader(type);
        try { glShaderSource(shader,text); glCompileShader(shader);
            require(glGetShaderi(shader,GL_COMPILE_STATUS)==GL_TRUE,"shader compilation"); return shader;
        } catch(Throwable failure) {glDeleteShader(shader); throw failure;}
    }
    private static void pixel(ByteBuffer bytes,int r,int g,int b) {
        require((bytes.get(0)&255)==r && (bytes.get(1)&255)==g && (bytes.get(2)&255)==b && (bytes.get(3)&255)==255,"pixel readback");
    }
    public static int runGL(String coreJar,String glJar) throws Exception {
        require("Orbis".equals(System.getProperty("os.name")) && Platform.get()==Platform.ORBIS,"Orbis platform");
        require(Configuration.OPENGL_EXPLICIT_INIT.get(false),"explicit GL initialization");
        origin(ThreadLocalUtil.class,coreJar); origin(GL.class,glJar); origin(GL32C.class,glJar);
        // Initialize the real GL JNI module before calling the project context adapter.
        require(GL.getFunctionProvider()==null,"provider initially absent");
        require(createContext(ByteBuffer.allocate(8))==0,"invalid framebuffer rejected");
        final ByteBuffer framebuffer=memCalloc(640*360*4);
        long context=0; boolean provider=false; int mask=0;
        int vertex=0,fragment=0,program=0,vao=0,vbo=0,fbo=0,color=0,depth=0,texture=0;
        ByteBuffer readback=null,texel=null; FloatBuffer vertices=null;
        try {
            context=createContext(framebuffer); require(context!=0,"core context creation");
            require(createContext(framebuffer)==0 && !destroyContext(context+1),"context ownership");
            final long originalTable=tablePointer(); require(originalTable!=0 && reservedAddress(2)==0,"original JNI table");
            GL.create(name -> "missing-function".equals(System.getProperty("ps4java.gl.failure")) &&
                "glCreateShader".equals(memASCII(memAddress(name))) ? 0L : getProcAddress(name)); provider=true;
            GLCapabilities caps=GL.createCapabilities();
            require(caps.OpenGL32 && caps.glCreateShader!=0 && glGetInteger(GL_MAJOR_VERSION)>=3 &&
                (glGetInteger(GL_MAJOR_VERSION)>3 || glGetInteger(GL_MINOR_VERSION)>=2),"actual GL version"); mask|=1;
            require(tablePointer()!=originalTable && reservedAddress(2)!=0 && reservedAddress(3)!=0,"real JNI table injection");
            require(org.lwjgl.system.jni.JNINativeInterface.GetVersion()>=org.lwjgl.system.jni.JNINativeInterface.JNI_VERSION_1_8,"JNI after table injection"); mask|=2;
            readback=memAlloc(4); glViewport(0,0,640,360); glClearColor(0,0,1,1); glClear(GL_COLOR_BUFFER_BIT);
            glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,readback); pixel(readback,0,0,255); mask|=4;
            vertex=shader(GL_VERTEX_SHADER,"bad-shader".equals(System.getProperty("ps4java.gl.failure")) ? "invalid shader" :
                "#version 150\nin vec2 position;uniform float z;out vec2 uv;void main(){uv=position*.5+.5;gl_Position=vec4(position,z,1);}");
            fragment=shader(GL_FRAGMENT_SHADER,"#version 150\nuniform sampler2D image;in vec2 uv;out vec4 pixel;void main(){pixel=texture(image,uv);}");
            program=glCreateProgram(); glAttachShader(program,vertex); glAttachShader(program,fragment);
            glBindAttribLocation(program,0,"position"); glBindFragDataLocation(program,0,"pixel"); glLinkProgram(program);
            require(glGetProgrami(program,GL_LINK_STATUS)==GL_TRUE,"program link"); mask|=8;
            color=glGenTextures(); glBindTexture(GL_TEXTURE_2D,color); glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,64,64,0,GL_RGBA,GL_UNSIGNED_BYTE,0L);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
            depth=glGenRenderbuffers(); glBindRenderbuffer(GL_RENDERBUFFER,depth); glRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH_COMPONENT24,64,64);
            fbo=glGenFramebuffers(); glBindFramebuffer(GL_FRAMEBUFFER,fbo); glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,color,0);
            glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_RENDERBUFFER,depth);
            require(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE,"complete texture/depth framebuffer"); mask|=16;
            texture=glGenTextures(); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D,texture);
            texel=memAlloc(4); texel.put(0,(byte)255).put(1,(byte)0).put(2,(byte)0).put(3,(byte)255);
            glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,1,1,0,GL_RGBA,GL_UNSIGNED_BYTE,texel);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST); glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
            vertices=memAllocFloat(6); vertices.put(new float[]{-1,-1,1,-1,0,1}).flip();
            vao=glGenVertexArrays(); glBindVertexArray(vao); vbo=glGenBuffers(); glBindBuffer(GL_ARRAY_BUFFER,vbo); glBufferData(GL_ARRAY_BUFFER,vertices,GL_STATIC_DRAW);
            glVertexAttribPointer(0,2,GL_FLOAT,false,0,0L); glEnableVertexAttribArray(0);
            glViewport(0,0,64,64); glUseProgram(program); glUniform1i(glGetUniformLocation(program,"image"),0);
            int z=glGetUniformLocation(program,"z"); require(z>=0,"uniform location"); glUniform1f(z,-.5f);
            glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LESS); glClearDepth(1); glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT); glDrawArrays(GL_TRIANGLES,0,3);
            glReadPixels(32,32,1,1,GL_RGBA,GL_UNSIGNED_BYTE,readback); pixel(readback,255,0,0); mask|=32;
            texel.put(0,(byte)0).put(1,(byte)255); glTexSubImage2D(GL_TEXTURE_2D,0,0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,texel);
            glUniform1f(z,.5f); glDrawArrays(GL_TRIANGLES,0,3); glReadPixels(32,32,1,1,GL_RGBA,GL_UNSIGNED_BYTE,readback); pixel(readback,255,0,0); mask|=64;
            glDisable(GL_DEPTH_TEST); glDrawArrays(GL_TRIANGLES,0,3); glReadPixels(32,32,1,1,GL_RGBA,GL_UNSIGNED_BYTE,readback); pixel(readback,0,255,0);
            glBindFramebuffer(GL_READ_FRAMEBUFFER,fbo); glBindFramebuffer(GL_DRAW_FRAMEBUFFER,0);
            glBlitFramebuffer(0,0,64,64,0,0,640,360,GL_COLOR_BUFFER_BIT,GL_NEAREST); glBindFramebuffer(GL_FRAMEBUFFER,0);
            glReadPixels(320,180,1,1,GL_RGBA,GL_UNSIGNED_BYTE,readback); pixel(readback,0,255,0); glFinish();
            require(glGetError()==GL_NO_ERROR,"no GL error"); mask|=128;
        } finally {
            if(context!=0) {
                if(program!=0) glDeleteProgram(program); if(vertex!=0) glDeleteShader(vertex); if(fragment!=0) glDeleteShader(fragment);
                if(vbo!=0) glDeleteBuffers(vbo); if(vao!=0) glDeleteVertexArrays(vao); if(fbo!=0) glDeleteFramebuffers(fbo);
                if(depth!=0) glDeleteRenderbuffers(depth); if(color!=0) glDeleteTextures(color); if(texture!=0) glDeleteTextures(texture);
            }
            if(provider) {
                GL.setCapabilities(null); GL.destroy();
                // destroy frees the global missing-function table. Clear the copy too.
                ThreadLocalUtil.setCapabilities(0); require(reservedAddress(3)==0,"capabilities released");
            }
            if(context!=0) require(destroyContext(context) && !destroyContext(context),"context destroyed once");
            memFree(vertices); memFree(texel); memFree(readback); memFree(framebuffer);
        }
        mask|=256; require(mask==511,"complete GL result"); return mask;
    }
}
