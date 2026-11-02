package org.ps4java.launch;

import org.lwjgl.glfw.GLFW;

/** Render-thread-only resize transaction. No replacement renderer or off-thread GL calls. */
public final class FramebufferGuard {
 public interface Target {
  int[] orbiscraft$state();
  void orbiscraft$state(int[] state);
  void orbiscraft$create(int width,int height,boolean check);
  void orbiscraft$delete();
  void orbiscraft$unbind();
 }
 private static boolean recovering;
 private static long committed,rejected,redundant;
 public static void resize(Target target,int width,int height,boolean check) {
  int[] old=target.orbiscraft$state();
  boolean valid=old[4]>=0&&old[5]>=0;
  // Console fullscreen state may change without changing the framebuffer size.
  // Do not destroy/reallocate a valid same-size render target in that case.
  if(valid&&old[0]==width&&old[1]==height){redundant++;target.orbiscraft$unbind();return;}
  if(!valid){target.orbiscraft$create(width,height,check);target.orbiscraft$unbind();return;}
  int[] detached=old.clone();detached[4]=detached[5]=detached[6]=-1;
  target.orbiscraft$state(detached);
  try {
   target.orbiscraft$create(width,height,check);
  } catch(RuntimeException allocation) {
   try{target.orbiscraft$delete();}catch(RuntimeException cleanup){allocation.addSuppressed(cleanup);}
   target.orbiscraft$state(old);target.orbiscraft$unbind();rejected++;
   System.err.println("ORBIS_FRAMEBUFFER rejected="+width+"x"+height+" retained="+old[0]+"x"+old[1]+" reason="+allocation.getClass().getSimpleName()+" detail="+allocation.getMessage());
   // Only the actual main target can request a window rollback. Shader/shadow
   // target failures must never resize the console window to their dimensions.
   if(mainTarget(target))recoverWindow(old[0],old[1]);
   else throw allocation;
   return;
  }
  int[] replacement=target.orbiscraft$state();
  // The old attachments remain live until the replacement passes vanilla's
  // complete-framebuffer check. Delete old resources with the original code.
  target.orbiscraft$state(old);
  try{target.orbiscraft$delete();}finally{target.orbiscraft$state(replacement);target.orbiscraft$unbind();}
  committed++;
  System.out.println("ORBIS_FRAMEBUFFER committed="+width+"x"+height+" old="+old[0]+"x"+old[1]+" transactional=true");
 }
 private static boolean mainTarget(Object target) {
  try{
   Class<?> mc=Class.forName(FabricNames.className("enn"),false,target.getClass().getClassLoader());
   Object instance=FabricNames.getMethod(mc,"N").invoke(null);
   return FabricNames.getMethod(mc,"f").invoke(instance)==target;
  }catch(ReflectiveOperationException failure){System.err.println("ORBIS_FRAMEBUFFER main-target-lookup-failed="+failure.getClass().getSimpleName());return false;}
 }
 private static void recoverWindow(int w,int h) {
  if(recovering)return;
  long window=GLFW.glfwGetCurrentContext();if(window==0)return;
  recovering=true;
  try{GLFW.glfwSetWindowSize(window,w,h);}finally{recovering=false;}
 }
 public static String snapshot(){return "{\"committed\":"+committed+",\"rejected\":"+rejected+",\"sameSizeRetained\":"+redundant+"}";}
}
