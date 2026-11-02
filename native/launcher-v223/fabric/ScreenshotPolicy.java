package org.ps4java.launch;

import java.lang.reflect.*;

/** Bound Fabrishot's temporary upscale to the actual current render size.
 * Ordinary F2, normal window mode changes and the upstream file writer remain. */
public final class ScreenshotPolicy {
 private record Api(Method width,Method height,Method resize){}
 private static final ClassValue<Api> api=new ClassValue<>(){protected Api computeValue(Class<?> task){try{Class<?> c=Class.forName("me.ramidzkh.fabrishot.MinecraftInterface",true,task.getClassLoader());return new Api(c.getMethod("getDisplayWidth"),c.getMethod("getDisplayHeight"),c.getMethod("resize",int.class,int.class));}catch(ReflectiveOperationException e){throw new IllegalStateException("Unknown pinned Fabrishot interface",e);}}};
 public static int[] dimensions(int requestedWidth,int requestedHeight,int currentWidth,int currentHeight){
  if(requestedWidth<=0||requestedHeight<=0||currentWidth<=0||currentHeight<=0)throw new IllegalArgumentException("Invalid screenshot dimensions");
  return requestedWidth>currentWidth||requestedHeight>currentHeight?new int[]{currentWidth,currentHeight}:new int[]{requestedWidth,requestedHeight};
 }
 public static void resize(int width,int height,Class<?> task)throws Throwable{
  Api a=api.get(task);int currentWidth=(int)a.width.invoke(null),currentHeight=(int)a.height.invoke(null);int[] actual=dimensions(width,height,currentWidth,currentHeight);
  if(actual[0]!=width||actual[1]!=height){
   String message="OrbisCraft: screenshot at "+actual[0]+"x"+actual[1]+"; capture upscaling is not supported in this build.";
   System.out.println("ORBIS_SCREENSHOT requested="+width+"x"+height+" actual="+actual[0]+"x"+actual[1]+" currentResolutionCapture=true upstreamWriterRetained=true");
   notice(task.getClassLoader(),message);
  }
  try{a.resize.invoke(null,actual[0],actual[1]);}catch(InvocationTargetException e){throw e.getCause();}
 }
 private static void notice(ClassLoader loader,String message){
  try{Class<?> client=Class.forName("net.minecraft.class_310",false,loader),text=Class.forName("net.minecraft.class_2561",false,loader);Object mc=client.getMethod("method_1551").invoke(null),hud=client.getField("field_1705").get(mc),chat=hud.getClass().getMethod("method_1743").invoke(hud),literal=text.getMethod("method_43470",String.class).invoke(null,message);chat.getClass().getMethod("method_1812",text).invoke(chat,literal);}
  catch(ReflectiveOperationException unavailable){System.err.println("ORBIS_SCREENSHOT notice-unavailable="+unavailable.getClass().getSimpleName());}
 }
 private ScreenshotPolicy(){}
}
