/* AliLauncher — created and maintained by AliHashemYT.
 * 2.68: called from the AliLauncher build of Fabric Loader 0.20.1 (fabric-loader-0.20.1-orbis.1.jar).
 *
 * - parentFirst / loadParent: Knot loads almost every class itself (child-first). On the PS4, LWJGL's
 *   natives are statically linked and bound to the app class loader's classes, and native code calls
 *   org.alilauncher.* / org.ps4java.* classes by name, so those packages must come from the parent
 *   loader, as java.* already does. (Same rule as the 1.20.1 Orbis loader's Knot patch.)
 * - transform: every raw game class Knot reads passes through here before Mixin. The four 26.4 fixes
 *   the vanilla route applies with defineClass are applied to the bytes instead: Vulkan transient
 *   buffer release, no JNA bootstrap, one pipeline compile at a time, fixed-size IO pools.
 *   A failing fix logs and leaves the class unchanged.
 * - 2.69 sharedSdl: gives Controlify the SDL3 that Minecraft already runs (ControlifySdlFix).
 * - 2.71 screenShown: the first screen of the game (ScreenHook), for judging a new set of mods.
 * - 2.73 picture: a help picture that needs java.awt is left out (PictureFix). */
package org.alilauncher.port263;

import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

public final class KnotHooks {
    static final String[] PARENT_FIRST = {"org.lwjgl.", "org.alilauncher.", "org.ps4java."};
    /** Set by FabricLaunch: the Controlify here was built with the SDL interface the controller link knows. */
    static volatile boolean link;
    /** The screen hook is in place / the game has shown its first screen. */
    static volatile boolean screenHooked, screenSeen;
    private static final Set<String> reported = ConcurrentHashMap.newKeySet();
    private KnotHooks() {}

    /** Replaces name.startsWith("java.") in KnotClassDelegate.loadClass. */
    public static boolean parentFirst(String name, String javaPrefix) {
        if (name.startsWith(javaPrefix)) return true;
        for (String p : PARENT_FIRST) if (name.startsWith(p)) return true;
        return false;
    }

    /** Replaces PLATFORM_CLASS_LOADER.loadClass(name) on that branch. */
    public static Class<?> loadParent(ClassLoader parent, String name) throws ClassNotFoundException {
        if (name.startsWith("java.")) return ClassLoader.getPlatformClassLoader().loadClass(name);
        return parent.loadClass(name);
    }

    /** Wraps every return of KnotClassDelegate.getRawClassByteArray (class or resource name). */
    public static byte[] transform(String name, byte[] bytes) {
        if (name == null || bytes == null) return bytes;
        // getRawClassByteArray has replaced its name argument with the resource name ("a/b/C.class").
        if (name.endsWith(".class")) name = name.substring(0, name.length() - 6).replace('/', '.');
        if (name.equals("net.minecraft.client.main.Main")) StartProgress.show(StartProgress.GAME, 0, 0);
        String fix = null;
        try {
            byte[] out = null;
            switch (name) {
                case PipelineCompileLock.TARGET -> { fix = "pipeline lock"; out = PipelineCompileLock.transform(bytes); }
                case JnaBootstrapFix.TARGET -> { fix = "JNA bootstrap"; out = JnaBootstrapFix.transform(bytes); }
                case IoPoolCap.TARGET -> { fix = "io pools"; out = IoPoolCap.transform(bytes); }
                case ControlifySdlFix.TARGET -> { fix = "Controlify SDL"; out = link ? ControlifySdlFix.transform(bytes) : null; }
                case TransientBufferFix.TARGET -> { fix = "transient buffers"; out = TransientBufferFix.transform(bytes); }
                case ScreenHook.TARGET -> { fix = "first screen"; out = ScreenHook.transform(bytes); screenHooked = out != null; }
                case PictureFix.TARGET -> { fix = "help pictures"; out = PictureFix.transform(bytes); }
                default -> { return bytes; }
            }
            if (reported.add(name)) System.out.println("ALI268 knot: " + fix + (out == null ? " NOT applied, the class has another shape" : " applied") + " (" + name + ")");
            return out == null ? bytes : out;
        } catch (Throwable failure) {
            if (reported.add(name)) System.out.println("ALI268 knot: " + fix + " NOT applied (" + failure + ")");
            return bytes;
        }
    }

    /** Called at the start of every Screen.init(int,int). */
    public static void screenShown(Object screen) {
        if (screenSeen) return;
        screenSeen = true;
        System.out.println("ALI271 first screen: " + screen.getClass().getName());
    }

    /** Replaces Supplier.get() in YACL's ImageRendererManager.registerOrGetImage. */
    public static Object picture(java.util.function.Supplier<?> source, Class<?> factory) {
        try { return source.get(); }
        catch (LinkageError missing) {
            if (reported.add("picture")) System.out.println("ALI273 help pictures are left out (" + missing + ")");
            return PictureFix.none(factory, missing);
        }
    }

    static final String SHARED_SDL = "com.alihashemyt.padlink.PadLink";

    /** Called by Controlify's SDLNativesLoader. Empty (controller support off, AliLauncher's own controls stay)
     *  when the AliLauncher controller mod is missing or cannot start. */
    public static java.util.Optional<?> sharedSdl(Class<?> caller) {
        try {
            Object sdl = Class.forName(SHARED_SDL, true, caller.getClassLoader()).getMethod("open").invoke(null);
            return java.util.Optional.ofNullable(sdl);
        } catch (Throwable failure) {
            Throwable cause = failure instanceof java.lang.reflect.InvocationTargetException && failure.getCause() != null ? failure.getCause() : failure;
            System.out.println("ALI269 controller: shared SDL not available (" + cause + ")");
            return java.util.Optional.empty();
        }
    }
}
