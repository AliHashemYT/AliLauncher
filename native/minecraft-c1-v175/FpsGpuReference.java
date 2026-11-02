import java.nio.*;
import java.util.*;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.opengl.*;
import org.lwjgl.system.MemoryUtil;
import static org.lwjgl.opengl.GL11C.*;
public final class FpsGpuReference {
 static native String feed();
 static native void draw(long[] p,int w,int h);
 static native void toggle(boolean down);
 static int checks;
 static void require(boolean b,String s){if(!b)throw new AssertionError(s);++checks;}
 static int pixel(int x,int y){ByteBuffer b=MemoryUtil.memAlloc(4);try{glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,b);return b.getInt(0);}finally{MemoryUtil.memFree(b);}}
 public static void main(String[] args){
  System.load(args[0]);String metric=feed();
  require(metric.contains("\"currentTenths\":10"),"one second last frame is one FPS");
  require(metric.contains("\"averageTenths\":546"),"600-frame average uses frame time mean");
  require(metric.contains("\"onePercentLowTenths\":55"),"slowest six frame times define 1% low");
  require(GLFW.glfwInit(),"actual GLFW init");long window=0;
  try{
   GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,0);GLFW.glfwWindowHint(GLFW.GLFW_CONTEXT_VERSION_MAJOR,3);GLFW.glfwWindowHint(GLFW.GLFW_CONTEXT_VERSION_MINOR,2);GLFW.glfwWindowHint(GLFW.GLFW_OPENGL_PROFILE,GLFW.GLFW_OPENGL_CORE_PROFILE);
   window=GLFW.glfwCreateWindow(320,96,"FPS reference",0,0);require(window!=0,"actual hidden GL context");GLFW.glfwMakeContextCurrent(window);GL.createCapabilities();
   String[] names={"glGetIntegerv","glGetFloatv","glGetBooleanv","glIsEnabled","glEnable","glDisable","glBindFramebuffer","glDrawBuffer","glColorMask","glClearColor","glScissor","glClear"};long[] p=new long[12];for(int i=0;i<12;i++){p[i]=GLFW.glfwGetProcAddress(names[i]);require(p[i]!=0,names[i]);}
   glViewport(0,0,320,96);glClearColor(.2f,.3f,.4f,1);glClear(GL_COLOR_BUFFER_BIT);int background=pixel(1,1);
   glEnable(GL_SCISSOR_TEST);glScissor(10,20,30,40);glClearColor(.8f,.7f,.6f,.2f);glColorMask(false,true,false,false);
   draw(p,320,96);require(glIsEnabled(GL_SCISSOR_TEST),"scissor enable restored");int[] box=new int[4];glGetIntegerv(GL_SCISSOR_BOX,box);require(Arrays.equals(box,new int[]{10,20,30,40}),"scissor rectangle restored");
   float[] color=new float[4];glGetFloatv(GL_COLOR_CLEAR_VALUE,color);require(Arrays.equals(color,new float[]{.8f,.7f,.6f,.2f}),"clear color restored");
   ByteBuffer mask=MemoryUtil.memAlloc(4);try{glGetBooleanv(GL_COLOR_WRITEMASK,mask);require(mask.get(0)==0&&mask.get(1)==1&&mask.get(2)==0&&mask.get(3)==0,"color mask restored");}finally{MemoryUtil.memFree(mask);}
   int changed=0;for(int y=80;y<93;y++)for(int x=4;x<200;x++)if(pixel(x,y)!=background)++changed;
   require(changed>100,"actual overlay pixels on default framebuffer");require(pixel(1,1)==background,"outside image untouched");
   int fbo=GL30C.glGenFramebuffers();GL30C.glBindFramebuffer(GL30C.GL_DRAW_FRAMEBUFFER,fbo);draw(p,320,96);require(glGetInteger(GL30C.GL_DRAW_FRAMEBUFFER_BINDING)==fbo,"alternate framebuffer restored");GL30C.glBindFramebuffer(GL30C.GL_DRAW_FRAMEBUFFER,0);GL30C.glDeleteFramebuffers(fbo);
   long saved=p[1];p[1]=0;draw(p,320,96);p[1]=saved;require(glGetError()==GL_NO_ERROR,"missing function safely skipped");
   toggle(true);toggle(true);toggle(false); // mode2 -> off, held key does not cycle twice.
   glDisable(GL_SCISSOR_TEST);glColorMask(true,true,true,true);glClearColor(0,0,1,1);glClear(GL_COLOR_BUFFER_BIT);int before=pixel(7,87);draw(p,320,96);require(pixel(7,87)==before,"overlay toggle off does not draw");
   System.out.println("FPS_GPU_REFERENCE_PASS checks="+checks+" "+metric);
  }finally{if(window!=0){GL.setCapabilities(null);GLFW.glfwDestroyWindow(window);}GLFW.glfwTerminate();}
 }
}
