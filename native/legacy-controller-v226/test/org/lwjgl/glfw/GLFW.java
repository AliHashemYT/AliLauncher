package org.lwjgl.glfw;
/** Host-only deterministic native-boundary fixture. Never packaged. */
public final class GLFW {
 public static final int GLFW_JOYSTICK_LAST=15;public static boolean present=true;public static long reads;
 public static final float[] axes={0,0,0,0,-1,-1};public static final byte[] buttons=new byte[15];
 public static boolean glfwJoystickPresent(int j){return j==0&&present;}
 public static boolean glfwJoystickIsGamepad(int j){return glfwJoystickPresent(j);}
 public static String glfwGetJoystickName(int j){return "Orbis DualShock 4";}
 public static boolean glfwGetGamepadState(int j,GLFWGamepadState s){reads++;if(!glfwJoystickPresent(j))return false;for(int i=0;i<6;i++)s.axes(i,axes[i]);for(int i=0;i<15;i++)s.buttons(i,buttons[i]);return true;}
}
