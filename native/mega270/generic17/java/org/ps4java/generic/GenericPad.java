/* AliLauncher, created and maintained by AliHashemYT.
 * 2.70: plays with the DualShock when no controller mod is there (Minecraft 1.13 to 1.17 have none, and a game
 * without Fabric never has one). The Orbis GLFW shows the pad as a gamepad, but the game itself ignores gamepads, so
 * the pad is turned into the keys and mouse moves of Minecraft's default controls, through the game's own callbacks.
 *
 * Menus: left stick or D-pad moves the pointer, cross = click, square = right click, circle or OPTIONS = back,
 * L1 = Shift, right stick = scroll.
 * Playing: sticks walk and look, R2 = hit, L2 = use, cross = jump, circle = sneak, square = swap hands, triangle =
 * inventory, L1/R1 = item left/right, L3 = sprint, R3 = pick block, D-pad up/down/left/right = view/drop/chat/players,
 * OPTIONS = menu.
 * A real USB keyboard and mouse work as before. Runs only on the game's render thread. */
package org.ps4java.generic;

import java.util.*;
import org.lwjgl.glfw.*;
import static org.lwjgl.glfw.GLFW.*;

final class GenericPad {
    /** Fills buttons[15] (GLFW gamepad order) and axes[6]; false = no pad. */
    interface Source { boolean read(boolean[] buttons, float[] axes); }
    static final float DEAD = 0.18f;
    /** Pointer units per second with the stick fully out, at 1280x720. Minecraft turns about 0.15 degrees per unit. */
    static final double POINTER = 900, LOOK_X = 1500, LOOK_Y = 1000;

    long window;
    GLFWKeyCallbackI keys;
    GLFWMouseButtonCallbackI buttons;
    GLFWCursorPosCallbackI cursor;
    GLFWScrollCallbackI scroll;

    private final Source source;
    private final boolean[] now = new boolean[15], before = new boolean[15];
    private final float[] axes = new float[6];
    private final Set<Integer> heldKeys = new HashSet<>(), heldButtons = new HashSet<>();
    private final double[] px = new double[1], py = new double[1];
    private final int[] width = new int[1], height = new int[1];
    private boolean playing, connected, hit, use;
    private long last;
    private double scrolled;

    GenericPad(Source source) { this.source = source; }
    GenericPad() { this(new Gamepad()); }

    private static final class Gamepad implements Source {
        private final GLFWGamepadState state = GLFWGamepadState.create();
        @Override public boolean read(boolean[] buttons, float[] axes) {
            if (!glfwJoystickIsGamepad(GLFW_JOYSTICK_1) || !glfwGetGamepadState(GLFW_JOYSTICK_1, state)) return false;
            for (int i = 0; i < 15; i++) buttons[i] = state.buttons(i) == GLFW_PRESS;
            for (int i = 0; i < 6; i++) axes[i] = state.axes(i);
            return true;
        }
    }

    boolean holds(int key) { return !heldKeys.isEmpty() && heldKeys.contains(key); }

    /** The game grabs the mouse while playing and lets it go for a menu. */
    void cursorMode(int value) {
        boolean p = value == GLFW_CURSOR_DISABLED;
        if (p != playing) { release(); playing = p; }
    }

    private void release() {
        for (int k : heldKeys.toArray(new Integer[0])) key(k, false);
        for (int b : heldButtons.toArray(new Integer[0])) button(b, false);
        hit = use = false;
    }

    private int mods() { return heldKeys.contains(GLFW_KEY_LEFT_SHIFT) ? GLFW_MOD_SHIFT : 0; }

    private void key(int key, boolean down) {
        if (down ? !heldKeys.add(key) : !heldKeys.remove(key)) return;
        if (keys != null) keys.invoke(window, key, 0, down ? GLFW_PRESS : GLFW_RELEASE, mods());
    }

    private void button(int b, boolean down) {
        if (down ? !heldButtons.add(b) : !heldButtons.remove(b)) return;
        if (buttons != null) buttons.invoke(window, b, down ? GLFW_PRESS : GLFW_RELEASE, mods());
    }

    private void tap(int key) { key(key, true); key(key, false); }
    private boolean pressed(int b) { return now[b] && !before[b]; }
    /** One key follows one pad button, but only for presses that began in this mode. */
    private void follow(int b, int key) { if (pressed(b)) key(key, true); else if (!now[b]) key(key, false); }
    private void followButton(int b, int mouse) { if (pressed(b)) button(mouse, true); else if (!now[b]) button(mouse, false); }
    private static double curve(float v) { double a = Math.abs(v); return a < DEAD ? 0 : Math.signum(v) * Math.pow((a - DEAD) / (1 - DEAD), 1.6); }

    void poll() {
        if (window == 0) return;
        long t = System.nanoTime();
        double dt = last == 0 ? 0 : Math.min(0.1, (t - last) / 1e9);
        last = t;
        System.arraycopy(now, 0, before, 0, 15);
        if (!source.read(now, axes)) {
            Arrays.fill(now, false);
            if (connected) { release(); connected = false; System.out.println("GENERIC17 pad: gone"); }
            return;
        }
        if (!connected) { connected = true; System.arraycopy(now, 0, before, 0, 15); System.out.println("GENERIC17 pad: used as keyboard and mouse"); }
        if (playing) play(dt); else menu(dt);
    }

