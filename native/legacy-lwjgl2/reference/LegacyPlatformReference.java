package org.ps4java.legacy;
import java.net.*;
import java.nio.file.*;
import java.lang.reflect.*;
import org.lwjgl.glfw.*;
import static org.lwjgl.glfw.GLFW.*;
/** Actual hidden native window plus child-facade event semantics; no physical USB claim. */
public final class LegacyPlatformReference {
 private static int checks;
 private static void check(boolean yes,String why){checks++;if(!yes)throw new AssertionError(why);}
 private static Object call(Class<?> c,String method,Class<?>[] types,Object...args)throws Exception{return c.getMethod(method,types).invoke(null,args);}
 private static Object call(Class<?> c,String method)throws Exception{return call(c,method,new Class<?>[0]);}
 public static void main(String[]args)throws Exception{
  System.setProperty("ps4java.legacy.hidden","true");URLClassLoader child=new URLClassLoader(new URL[]{Path.of(args[0]).toUri().toURL(),Path.of(args[1]).toUri().toURL()},LegacyPlatformReference.class.getClassLoader()){
   protected Class<?> loadClass(String n,boolean resolve)throws ClassNotFoundException{synchronized(getClassLoadingLock(n)){Class<?> c=findLoadedClass(n);if(c==null&&n.startsWith("org.lwjgl."))try{c=findClass(n);}catch(ClassNotFoundException e){}if(c==null)c=super.loadClass(n,false);if(resolve)resolveClass(c);return c;}}
  };
  Class<?> display=child.loadClass("org.lwjgl.opengl.Display"),keyboard=child.loadClass("org.lwjgl.input.Keyboard"),mouse=child.loadClass("org.lwjgl.input.Mouse"),sys=child.loadClass("org.lwjgl.Sys");
  check(display.getClassLoader()==child,"LWJGL2 facade is child loaded");check(LegacyPlatform.class.getClassLoader()!=child,"Actual LWJGL3 backend stays parent loaded");
  try{
   call(display,"create");check((boolean)call(display,"isCreated"),"Display created");check((int)call(display,"getWidth")==1280&&(int)call(display,"getHeight")==720,"Actual framebuffer dimensions");
   call(keyboard,"create");call(mouse,"create");long w=LegacyPlatform.window();
   GLFWKeyCallback key=glfwSetKeyCallback(w,null);glfwSetKeyCallback(w,key);GLFWCharCallback chars=glfwSetCharCallback(w,null);glfwSetCharCallback(w,chars);
   key.invoke(w,GLFW_KEY_W,0,GLFW_PRESS,0);check((boolean)call(keyboard,"isKeyDown",new Class<?>[]{int.class},17),"W scan code mapping");chars.invoke(w,'w');check((boolean)call(keyboard,"next"),"Buffered W event");check((int)call(keyboard,"getEventKey")==17&&(char)call(keyboard,"getEventCharacter")=='w',"Key and character paired");check((boolean)call(keyboard,"getEventKeyState"),"Press state");
   key.invoke(w,GLFW_KEY_W,0,GLFW_REPEAT,0);chars.invoke(w,'w');check(!(boolean)call(keyboard,"next"),"Key and text repeat disabled");call(keyboard,"enableRepeatEvents",new Class<?>[]{boolean.class},true);key.invoke(w,GLFW_KEY_W,0,GLFW_REPEAT,0);check((boolean)call(keyboard,"next")&&(boolean)call(keyboard,"isRepeatEvent"),"Repeat enabled");
   key.invoke(w,GLFW_KEY_W,0,GLFW_RELEASE,0);check(!(boolean)call(keyboard,"isKeyDown",new Class<?>[]{int.class},17),"Release state clears");check((boolean)call(keyboard,"next")&&!(boolean)call(keyboard,"getEventKeyState"),"Buffered release");
   key.invoke(w,GLFW_KEY_LEFT,0,GLFW_PRESS,0);check((boolean)call(keyboard,"next")&&(int)call(keyboard,"getEventKey")==203,"Arrow key mapping");
   GLFWCursorPosCallback cursor=glfwSetCursorPosCallback(w,null);glfwSetCursorPosCallback(w,cursor);GLFWMouseButtonCallback button=glfwSetMouseButtonCallback(w,null);glfwSetMouseButtonCallback(w,button);GLFWScrollCallback wheel=glfwSetScrollCallback(w,null);glfwSetScrollCallback(w,wheel);
   cursor.invoke(w,640,360);call(mouse,"getDX");call(mouse,"getDY");cursor.invoke(w,650,350);check((int)call(mouse,"getDX")==10&&(int)call(mouse,"getDY")==10,"Relative deltas use LWJGL2 upward Y");check((int)call(mouse,"getX")==650&&(int)call(mouse,"getY")==369,"Absolute coordinates inverted once");
   button.invoke(w,0,GLFW_PRESS,0);check((boolean)call(mouse,"isButtonDown",new Class<?>[]{int.class},0),"Primary button");button.invoke(w,0,GLFW_RELEASE,0);check(!(boolean)call(mouse,"isButtonDown",new Class<?>[]{int.class},0),"Primary release");
   wheel.invoke(w,0,-1);check((int)call(mouse,"getDWheel")==-120,"Legacy wheel unit");check((int)call(mouse,"getDWheel")==0,"Wheel consumed once");boolean found=false;while((boolean)call(mouse,"next")){if((int)call(mouse,"getEventDWheel")==-120){found=true;check((long)call(mouse,"getEventNanoseconds")>0,"Mouse timestamp");}}check(found,"Buffered wheel event");
   call(mouse,"setGrabbed",new Class<?>[]{boolean.class},true);check((boolean)call(mouse,"isGrabbed"),"Capture mode set");call(mouse,"setGrabbed",new Class<?>[]{boolean.class},false);check(!(boolean)call(mouse,"isGrabbed"),"Capture mode released");
   long time=(long)call(sys,"getTime");Thread.sleep(2);check((long)call(sys,"getTime")>time,"Monotonic legacy timer");
   call(display,"update");
  }finally{call(display,"destroy");check(!(boolean)call(display,"isCreated"),"Window destroyed");child.close();}
  System.out.println("ORBIS_LEGACY_PLATFORM_REFERENCE_PASS checks="+checks+" actualHostGLFW=true childFacade=true parentNative=true physicalUSB=false");
 }
}
