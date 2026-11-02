package org.lwjgl.glfw;
/** Original lifecycle/diagnostic metrics; ordinary input remains GLFW's API. */
public final class Ps4JavaPhysicalInput {
    static { System.loadLibrary("lwjgl_glfw"); }
    private Ps4JavaPhysicalInput() {}
    public static native int installHooks();
    public static native int closeDevices();
    public static native long metric(int item);
}
