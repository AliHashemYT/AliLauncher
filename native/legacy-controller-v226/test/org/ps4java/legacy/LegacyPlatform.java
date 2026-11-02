package org.ps4java.legacy;
/** Host-only frame clock; never packaged. */
public final class LegacyPlatform {
 public static long frame;public static long window(){return 1;}public static long presentedFrames(){return frame;}
}
