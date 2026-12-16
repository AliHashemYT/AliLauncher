/* AliLauncher, created and maintained by AliHashemYT. PC tests only: pictures, a virtual pointer, and a script that
 * plays one round. Runs on the game's render thread, from the patched GLFW class. */
package org.ps4java.generic;

import java.awt.image.BufferedImage;
import java.io.File;
import java.nio.ByteBuffer;
import java.nio.DoubleBuffer;
import java.util.*;
import org.lwjgl.glfw.*;
import org.lwjgl.opengl.*;
import static org.lwjgl.glfw.GLFW.*;

public final class HostInput {
    private static double x = 640, y = 360;
    private static GLFWCursorPosCallbackI move;
    private static GLFWMouseButtonCallbackI button;
    private static GLFWKeyCallbackI key;
    private static GLFWWindowFocusCallbackI focus;
    private static long frames;
    static volatile boolean playing, sigterm;
    private static final Set<Integer> held = new HashSet<>();

    // GLFW

    public static void glfwCreateWindow(int w, int h, CharSequence t, long m, long s) {
        glfwWindowHint(GLFW_FOCUSED, GLFW_FALSE);
        glfwWindowHint(GLFW_FOCUS_ON_SHOW, GLFW_FALSE);
        System.out.println("HOST window " + w + "x" + h);
    }
    public static GLFWCursorPosCallback glfwSetCursorPosCallback(long w, GLFWCursorPosCallbackI c) { move = c; return null; }
    public static GLFWMouseButtonCallback glfwSetMouseButtonCallback(long w, GLFWMouseButtonCallbackI c) { button = c; return null; }
    public static GLFWKeyCallback glfwSetKeyCallback(long w, GLFWKeyCallbackI c) { key = c; return null; }
    public static GLFWCharCallback glfwSetCharCallback(long w, GLFWCharCallbackI c) { return null; }
    public static GLFWCharModsCallback glfwSetCharModsCallback(long w, GLFWCharModsCallbackI c) { return null; }
    public static GLFWScrollCallback glfwSetScrollCallback(long w, GLFWScrollCallbackI c) { return null; }
    public static GLFWWindowFocusCallback glfwSetWindowFocusCallback(long w, GLFWWindowFocusCallbackI c) { focus = c; return null; }
    public static void glfwSetCursorPos(long w, double nx, double ny) { x = nx; y = ny; }
    public static void glfwGetCursorPos(long w, double[] px, double[] py) { if (px != null) px[0] = x; if (py != null) py[0] = y; }
    public static void glfwGetCursorPos(long w, DoubleBuffer px, DoubleBuffer py) { if (px != null) px.put(px.position(), x); if (py != null) py.put(py.position(), y); }
    public static int glfwGetKey(long w, int k) { return held.contains(k) ? GLFW_PRESS : GLFW_RELEASE; }
    public static int glfwGetMouseButton(long w, int b) { return held.contains(-1 - b) ? GLFW_PRESS : GLFW_RELEASE; }
    public static void glfwSetInputMode(long w, int mode, int value) {
        if (mode != GLFW_CURSOR) return;
        boolean p = value == GLFW_CURSOR_DISABLED;
        if (p != playing) System.out.println("HOST " + (p ? "playing" : "menu"));
        playing = p;
    }

    // The player: a pad when the game has GenericPad, keyboard and mouse when a controller mod is there.

    private static double wantX, wantY;
    private static boolean aim, cross;
    private static final boolean[] pad = new boolean[15];
    private static final float[] sticks = new float[6];

    static GenericPad.Source source() {
        return (buttons, axes) -> {
            System.arraycopy(pad, 0, buttons, 0, 15);
            System.arraycopy(sticks, 0, axes, 0, 6);
            axes[4] = sticks[4] > 0 ? 1 : -1;
            axes[5] = sticks[5] > 0 ? 1 : -1;
            if (aim) { axes[0] = stick(wantX - x); axes[1] = stick(wantY - y); }
            buttons[GLFW_GAMEPAD_BUTTON_A] |= cross;
            return true;
        };
    }

    private static float stick(double far) {
        if (Math.abs(far) < 2) return 0;
        double full = Math.min(1, Math.abs(far) / 120);
        return (float) (Math.signum(far) * (GenericPad.DEAD + (1 - GenericPad.DEAD) * Math.pow(Math.max(0.03, full), 1 / 1.6)));
    }

    /** One step per picture; true = finished. */
    private interface Step { boolean run(long ms) throws Exception; }
    private static final Deque<Step> steps = new ArrayDeque<>();
    private static long began;

    private static void step(Step s) { steps.add(s); }
    static void waitFor(long ms) { step(t -> t >= ms); }
    static void shot(String name) { step(t -> { picture(name); return true; }); }

