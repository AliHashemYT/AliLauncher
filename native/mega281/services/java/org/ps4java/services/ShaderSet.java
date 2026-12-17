/* AliLauncher - created and maintained by AliHashemYT.
 * 2.81: BSL shaders for every game of ours that has Sodium and Iris, set to BSL's own lowest profile and turned off, so
 * the game runs as fast as before until the player turns them on (Video Settings, Shader Packs). BSL comes from its page on
 * Modrinth, the launcher does not contain it. Nothing the player has is ever changed: an iris.properties or a settings file
 * that is there already stays, and after the first time (alilauncher-shaders.ini) a removed pack stays removed. */
package org.ps4java.services;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;

final class ShaderSet {
    static final String BSL = "Q1vvjJYV", MARKER = "alilauncher-shaders.ini", SMOOTH = "preset-smooth-1.20.1.ini";
    /** Iris 1.6.4, made for the Sodium 0.4.10 of the 1.20.1 game. */
    static final String IRIS_1201 = "URWeWMAt";
    /** profile.MINIMUM of BSL's shaders.properties, as Iris writes it. */
    static final String LOWEST = "AO=false\nLIGHT_SHAFT=false\nSHADOW=false\nSHADOW_COLOR=false\nSHADOW_FILTER=false\nTAA=false\nshadowDistance=128.0\nshadowMapResolution=512\n";
    private ShaderSet() {}

    private static boolean there(Path p) { return Files.exists(p, LinkOption.NOFOLLOW_LINKS); }

    /** What was done, or empty. A problem here is never a problem of the game. */
    static String add(LauncherServicesWorker w, String id) throws Exception {
        try {
            Map<String, Object> q = Json.map("instanceId", id); Path instance = w.instance(q), game = instance.resolve("game"), mods = game.resolve("mods");
            if (there(instance.resolve(MARKER)) || there(instance.resolve("active.lock"))) return "";
            boolean smooth = there(instance.resolve(SMOOTH)), ours = smooth;
            if (!ours && Files.isRegularFile(instance.resolve(AutoMods.FILE), LinkOption.NOFOLLOW_LINKS)) ours = LauncherServicesWorker.properties(instance.resolve(AutoMods.FILE)).getProperty("mode", "").equals("auto");
            if (!ours) return "";
            Set<String> here = LauncherServicesWorker.enabledMods(mods).keySet();
            if (smooth && here.contains("sodium") && !here.contains("iris")) { w.install(Json.map("instanceId", id, "versionId", IRIS_1201)); here = LauncherServicesWorker.enabledMods(mods).keySet(); }
            if (!here.contains("iris") || !here.contains("sodium")) return ""; // Iris is not out for this version yet
            String name = AddContent.shader(w, q, BSL); Path packs = game.resolve("shaderpacks"), config = game.resolve("config");
            if (!there(packs.resolve(name + ".txt"))) LauncherServicesWorker.atomic(packs.resolve(name + ".txt"), LOWEST);
            w.mkdir(config);
            if (!there(config.resolve("iris.properties"))) LauncherServicesWorker.atomic(config.resolve("iris.properties"), "#AliLauncher: BSL, lowest settings. Turn it on in Video Settings, Shader Packs.\n"
                    + "enableShaders=false\nshaderPack=" + name + "\nmaxShadowRenderDistance=8\ndisableUpdateMessage=true\n");
            LauncherServicesWorker.atomic(instance.resolve(MARKER), "schema=1\npack=" + name + "\n");
            return "BSL shaders are ready. Turn them on in Video Settings, Shader Packs.";
        } catch (LauncherServicesWorker.Stopped stop) { throw stop; }
        catch (LauncherServicesWorker.NetworkProblem offline) { return ""; } // at the next start
        catch (IOException | RuntimeException other) { System.out.println("SHADER_SET " + id + " later: " + LauncherServicesWorker.flat(String.valueOf(other.getMessage()), 160)); return ""; }
    }

    /** mods.auto.shaders: every game that was there before 2.81. */
    static Object all(LauncherServicesWorker w) throws Exception {
        List<String> ids = new ArrayList<>(); int done = 0;
        try (DirectoryStream<Path> s = Files.newDirectoryStream(w.rootDirectory().resolve("instances"), "i-*")) { for (Path p : s) if (!there(p.resolve(MARKER)) && Files.isDirectory(p, LinkOption.NOFOLLOW_LINKS)) ids.add(p.getFileName().toString()); }
        Collections.sort(ids); for (String id : ids) { w.control(); if (!add(w, id).isEmpty()) done++; }
        return Json.map("changed", done, "message", "");
    }
}
