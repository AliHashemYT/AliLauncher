package org.ps4java.legacy;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.glfw.GLFWGamepadState;
/** Reuses the proven native GLFW gamepad path. One native snapshot per rendered frame. */
public final class LegacyGamepad {
 private static final GLFWGamepadState state=GLFWGamepadState.create();
 private static final int[] ORDER={1,0,3,2,4,5};
 private static final float[] axes=new float[6];private static final boolean[] buttons=new boolean[10];
 private static long frame=Long.MIN_VALUE,nextDiscovery;private static int joystick=-1;private static boolean connected,seen;
 private static String name="DualShock 4 (Orbis GLFW)";private static long polls;
 private LegacyGamepad(){}
 public static void sample(){
  if(LegacyPlatform.window()==0)return;long nowFrame=LegacyPlatform.presentedFrames();if(frame==nowFrame)return;frame=nowFrame;
  long now=System.nanoTime();if(joystick<0&&now>=nextDiscovery){nextDiscovery=now+1_000_000_000L;for(int j=0;j<=GLFW.GLFW_JOYSTICK_LAST;j++)if(GLFW.glfwJoystickPresent(j)&&GLFW.glfwJoystickIsGamepad(j)){joystick=j;String n=GLFW.glfwGetJoystickName(j);if(n!=null)name=n;break;}}
  boolean available=joystick>=0&&GLFW.glfwJoystickPresent(joystick)&&GLFW.glfwGetGamepadState(joystick,state);polls++;
  if(available){seen=true;for(int i=0;i<6;i++){float a=state.axes(ORDER[i]);a=Float.isFinite(a)?Math.max(-1,Math.min(1,a)):(i>=4?-1:0);
   // Genuine Joypad's generic LWJGL defaults expect zero-rest LT positive /
   // RT negative. GLFW exposes both triggers with -1 rest and +1 pressed.
   // Keep modern GLFW untouched; convert only this legacy mod-facing boundary.
   axes[i]=i==4?(a+1)*.5f:i==5?-(a+1)*.5f:a;
  }for(int i=0;i<8;i++)buttons[i]=state.buttons(i)!=0;buttons[8]=state.buttons(9)!=0;buttons[9]=state.buttons(10)!=0;}
  else{java.util.Arrays.fill(axes,0);java.util.Arrays.fill(buttons,false);joystick=-1;}
  connected=available;
 }
 public static boolean seen(){sample();return seen;}public static boolean connected(){sample();return connected;}
 public static String name(){sample();return name;}public static long polls(){return polls;}
 public static float axis(int i){sample();return axes[i];}public static boolean button(int i){sample();return buttons[i];}
 public static float povX(){sample();return !connected?0:(state.buttons(12)!=0?1:0)-(state.buttons(14)!=0?1:0);}
 public static float povY(){sample();return !connected?0:(state.buttons(13)!=0?1:0)-(state.buttons(11)!=0?1:0);}
}
