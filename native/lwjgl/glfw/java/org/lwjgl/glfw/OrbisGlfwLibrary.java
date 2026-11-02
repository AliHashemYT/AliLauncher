package org.lwjgl.glfw;
import java.nio.ByteBuffer;
import org.lwjgl.system.*;
import static org.lwjgl.system.MemoryUtil.*;
/** Bounded static GLFW function provider, independent of desktop library loaders. */
public final class OrbisGlfwLibrary extends SharedLibrary.Default {
    static { System.loadLibrary("lwjgl_glfw"); }
    private static native long moduleHandle();
    private static native long lookup(long handle,long name);
    public static native boolean dispatchCursorEvent(long window,double x,double y);
    private boolean closed;
    private OrbisGlfwLibrary() { super("glfw-orbis",moduleHandle()); }
    public static SharedLibrary open() { return new OrbisGlfwLibrary(); }
    public String getPath() { return null; }
    public long getFunctionAddress(ByteBuffer name) { return closed?0:lookup(address(),memAddress(name)); }
    public void free() { closed=true; }
}