    static void click(double cx, double cy) {
        step(t -> {
            if (GenericHooks.pad == null) { x = cx; y = cy; move.invoke(GenericHooks.window, cx, cy); return true; }
            wantX = cx; wantY = cy; aim = true;
            if (Math.abs(cx - x) < 4 && Math.abs(cy - y) < 4) { aim = false; return true; }
            if (t > 15000) { aim = false; throw new IllegalStateException("the pad pointer did not arrive: " + x + "," + y); }
            return false;
        });
        waitFor(150);
        step(t -> { if (GenericHooks.pad == null) press(0, true); else cross = true; return true; });
        waitFor(120);
        step(t -> { if (GenericHooks.pad == null) press(0, false); else cross = false; return true; });
        waitFor(300);
    }

    private static void press(int b, boolean down) {
        if (down) held.add(-1 - b); else held.remove(-1 - b);
        button.invoke(GenericHooks.window, b, down ? GLFW_PRESS : GLFW_RELEASE, 0);
    }

    private static void key(int k, boolean down) {
        if (down) held.add(k); else held.remove(k);
        key.invoke(GenericHooks.window, k, 0, down ? GLFW_PRESS : GLFW_RELEASE, 0);
    }

    /** One control for a while: the pad button, or the key that does the same. */
    static void hold(int padButton, int k, long ms) {
        step(t -> { if (GenericHooks.pad == null) key(k, true); else pad[padButton] = true; return true; });
        waitFor(ms);
        step(t -> { if (GenericHooks.pad == null) key(k, false); else pad[padButton] = false; return true; });
        waitFor(250);
    }

    static void walk(long ms, float turn) {
        step(t -> { if (GenericHooks.pad == null) key(GLFW_KEY_W, true); else sticks[1] = -1; return true; });
        step(t -> {
            if (GenericHooks.pad == null) { if (turn != 0) { x += turn * 8; move.invoke(GenericHooks.window, x, y); } } else sticks[2] = turn;
            return t >= ms;
        });
        step(t -> { if (GenericHooks.pad == null) key(GLFW_KEY_W, false); else { sticks[1] = 0; sticks[2] = 0; } return true; });
    }

    static void hit(long ms) {
        step(t -> { if (GenericHooks.pad == null) press(0, true); else sticks[5] = 1; return true; });
        waitFor(ms);
        step(t -> { if (GenericHooks.pad == null) press(0, false); else sticks[5] = 0; return true; });
    }

    /** The title: the four corners differ for 4 s (a loading picture has one colour), and nothing is loading. */
    static void title(long limit) {
        long[] since = {0};
        step(t -> {
            if (t > limit) { picture("no-title"); throw new IllegalStateException("no title after " + limit + " ms"); }
            if (t / 250 == since[0] >> 40) return false;
            long good = since[0] & 0xffffffffffL;
            int[] c = corners();
            boolean one = c[0] == c[1] && c[1] == c[2] && c[2] == c[3];
            if (one) good = 0; else if (good == 0) good = Math.max(1, t);
            since[0] = t / 250 << 40 | good;
            return good != 0 && t - good > 4000;
        });
    }

    static void playing(long limit) {
        step(t -> {
            if (t > limit) { picture("no-world"); throw new IllegalStateException("not in the world after " + limit + " ms"); }
            return playing;
        });
    }

    static void run(String text, Runnable r) { step(t -> { System.out.println("HOST " + text); r.run(); return true; }); }

    public static void glfwSwapBuffers(long w) {
        GenericHooks.window = w;
        if (++frames == 5 && focus != null) focus.invoke(w, true);
        long now = System.nanoTime() / 1_000_000;
        if (began == 0) began = now;
        Step s = steps.peek();
        if (s == null) return;
        try {
            if (s.run(now - began)) { steps.poll(); began = 0; }
        } catch (Throwable failure) {
            steps.clear();
            System.out.println("HOST FAILED " + failure);
            GenericHooks.close();
        }
    }

    // Pictures

    private static int[] corners() {
        int old = GL11.glGetInteger(GL30.GL_READ_FRAMEBUFFER_BINDING);
        GL30.glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, 0);
        int[] out = new int[4];
        int[][] at = {{8, 8}, {1270, 8}, {8, 710}, {1270, 400}};
        ByteBuffer b = ByteBuffer.allocateDirect(16);
        for (int i = 0; i < 4; i++) { GL11.glReadPixels(at[i][0], at[i][1], 1, 1, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, b); out[i] = b.getInt(0) >>> 8; }
        GL30.glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, old);
        return out;
    }

    static void picture(String name) throws Exception {
        int w = 1280, h = 720, old = GL11.glGetInteger(GL30.GL_READ_FRAMEBUFFER_BINDING);
        GL30.glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, 0);
        ByteBuffer b = ByteBuffer.allocateDirect(w * h * 4);
        GL11.glReadPixels(0, 0, w, h, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, b);
        GL30.glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, old);
        BufferedImage i = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        for (int py = 0; py < h; py++) for (int px = 0; px < w; px++) {
            int o = (px + (h - 1 - py) * w) * 4;
            i.setRGB(px, py, (b.get(o) & 255) << 16 | (b.get(o + 1) & 255) << 8 | b.get(o + 2) & 255);
        }
        javax.imageio.ImageIO.write(i, "png", new File(System.getProperty("host.shots"), name + ".png"));
        System.out.println("HOST picture " + name + " pictures so far " + frames);
    }
}
