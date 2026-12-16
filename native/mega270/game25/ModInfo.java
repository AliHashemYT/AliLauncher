/* AliLauncher, created and maintained by AliHashemYT.
 * 2.70: what a mod file says about itself, and whether it accepts this Minecraft version.
 * The version question is answered by the packaged Fabric Loader's own classes (the same code that decides at the real
 * start), in a throwaway class loader. If they cannot answer, the answer is "unknown" and nothing is added. */
package org.alilauncher.port263;

import java.lang.reflect.Method;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import org.ps4java.services.Json;

final class ModInfo {
    final String id;
    /** depends.minecraft: accepted when any of these ranges fits; empty = no statement. */
    final List<String> minecraft;
    private ModInfo(String id, List<String> minecraft) { this.id = id; this.minecraft = minecraft; }

    /** Null when the file is not a readable Fabric mod. */
    static ModInfo read(Path jar) {
        try (ZipFile zip = new ZipFile(jar.toFile())) {
            ZipEntry entry = zip.getEntry("fabric.mod.json");
            if (entry == null || entry.getSize() > (1 << 20)) return null;
            // Some mods have real line ends inside strings; Fabric reads them, the strict parser does not.
            String text = new String(zip.getInputStream(entry).readNBytes(1 << 20), StandardCharsets.UTF_8).replace("\uFEFF", "").replaceAll("[\\x00-\\x1f]", " ");
            Map<String, Object> root = Json.object(Json.parse(text));
            Object depends = root.get("depends"), range = depends instanceof Map<?, ?> m ? m.get("minecraft") : null;
            List<String> ranges = new ArrayList<>();
            if (range instanceof Collection<?> many) for (Object o : many) ranges.add(String.valueOf(o));
            else if (range != null) ranges.add(String.valueOf(range));
            Object id = root.get("id");
            return id == null ? null : new ModInfo(String.valueOf(id), ranges);
        } catch (Exception notReadable) { return null; }
    }

    /** True only when the loader's own code says that one of the ranges contains this Minecraft version. */
    static boolean accepts(Path fabricRoot, List<String> ranges, String minecraft) {
        if (ranges.isEmpty()) return true;
        List<URL> urls = new ArrayList<>();
        try {
            for (String[] pin : FabricPins.LIBS) urls.add(fabricRoot.resolve(pin[0]).toUri().toURL());
            try (URLClassLoader loader = new URLClassLoader("alilauncher-ranges", urls.toArray(URL[]::new), ClassLoader.getPlatformClassLoader())) {
                Class<?> lookup = loader.loadClass("net.fabricmc.loader.impl.game.minecraft.McVersionLookup");
                Object release = lookup.getMethod("getRelease", String.class).invoke(null, minecraft);
                Object normal = lookup.getMethod("normalizeVersion", String.class, String.class).invoke(null, minecraft, release);
                Object version = loader.loadClass("net.fabricmc.loader.api.Version").getMethod("parse", String.class).invoke(null, normal);
                Method parse = loader.loadClass("net.fabricmc.loader.api.metadata.version.VersionPredicate").getMethod("parse", String.class);
                for (String range : ranges)
                    if (((java.util.function.Predicate<Object>) parse.invoke(null, range)).test(version)) return true;
            }
        } catch (Throwable unknown) { System.out.println("ALI270 mods: cannot compare " + ranges + " with " + minecraft + " (" + unknown + ")"); }
        return false;
    }
}
