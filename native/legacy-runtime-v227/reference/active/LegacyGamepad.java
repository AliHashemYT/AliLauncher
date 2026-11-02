package org.ps4java.legacy;
/** Host-only synthetic DS4 boundary; never included in production payloads. */
public final class LegacyGamepad {
 private static long polls;
 public static final float[] axes=new float[6];public static volatile boolean available=true;
 public static void sample(){polls++;}
 public static boolean seen(){return true;}
 public static boolean connected(){return available;}
 public static String name(){return "Orbis DualShock 4";}
 public static long polls(){return polls;}
 public static float axis(int i){return available?axes[i]:0;}
 public static boolean button(int i){return false;}
 public static float povX(){return 0;}
 public static float povY(){return 0;}
}
