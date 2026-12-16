/* AliLauncher, created and maintained by AliHashemYT.
 * 2.71: sends a few static calls of game, library and mod classes to GenericHooks.
 *
 * Only the constant pool changes: the method reference keeps its name and descriptor and gets another owner class, and
 * two entries are added at the end. No code, frame or line number moves, and it works for every Minecraft version
 * because it looks at LWJGL and Java names, never at the game's own (obfuscated) ones. A class that cannot be read is
 * returned as it is. */
package org.ps4java.generic;

import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

final class ClassRedirect {
    static final String GLFW = "org/lwjgl/glfw/GLFW", SYSTEM = "java/lang/System", FILES = "java/nio/file/Files", HOOKS = "org/ps4java/generic/GenericHooks";
    /** owner.name descriptor. GenericHooks has a public static method for each. */
    static final Set<String> CALLS = Set.of(
        GLFW + ".glfwSwapBuffers(J)V",
        GLFW + ".glfwPollEvents()V",
        GLFW + ".glfwSetInputMode(JII)V",
        GLFW + ".glfwGetKey(JI)I",
        GLFW + ".glfwSetKeyCallback(JLorg/lwjgl/glfw/GLFWKeyCallbackI;)Lorg/lwjgl/glfw/GLFWKeyCallback;",
        GLFW + ".glfwSetMouseButtonCallback(JLorg/lwjgl/glfw/GLFWMouseButtonCallbackI;)Lorg/lwjgl/glfw/GLFWMouseButtonCallback;",
        GLFW + ".glfwSetCursorPosCallback(JLorg/lwjgl/glfw/GLFWCursorPosCallbackI;)Lorg/lwjgl/glfw/GLFWCursorPosCallback;",
        GLFW + ".glfwSetScrollCallback(JLorg/lwjgl/glfw/GLFWScrollCallbackI;)Lorg/lwjgl/glfw/GLFWScrollCallback;",
        SYSTEM + ".exit(I)V",
        FILES + ".setLastModifiedTime(Ljava/nio/file/Path;Ljava/nio/file/attribute/FileTime;)Ljava/nio/file/Path;");
    /** Sodium 0.5 and its forks ask the operating system for the graphics cards before the game starts, to find broken PC
     * drivers. That library stops the game on a system it does not know. The answer here: no cards, so no PC workarounds. */
    static final String PROBE = "/compatibility/environment/probe/GraphicsAdapterProbe";
    static final Set<String> PROBE_CALLS = Set.of("findAdapters()V", "getAdapters()Ljava/util/Collection;");
    /** Controlify looks for a PC library (SDL through JNA) that the PS4 can not load: an error, or a page that only a
     * mouse can close. The answer here: not loaded. Controlify then reads the pad through GLFW, as in 1.20.1. */
    static final String NATIVES = "NativesManager";
    static final Set<String> NATIVES_CALLS = Set.of("isSupportedOnThisPlatform()Z", "tryOfflineLoadAndStart()Z", "maybeLoad()Ljava/util/concurrent/CompletableFuture;");
    /** "class: call" lines, for the log and the tests. */
    static final Set<String> done = ConcurrentHashMap.newKeySet();
    private static final byte[] GLFW_BYTES = GLFW.getBytes(StandardCharsets.US_ASCII), SYSTEM_BYTES = SYSTEM.getBytes(StandardCharsets.US_ASCII), FILES_BYTES = FILES.getBytes(StandardCharsets.US_ASCII), PROBE_BYTES = PROBE.getBytes(StandardCharsets.US_ASCII), NATIVES_BYTES = NATIVES.getBytes(StandardCharsets.US_ASCII);
    private ClassRedirect() {}

    private static int u2(byte[] b, int at) { return (b[at] & 255) << 8 | b[at + 1] & 255; }
    private static void u2(byte[] b, int at, int v) { b[at] = (byte) (v >> 8); b[at + 1] = (byte) v; }

