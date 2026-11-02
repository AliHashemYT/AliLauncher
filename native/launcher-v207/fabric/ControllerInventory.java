package org.ps4java.launch;
import org.lwjgl.glfw.GLFW;
/** One render-thread census. No button states, GUIDs, serials or periodic disk writes. */
public final class ControllerInventory {
 private static boolean captured;
 public static void capture(){
  if(captured||!"/data/ps4java/launcher/v1".equals(System.getProperty("ps4java.launcher.root","")))return;
  try{
   if(GLFW.glfwGetCurrentContext()==0)return;
   captured=true;int present=0,mapped=0,orbis=0;
   for(int id=0;id<=GLFW.GLFW_JOYSTICK_LAST;id++)if(GLFW.glfwJoystickPresent(id)){
    present++;if(GLFW.glfwJoystickIsGamepad(id))mapped++;
    if("Orbis DualShock 4".equals(GLFW.glfwGetJoystickName(id)))orbis++;
   }
   System.out.println("ORBIS_CONTROLLER_INVENTORY present="+present+" mapped="+mapped+" orbisDs4="+orbis+" thread=render statesNotRecorded=true");
  }catch(Throwable e){captured=true;System.out.println("ORBIS_CONTROLLER_INVENTORY unavailable="+e.getClass().getName());}
 }
}
