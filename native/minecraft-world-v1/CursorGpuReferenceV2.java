import java.nio.*;
import java.util.*;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.opengl.*;
import org.lwjgl.system.MemoryUtil;
import static org.lwjgl.opengl.GL11C.*;
public final class CursorGpuReferenceV2 {
 static native int draw(long[] p,int ww,int wh,int fw,int fh,double x,double y,boolean visible);
 static int checks;
 static void require(boolean b,String m){if(!b)throw new AssertionError(m);++checks;}
 static int pixel(int x,int y){ByteBuffer b=MemoryUtil.memAlloc(4);try{glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,b);return ((b.get(0)&255)<<24)|((b.get(1)&255)<<16)|((b.get(2)&255)<<8)|(b.get(3)&255);}finally{MemoryUtil.memFree(b);}}
 public static void main(String[] args){System.load(args[0]);require(GLFW.glfwInit(),"real GLFW init");long w=0;
  try{GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,0);GLFW.glfwWindowHint(GLFW.GLFW_CONTEXT_VERSION_MAJOR,3);GLFW.glfwWindowHint(GLFW.GLFW_CONTEXT_VERSION_MINOR,2);GLFW.glfwWindowHint(GLFW.GLFW_OPENGL_PROFILE,GLFW.GLFW_OPENGL_CORE_PROFILE);w=GLFW.glfwCreateWindow(128,96,"cursor reference",0,0);require(w!=0,"real hidden core window");GLFW.glfwMakeContextCurrent(w);GL.createCapabilities();
   String[] names={"glGetIntegerv","glGetFloatv","glGetBooleanv","glIsEnabled","glEnable","glDisable","glBindFramebuffer","glDrawBuffer","glColorMask","glClearColor","glScissor","glClear"};long[] p=new long[12];for(int i=0;i<p.length;++i){p[i]=GLFW.glfwGetProcAddress(names[i]);require(p[i]!=0,names[i]);}
   glViewport(0,0,128,96);glClearColor(0.2f,0.3f,0.4f,1);glClear(GL_COLOR_BUFFER_BIT);int background=pixel(1,1);glEnable(GL_SCISSOR_TEST);glScissor(10,20,30,40);glClearColor(.8f,.7f,.6f,.2f);glColorMask(false,true,false,false);
   require(draw(p,128,96,128,96,32,20,true)>0,"cursor actually drew rectangles");
   require(glIsEnabled(GL_SCISSOR_TEST),"scissor enable restored");int[] scissor=new int[4];glGetIntegerv(GL_SCISSOR_BOX,scissor);require(Arrays.equals(scissor,new int[]{10,20,30,40}),"scissor box restored");
   float[] color=new float[4];glGetFloatv(GL_COLOR_CLEAR_VALUE,color);require(Arrays.equals(color,new float[]{.8f,.7f,.6f,.2f}),"clear color restored");ByteBuffer mask=MemoryUtil.memAlloc(4);try{glGetBooleanv(GL_COLOR_WRITEMASK,mask);require(mask.get(0)==0&&mask.get(1)==1&&mask.get(2)==0&&mask.get(3)==0,"color mask restored");}finally{MemoryUtil.memFree(mask);}
   require(pixel(32,75)==0x000000ff,"top-left hotspot black at exact mapped coordinate");require(pixel(33,73)==0xffffffff,"white pointer body visible");require(pixel(1,1)==background,"outside pixels preserved");
   glDisable(GL_SCISSOR_TEST);glColorMask(true,true,true,true);glClearColor(0,0,1,1);glClear(GL_COLOR_BUFFER_BIT);require(draw(p,128,96,128,96,32,20,false)==0,"disabled/hidden cursor skips drawing");require(pixel(32,75)==0x0000ffff,"hidden cursor left image intact");
   require(draw(p,64,48,128,96,16,10,true)>0&&pixel(32,75)==0x000000ff,"logical-to-framebuffer coordinate scale");require(draw(p,128,96,128,96,127,95,true)>0&&pixel(127,0)==0x000000ff,"edge clipping");require(draw(p,0,96,128,96,1,1,true)<0,"invalid size refused");require(draw(p,128,96,128,96,Double.NaN,1,true)<0,"NaN refused");long saved=p[0];p[0]=0;require(draw(p,128,96,128,96,1,1,true)<0,"missing function refused");p[0]=saved;
   int fbo=GL30C.glGenFramebuffers();GL30C.glBindFramebuffer(GL30C.GL_DRAW_FRAMEBUFFER,fbo);require(draw(p,128,96,128,96,20,20,true)>0,"draw default framebuffer from alternate FBO");require(glGetInteger(GL30C.GL_DRAW_FRAMEBUFFER_BINDING)==fbo,"original framebuffer restored");GL30C.glBindFramebuffer(GL30C.GL_DRAW_FRAMEBUFFER,0);GL30C.glDeleteFramebuffers(fbo);require(glGetError()==GL_NO_ERROR,"GL error state clean");
   System.out.println("CURSOR_GPU_REFERENCE checks="+checks);
  }finally{if(w!=0){GL.setCapabilities(null);GLFW.glfwDestroyWindow(w);}GLFW.glfwTerminate();}
 }
}