    static byte[] apply(String name, byte[] original) {
        try {
            byte[] changed = redirect(name, original);
            return changed == null ? original : changed;
        } catch (RuntimeException unreadable) {
            System.out.println("GENERIC17 hooks: " + name + " left as it is (" + unreadable.getClass().getName() + ")");
            return original;
        }
    }

    /** The changed class, or null when there is nothing to change. */
    static byte[] redirect(String name, byte[] b) {
        if (b.length < 10 || b[0] != (byte) 0xca || b[1] != (byte) 0xfe || b[2] != (byte) 0xba || b[3] != (byte) 0xbe) return null;
        int count = u2(b, 8), at = 10;
        int[] start = new int[count];
        boolean seen = false;
        for (int i = 1; i < count; i++) {
            start[i] = at;
            switch (b[at]) {
                case 1 -> {
                    int n = u2(b, at + 1);
                    seen |= same(b, at + 3, n, GLFW_BYTES) || same(b, at + 3, n, SYSTEM_BYTES) || same(b, at + 3, n, FILES_BYTES) || ends(b, at + 3, n, PROBE_BYTES) || ends(b, at + 3, n, NATIVES_BYTES);
                    at += 3 + n;
                }
                case 3, 4, 9, 10, 11, 12, 17, 18 -> at += 5;
                case 5, 6 -> { at += 9; i++; }
                case 7, 8, 16, 19, 20 -> at += 3;
                case 15 -> at += 4;
                default -> throw new IllegalArgumentException("constant pool");
            }
        }
        if (!seen) return null;
        List<Integer> hits = new ArrayList<>();
        for (int i = 1; i < count; i++) {
            if (start[i] == 0 || b[start[i]] != 10) continue;
            String owner = text(b, start, u2(b, start[u2(b, start[i] + 1)] + 1));
            Set<String> calls = owner.equals(GLFW) || owner.equals(SYSTEM) || owner.equals(FILES) ? CALLS : owner.equals(name.replace('.', '/')) ? Set.of()
                : owner.endsWith(PROBE) ? PROBE_CALLS : owner.endsWith(NATIVES) && owner.contains("/controlify/") ? NATIVES_CALLS : Set.of();
            if (calls.isEmpty()) continue;
            int pair = start[u2(b, start[i] + 3)];
            String call = owner + "." + text(b, start, u2(b, pair + 1)) + text(b, start, u2(b, pair + 3));
            if (calls.contains(calls == CALLS ? call : call.substring(call.indexOf('.') + 1))) { hits.add(start[i]); done.add(name.replace('/', '.') + ": " + call.substring(call.indexOf('.') + 1, call.indexOf('('))); }
        }
        if (hits.isEmpty()) return null;
        if (count > 65533) throw new IllegalArgumentException("constant pool is full");
        byte[] hooks = HOOKS.getBytes(StandardCharsets.US_ASCII), out = new byte[b.length + 3 + hooks.length + 3];
        System.arraycopy(b, 0, out, 0, at);
        u2(out, 8, count + 2);
        for (int hit : hits) u2(out, hit + 1, count + 1);
        out[at] = 1;
        u2(out, at + 1, hooks.length);
        System.arraycopy(hooks, 0, out, at + 3, hooks.length);
        int next = at + 3 + hooks.length;
        out[next] = 7;
        u2(out, next + 1, count);
        System.arraycopy(b, at, out, next + 3, b.length - at);
        return out;
    }

    private static boolean same(byte[] b, int at, int length, byte[] text) { return length == text.length && Arrays.equals(b, at, at + length, text, 0, length); }
    private static boolean ends(byte[] b, int at, int length, byte[] text) { return length > text.length && Arrays.equals(b, at + length - text.length, at + length, text, 0, text.length); }
    private static String text(byte[] b, int[] start, int index) { int at = start[index]; return new String(b, at + 3, u2(b, at + 1), StandardCharsets.UTF_8); }
}
