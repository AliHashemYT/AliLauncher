package org.lwjgl.glfw;
/** One joined Java worker owns the borrowed native VideoOut consumer. */
public final class Ps4JavaFrame {
    static {System.loadLibrary("lwjgl_glfw");}
    private Ps4JavaFrame() {}
    public static native int installHooks();
    public static native int closeDevices();
    public static native long metric(int item);
}
