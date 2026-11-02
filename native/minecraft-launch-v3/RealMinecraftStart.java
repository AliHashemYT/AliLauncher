package org.ps4java.launch;

import java.io.PrintWriter;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;

/** Runs unchanged Mojang Main. Observes the actual mapped title-screen class.
 * No substitute menu, class transformation, entitlement or TLS overrides.
 */
public final class RealMinecraftStart {
    private static final AtomicBoolean ended = new AtomicBoolean();
    private static volatile boolean titleObserved;
    private static volatile boolean renderLoopObserved;

    private static synchronized void event(String name) {
        System.out.println("REAL_MINECRAFT " + name);
        System.out.flush();
    }

    private static boolean inActualRenderLoop() {
        for (Map.Entry<Thread, StackTraceElement[]> row : Thread.getAllStackTraces().entrySet()) {
            if (!row.getKey().getName().equals("Render thread")) continue;
            for (StackTraceElement frame : row.getValue()) {
                if (frame.getClassName().equals("enn") && frame.getMethodName().equals("f"))
                    return true; // Official 1.20.1 mappings: Minecraft.runTick(boolean).
            }
        }
        return false;
    }

    private static void observe(ClassLoader loader) {
        try {
            int stable = 0;
            String previousScreen = "";
            long deadline = System.nanoTime() + 300_000_000_000L;
            Class<?> minecraft = null;
            Field screen = null;
            Field overlay = null;
            Method instance = null;
            Method stop = null;
            while (!ended.get() && System.nanoTime() < deadline) {
                Thread.sleep(200);
                if (!renderLoopObserved && !inActualRenderLoop()) continue;
                if (!renderLoopObserved) {
                    renderLoopObserved = true;
                    event("actual_render_loop_observed");
                    // Wait until actual runTick execution before inspecting static
                    // state; do not initialize the client on this observer thread.
                    minecraft = Class.forName("enn", false, loader);
                    instance = minecraft.getMethod("N");
                    stop = minecraft.getMethod("p");
                    screen = minecraft.getField("z");
                    overlay = minecraft.getDeclaredField("aW");
                    overlay.setAccessible(true);
                }
                Object client = instance.invoke(null);
                if (client == null) continue;
                Object current = screen.get(client);
                String screenName = current == null ? "none" : current.getClass().getName();
                if (!screenName.equals(previousScreen)) {
                    event("actual_screen_" + screenName);
                    previousScreen = screenName;
                }
                if (current != null && current.getClass().getName().equals("euw")
                        && overlay.get(client) == null) {
                    if (++stable >= 10) {
                        titleObserved = true;
                        event("actual_title_screen_stable_no_loading_overlay");
                        // Automatic test stops via Minecraft's own normal stop.
                        stop.invoke(client);
                        event("normal_client_stop_requested");
                        return;
                    }
                } else stable = 0;
            }
            if (!ended.get()) event("title_observation_deadline_without_success");
        } catch (Throwable problem) {
            event("observer_failed_" + problem.getClass().getName());
            problem.printStackTrace(System.err);
        }
    }

    public static void main(String[] arguments) throws Throwable {
        ended.set(false);
        titleObserved = renderLoopObserved = false;
        if (arguments.length == 0 || !java.util.List.of(arguments).contains("--demo"))
            throw new IllegalArgumentException("Explicit built-in demo test required");
        ClassLoader loader = Thread.currentThread().getContextClassLoader();
        Thread observer = new Thread(() -> observe(loader), "PS4 Java title observer");
        observer.setDaemon(true);
        observer.start();
        try {
            event("official_main_invoked_demo_no_credentials");
            Class<?> main = Class.forName("net.minecraft.client.main.Main", true, loader);
            main.getMethod("main", String[].class).invoke(null, (Object) arguments);
            event("official_main_returned");
        } catch (InvocationTargetException problem) {
            Throwable actual = problem.getCause();
            event("official_main_threw_" + actual.getClass().getName());
            actual.printStackTrace(System.err);
            throw actual;
        } finally {
            ended.set(true);
            observer.join(3000);
            event(titleObserved ? "title_observed" : "title_not_verified");
        }
    }
}
