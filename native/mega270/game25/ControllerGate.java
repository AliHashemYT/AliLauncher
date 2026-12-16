/* AliLauncher, created and maintained by AliHashemYT.
 * 2.70: decides whether the Controlify in the mods folder may get Minecraft's SDL through the controller link.
 * The link implements Controlify's SDL interfaces (dev.isxander.sdl, nested as sdl-api-*.jar). An interface with a new
 * method would fail in the middle of a game, so those classes must be exactly the ones the link was built against.
 * Digest (also in contract.json, mods.controlify.sdlApi): for every dev/isxander/sdl/<Name>.class, sorted by entry
 * name, "<entry name>:<sha256>\n"; sha256 of all lines. No match: controller support in Controlify stays off and
 * AliLauncher's own controls are used. Two Controlify files, an unreadable one or none: also off. */
package org.alilauncher.port263;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;

public final class ControllerGate {
    static final String API = "dev/isxander/sdl/";
    private ControllerGate() {}

    static boolean open(Path mods) {
        try {
            Path controlify = null;
            try (var list = Files.newDirectoryStream(mods, "*.jar")) {
                for (Path jar : list) {
                    ModInfo info = ModInfo.read(jar);
                    if (info == null || !info.id.equals("controlify")) continue;
                    if (controlify != null) { System.out.println("ALI270 controller: more than one Controlify"); return false; }
                    controlify = jar;
                }
            }
            if (controlify == null) return false;
            String digest = digest(controlify);
            boolean known = Arrays.asList(FabricPins.SDL_API).contains(digest);
            System.out.println("ALI270 controller: " + controlify.getFileName() + (known ? " fits the controller link" : " has another SDL interface (" + digest + "), link off"));
            return known;
        } catch (Throwable failure) { System.out.println("ALI270 controller: gate closed (" + failure + ")"); return false; }
    }

    static String digest(Path jar) throws Exception {
        try (ZipFile zip = new ZipFile(jar.toFile())) {
            ZipEntry api = null;
            for (var e = zip.entries(); e.hasMoreElements(); ) {
                ZipEntry entry = e.nextElement();
                if (!entry.getName().matches("META-INF/(embeddedJars|jars)/sdl-api-[^/]*\\.jar")) continue;
                if (api != null || entry.getSize() > (16 << 20)) return "none";
                api = entry;
            }
            return api == null ? "none" : digest(zip.getInputStream(api).readNBytes(16 << 20));
        }
    }

    static String digest(byte[] apiJar) throws Exception {
        TreeMap<String, String> rows = new TreeMap<>();
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        try (ZipInputStream in = new ZipInputStream(new ByteArrayInputStream(apiJar))) {
            for (ZipEntry e; (e = in.getNextEntry()) != null; )
                if (e.getName().matches(API + "[^/]+\\.class")) rows.put(e.getName(), HexFormat.of().formatHex(sha.digest(in.readAllBytes())));
        }
        for (var row : rows.entrySet()) sha.update((row.getKey() + ":" + row.getValue() + "\n").getBytes(StandardCharsets.UTF_8));
        return rows.isEmpty() ? "none" : HexFormat.of().formatHex(sha.digest());
    }
}