    private void play(double dt) {
        key(GLFW_KEY_W, axes[1] < -0.35f);
        key(GLFW_KEY_S, axes[1] > 0.35f);
        key(GLFW_KEY_A, axes[0] < -0.35f);
        key(GLFW_KEY_D, axes[0] > 0.35f);
        move(curve(axes[2]) * LOOK_X * dt, curve(axes[3]) * LOOK_Y * dt, false);
        if (!playing) return;
        boolean r = axes[5] > 0, l = axes[4] > 0;
        if (r != hit) { hit = r; button(GLFW_MOUSE_BUTTON_LEFT, r); }
        if (l != use) { use = l; button(GLFW_MOUSE_BUTTON_RIGHT, l); }
        follow(GLFW_GAMEPAD_BUTTON_A, GLFW_KEY_SPACE);
        follow(GLFW_GAMEPAD_BUTTON_B, GLFW_KEY_LEFT_SHIFT);
        follow(GLFW_GAMEPAD_BUTTON_LEFT_THUMB, GLFW_KEY_LEFT_CONTROL);
        follow(GLFW_GAMEPAD_BUTTON_DPAD_RIGHT, GLFW_KEY_TAB);
        followButton(GLFW_GAMEPAD_BUTTON_RIGHT_THUMB, GLFW_MOUSE_BUTTON_MIDDLE);
        if (pressed(GLFW_GAMEPAD_BUTTON_LEFT_BUMPER)) wheel(1);
        if (pressed(GLFW_GAMEPAD_BUTTON_RIGHT_BUMPER)) wheel(-1);
        if (pressed(GLFW_GAMEPAD_BUTTON_X)) tap(GLFW_KEY_F);
        if (pressed(GLFW_GAMEPAD_BUTTON_DPAD_UP)) tap(GLFW_KEY_F5);
        if (pressed(GLFW_GAMEPAD_BUTTON_DPAD_DOWN)) tap(GLFW_KEY_Q);
        // These open a menu; the rest of this press then belongs to that menu.
        if (pressed(GLFW_GAMEPAD_BUTTON_Y)) tap(GLFW_KEY_E);
        else if (pressed(GLFW_GAMEPAD_BUTTON_DPAD_LEFT)) tap(GLFW_KEY_T);
        else if (pressed(GLFW_GAMEPAD_BUTTON_START)) tap(GLFW_KEY_ESCAPE);
    }

    private void menu(double dt) {
        double x = curve(axes[0]) * POINTER, y = curve(axes[1]) * POINTER;
        if (now[GLFW_GAMEPAD_BUTTON_DPAD_LEFT]) x -= POINTER / 3;
        if (now[GLFW_GAMEPAD_BUTTON_DPAD_RIGHT]) x += POINTER / 3;
        if (now[GLFW_GAMEPAD_BUTTON_DPAD_UP]) y -= POINTER / 3;
        if (now[GLFW_GAMEPAD_BUTTON_DPAD_DOWN]) y += POINTER / 3;
        glfwGetWindowSize(window, width, height);
        double scale = Math.max(1, height[0]) / 720.0;
        move(x * scale * dt, y * scale * dt, true);
        double s = curve(axes[3]);
        scrolled = s == 0 ? 0 : scrolled - s * 14 * dt;
        if (Math.abs(scrolled) >= 1) { int n = (int) scrolled; scrolled -= n; wheel(n); }
        follow(GLFW_GAMEPAD_BUTTON_LEFT_BUMPER, GLFW_KEY_LEFT_SHIFT);
        followButton(GLFW_GAMEPAD_BUTTON_X, GLFW_MOUSE_BUTTON_RIGHT);
        followButton(GLFW_GAMEPAD_BUTTON_A, GLFW_MOUSE_BUTTON_LEFT);
        // One of them is enough: after it the game may already be playing again.
        if (!playing && (pressed(GLFW_GAMEPAD_BUTTON_B) || pressed(GLFW_GAMEPAD_BUTTON_START))) tap(GLFW_KEY_ESCAPE);
        else if (!playing && pressed(GLFW_GAMEPAD_BUTTON_Y)) tap(GLFW_KEY_E);
    }

    private void wheel(int n) { if (scroll != null) scroll.invoke(window, 0, n); }

    private void move(double dx, double dy, boolean inside) {
        if (dx == 0 && dy == 0) return;
        glfwGetCursorPos(window, px, py);
        double x = px[0] + dx, y = py[0] + dy;
        if (inside) { x = Math.max(0, Math.min(width[0] - 1, x)); y = Math.max(0, Math.min(height[0] - 1, y)); }
        glfwSetCursorPos(window, x, y);
        if (cursor != null) cursor.invoke(window, x, y);
    }
}
