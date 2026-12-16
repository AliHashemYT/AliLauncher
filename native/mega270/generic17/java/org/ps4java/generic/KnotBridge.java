/* AliLauncher, created and maintained by AliHashemYT.
 * 2.70: called from the AliLauncher build of Fabric Loader for 1.14 to 1.20.4 (generic17/fabric/PatchLoader17.java).
 * Fabric's loader defines the game's classes itself, so it needs the same two rules GenericLoader has: LWJGL and
 * org.ps4java exist once, and the few GLFW calls go to GenericHooks. The calls are changed after Mixin ran: mods look
 * for the original ones. */
package org.ps4java.generic;

import java.io.IOException;
import java.nio.file.Path;

public final class KnotBridge {
    private KnotBridge() {}

    /** Replaces name.startsWith("java.") in KnotClassDelegate.loadClass. */
    public static boolean parentFirst(String name, String javaPrefix) { return name.startsWith(javaPrefix) || GenericLoader.shared(name); }

    /** Replaces PLATFORM_CLASS_LOADER.loadClass(name) on that branch. */
    public static Class<?> loadParent(ClassLoader parent, String name) throws ClassNotFoundException {
        return (name.startsWith("java.") ? ClassLoader.getPlatformClassLoader() : parent).loadClass(name);
    }

    /** Around every result of KnotClassDelegate.getPostMixinClassByteArray. null = no such class. */
    public static byte[] transform(String name, byte[] bytes) {
        if (bytes == null || name == null) return bytes;
        if (name.replace('/', '.').equals(GenericLoader.JNDI)) return null;
        return ClassRedirect.apply(name, bytes);
    }

    /** First line of ModContainerImpl.obtainRootPath. The read-only archive pool of the 1.20.1 route keeps few files
     *  open at a time (Fabric API alone has about 45 archives). Without the pool: Fabric's own way. */
    public static Path root(Path archive) {
        if (!Boolean.getBoolean("ps4java.zipfile.pool.enabled")) return archive;
        try { return org.ps4java.launch.ModResourceRoots.root(archive); }
        catch (IOException | RuntimeException failure) {
            System.out.println("GENERIC17 fabric: " + archive.getFileName() + " opened the normal way (" + failure + ")");
            return archive;
        }
    }
}
