package org.ps4java.launch;

import java.io.*;
import java.lang.reflect.*;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Original signed game in its own loader; normal demo restrictions remain. */
public final class RealMinecraftStart {
    private static native void checkpoint(int value);
    private static boolean nativeEvents;
    private static final AtomicBoolean ended = new AtomicBoolean();
    private static volatile boolean titleObserved;
    private static volatile boolean renderLoopObserved;
    private static volatile boolean stopRequested;

    private static synchronized void event(String name, int phase) {
        System.out.println("REAL_MINECRAFT " + name);
        System.out.flush();
        if (nativeEvents && phase > 0) checkpoint(phase);
    }
    private static boolean inActualRenderLoop() {
        for (Map.Entry<Thread, StackTraceElement[]> row : Thread.getAllStackTraces().entrySet()) {
            if (!row.getKey().getName().equals("Render thread")) continue;
            for (StackTraceElement frame : row.getValue())
                if (frame.getClassName().equals("enn") && frame.getMethodName().equals("f")) return true;
        }
        return false;
    }
    private static void observe(ClassLoader loader, int seconds) {
        try {
            int stable = 0;
            String previous = "";
            long deadline = System.nanoTime() + seconds * 1_000_000_000L;
            Field screen = null, overlay = null;
            Method instance = null, stop = null;
            while (!ended.get() && System.nanoTime() < deadline) {
                Thread.sleep(200);
                if (!renderLoopObserved && !inActualRenderLoop()) continue;
                if (!renderLoopObserved) {
                    renderLoopObserved = true;
                    event("actual_render_loop_observed", 3);
                    Class<?> minecraft = Class.forName("enn", false, loader);
                    instance = minecraft.getMethod("N"); stop = minecraft.getMethod("p");
                    screen = minecraft.getField("z");
                    overlay = minecraft.getDeclaredField("aW"); overlay.setAccessible(true);
                }
                Object client = instance.invoke(null);
                if (client == null) continue;
                Object current = screen.get(client);
                String name = current == null ? "none" : current.getClass().getName();
                if (!name.equals(previous)) { event("actual_screen_" + name, 0); previous = name; }
                if (name.equals("euw") && overlay.get(client) == null) {
                    if (++stable >= 25) {
                        titleObserved = true;
                        event("actual_title_screen_stable_no_loading_overlay", 4);
                        stopRequested = true;
                        event("normal_client_stop_requested", 5);
                        stop.invoke(client);
                        return;
                    }
                } else stable = 0;
            }
            if (!ended.get()) event("title_observation_deadline_without_success", 0);
        } catch (Throwable problem) {
            event("observer_failed_" + problem.getClass().getName(), 0);
            problem.printStackTrace(System.err);
        }
    }
    private static String required(Properties p, String key) {
        String value = p.getProperty(key);
        if (value == null || value.length() > 4096 || value.indexOf('\0') >= 0)
            throw new IllegalArgumentException("Invalid launch property " + key);
        return value;
    }
    // Use the real GLFW resolver, as in the existing GPU window tests.
    private static AutoCloseable openGlProvider(ClassLoader loader) throws ReflectiveOperationException {
        Class<?> gl = Class.forName("org.lwjgl.opengl.GL", true, loader);
        Method current = gl.getMethod("getFunctionProvider");
        if (current.invoke(null) != null) return () -> {};
        Class<?> providerType = Class.forName("org.lwjgl.system.FunctionProvider", true, loader);
        Class<?> glfw = Class.forName("org.lwjgl.glfw.GLFW", true, loader);
        Object provider = Proxy.newProxyInstance(loader, new Class<?>[]{providerType}, (proxy, method, arguments) -> {
            if (method.getDeclaringClass() == Object.class) {
                if (method.getName().equals("equals")) return proxy == arguments[0];
                if (method.getName().equals("hashCode")) return System.identityHashCode(proxy);
                return "PS4 Java GLFW OpenGL provider";
            }
            if (!method.getName().equals("getFunctionAddress") || method.getParameterCount() != 1)
                throw new UnsupportedOperationException(method.toString());
            try { return glfw.getMethod("glfwGetProcAddress", method.getParameterTypes()).invoke(null, arguments); }
            catch (InvocationTargetException error) { throw error.getCause(); }
        });
        gl.getMethod("create", providerType).invoke(null, provider);
        if (current.invoke(null) != provider) throw new IllegalStateException("OpenGL provider ownership");
        event("real_glfw_opengl_provider_installed", 0);
        return () -> {
            if (current.invoke(null) == provider) {
                gl.getMethod("setCapabilities", Class.forName("org.lwjgl.opengl.GLCapabilities", false, loader)).invoke(null, new Object[]{null});
                gl.getMethod("destroy").invoke(null);
                event("owned_glfw_opengl_provider_released", 0);
            }
        };
    }
    public static int run(String configuration, String log, boolean events) throws Throwable {
        ended.set(false); titleObserved = renderLoopObserved = stopRequested = false;
        nativeEvents = events;
        Path file = Path.of(configuration).toRealPath();
        if (!Files.isRegularFile(file) || Files.size(file) > 65536)
            throw new IOException("Launch configuration bounds");
        Properties p = new Properties();
        try (Reader reader = Files.newBufferedReader(file, StandardCharsets.UTF_8)) { p.load(reader); }
        if (!required(p, "mode").equals("official-demo") || !required(p, "version").equals("1.20.1"))
            throw new IllegalArgumentException("Explicit official 1.20.1 demo required");
        int count = Integer.parseInt(required(p, "library.count"));
        if (count < 1 || count > 96) throw new IllegalArgumentException("Library count");
        URL[] urls = new URL[count + 1];
        urls[0] = Path.of(required(p, "client")).toRealPath().toUri().toURL();
        for (int i = 0; i < count; ++i) {
            Path library = Path.of(required(p, "library." + i)).toRealPath();
            if (!Files.isRegularFile(library)) throw new IOException("Missing library");
            urls[i + 1] = library.toUri().toURL();
        }
        Path game = Path.of(required(p, "gameDir")).toRealPath();
        Path assets = Path.of(required(p, "assetsDir")).toRealPath();
        if (!Files.isDirectory(game) || !Files.isRegularFile(assets.resolve("indexes/5.json")))
            throw new IOException("Game or asset root missing");
        int seconds = Integer.parseInt(required(p, "deadline.seconds"));
        if (seconds < 30 || seconds > 900) throw new IllegalArgumentException("Deadline bounds");
        PrintStream savedOut = System.out, savedErr = System.err;
        ClassLoader savedLoader = Thread.currentThread().getContextClassLoader();
        try (PrintStream output = new PrintStream(new FileOutputStream(log), true, StandardCharsets.UTF_8);
             URLClassLoader loader = new URLClassLoader(urls, RealMinecraftStart.class.getClassLoader())) {
            System.setOut(output); System.setErr(output);
            Thread.currentThread().setContextClassLoader(loader);
            // Fresh game-only logging configuration follows the redirected stream.
            String logging = p.getProperty("log4j.configuration");
            if (logging != null) {
                Class<?> configurator = Class.forName("org.apache.logging.log4j.core.config.Configurator", true, loader);
                configurator.getMethod("reconfigure", java.net.URI.class).invoke(null, Path.of(logging).toUri());
            }
            event("launch_inputs_opened", 1);
            String[] arguments = { "--username", "PS4JavaDemo", "--version", "1.20.1",
                "--gameDir", game.toString(), "--assetsDir", assets.toString(), "--assetIndex", "5",
                "--uuid", UUID.nameUUIDFromBytes("OfflinePlayer:PS4JavaDemo".getBytes(StandardCharsets.UTF_8)).toString().replace("-", ""), "--accessToken", "",
                "--userType", "legacy", "--versionType", "release", "--width", "1280",
                "--height", "720", "--demo", "--disableMultiplayer", "--disableChat" };
            Thread observer = new Thread(() -> observe(loader, seconds), "PS4 Java title observer");
            observer.setDaemon(true); observer.start();
            try (AutoCloseable provider = openGlProvider(loader)) {
                Class<?> main = Class.forName("net.minecraft.client.main.Main", true, loader);
                if (main.getClassLoader() != loader) throw new SecurityException("Client loader shadowed");
                event("official_main_invoked_demo_no_credentials", 2);
                main.getMethod("main", String[].class).invoke(null, (Object) arguments);
                event("official_main_returned", 0);
            } catch (InvocationTargetException error) {
                Throwable actual = error.getCause();
                event("official_main_threw_" + actual.getClass().getName(), 0);
                actual.printStackTrace(System.err);
                throw actual;
            } finally { ended.set(true); observer.join(3000); }
            event(titleObserved ? "title_observed" : "title_not_verified", 0);
            return titleObserved && stopRequested ? 0 : 1;
        } finally {
            Thread.currentThread().setContextClassLoader(savedLoader);
            System.setOut(savedOut); System.setErr(savedErr);
        }
    }
    public static void main(String[] args) throws Throwable {
        if (args.length != 2) throw new IllegalArgumentException("Config and log required");
        int result = run(args[0], args[1], false);
        if (result != 0) throw new IllegalStateException("Title not verified");
    }
}
