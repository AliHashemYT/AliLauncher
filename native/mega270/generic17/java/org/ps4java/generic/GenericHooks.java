/* AliLauncher, created and maintained by AliHashemYT.
 * 2.70: what ClassRedirect sends the game's calls to. Loaded once, by the app class loader, next to the Orbis LWJGL
 * classes, so every class loader of the game uses this same class. Each method does the real call. */
package org.ps4java.generic;

import java.util.concurrent.atomic.AtomicLong;
import org.lwjgl.glfw.*;

public final class GenericHooks {
    static final AtomicLong frames = new AtomicLong();
    /** The game's only window; 0 before its first picture. */
    static volatile long window;
    static volatile GenericPad pad;
    private GenericHooks() {}

    public static void glfwSwapBuffers(long w) {
        GLFW.glfwSwapBuffers(w);
        window = w;
        if (frames.incrementAndGet() == 1) System.out.println("GENERIC17 first picture shown by thread " + Thread.currentThread().getName());
    }

    public static void glfwPollEvents() {
        GLFW.glfwPollEvents();
        GenericPad p = pad;
        if (p != null) p.poll();
    }

    public static void glfwSetInputMode(long w, int mode, int value) {
        GLFW.glfwSetInputMode(w, mode, value);
        GenericPad p = pad;
        if (p != null && mode == GLFW.GLFW_CURSOR) p.cursorMode(value);
    }

    public static int glfwGetKey(long w, int key) {
        GenericPad p = pad;
        return p != null && p.holds(key) ? GLFW.GLFW_PRESS : GLFW.glfwGetKey(w, key);
    }

    public static GLFWKeyCallback glfwSetKeyCallback(long w, GLFWKeyCallbackI c) {
        GenericPad p = pad;
        if (p != null) { p.window = w; p.keys = c; }
        return GLFW.glfwSetKeyCallback(w, c);
    }

    public static GLFWMouseButtonCallback glfwSetMouseButtonCallback(long w, GLFWMouseButtonCallbackI c) {
        GenericPad p = pad;
        if (p != null) { p.window = w; p.buttons = c; }
        return GLFW.glfwSetMouseButtonCallback(w, c);
    }

    public static GLFWCursorPosCallback glfwSetCursorPosCallback(long w, GLFWCursorPosCallbackI c) {
        GenericPad p = pad;
        if (p != null) { p.window = w; p.cursor = c; }
        return GLFW.glfwSetCursorPosCallback(w, c);
    }

    public static GLFWScrollCallback glfwSetScrollCallback(long w, GLFWScrollCallbackI c) {
        GenericPad p = pad;
        if (p != null) { p.window = w; p.scroll = c; }
        return GLFW.glfwSetScrollCallback(w, c);
    }

    /** The game leaves. 0 is a normal close, also from its own Quit button. */
    public static void exit(int code) {
        try { GenericGame.leaving(code); } catch (Throwable never) { System.err.println("GENERIC17 leaving: " + never); }
        System.exit(code);
    }

    /** The same as closing the window on a PC: the game saves its world and quits by itself. Any thread may do this. */
    static boolean close() {
        long w = window;
        if (w == 0) return false;
        GLFW.glfwSetWindowShouldClose(w, true);
        return true;
    }
}
