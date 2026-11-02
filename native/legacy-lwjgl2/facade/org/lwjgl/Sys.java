package org.lwjgl;
import org.ps4java.legacy.LegacyPlatform;
public final class Sys {
 private Sys(){}public static String getVersion(){return "2.9.4-orbis-lwjgl3";}public static void initialize(){LegacyPlatform.initialize();}public static boolean is64Bit(){return true;}
 public static long getTimerResolution(){return 1000000000L;}public static long getTime(){return System.nanoTime();}
 public static void alert(String title,String message){System.err.println("ORBIS_LEGACY_ALERT "+title+": "+message);}
 public static boolean openURL(String url){System.err.println("ORBIS_LEGACY_EXTERNAL_OPEN_UNSUPPORTED");return false;}
 public static String getClipboard(){return LegacyPlatform.clipboard();}
}
