/* AliLauncher - created and maintained by AliHashemYT.
 * 2.82: Complementary Reimagined for every game of ours that has Sodium and Iris, set to its own lowest profile and turned off, so
 * the game runs as fast as before until the player turns them on (Video Settings, Shader Packs). It comes unchanged from its page on
 * Modrinth, as its licence asks; the launcher does not contain it. 2.79 to 2.81 did this with BSL, which crashed on the PS4: those games get it once more. Nothing the player has is ever changed: an iris.properties or a settings file
 * that is there already stays, and after the first time (alilauncher-shaders.ini) a removed pack stays removed. */
package org.ps4java.services;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;

final class ShaderSet {
    static final String COMPLEMENTARY = "HVnmMxH1", MARKER = "alilauncher-shaders.ini", SMOOTH = "preset-smooth-1.20.1.ini";
    /** Iris 1.6.4, made for the Sodium 0.4.10 of the 1.20.1 game. */
    static final String IRIS_1201 = "URWeWMAt";
    /** profile.POTATO of its shaders.properties, as Iris writes it. */
    static final String LOWEST = "ANISOTROPIC_FILTER=0\nBLOCK_REFLECT_QUALITY=0\nCLOUD_QUALITY=1\nCOLORED_LIGHTING=0\nDETAIL_QUALITY=0\nENTITY_SHADOW=-1\nFXAA_DEFINE=-1\nLIGHTSHAFT_QUALI_DEFINE=0\nRAIN_PUDDLES=0\nSHADOW_QUALITY=-1\nSSAO_QUALI_DEFINE=2\nWATER_REFLECT_QUALITY=1\nWORLD_SPACE_REFLECTIONS=-1\nshadowDistance=64.0\n";
    private ShaderSet() {}

    private static boolean there(Path p) { return Files.exists(p, LinkOption.NOFOLLOW_LINKS); }

    /** Done already, and not with the BSL of 2.79 to 2.81. */
    private static boolean done(Path instance) {
        if (!there(instance.resolve(MARKER))) return false;
        try { return !LauncherServicesWorker.properties(instance.resolve(MARKER)).getProperty("pack", "").startsWith("BSL"); } catch (Exception unreadable) { return true; }
    }

    /** What was done, or empty. A problem here is never a problem of the game. */
    static String add(LauncherServicesWorker w, String id) throws Exception {
        try {
            Map<String, Object> q = Json.map("instanceId", id); Path instance = w.instance(q), game = instance.resolve("game"), mods = game.resolve("mods");
            if (done(instance) || there(instance.resolve("active.lock"))) return "";
            boolean smooth = there(instance.resolve(SMOOTH)), ours = smooth;
            if (!ours && Files.isRegularFile(instance.resolve(AutoMods.FILE), LinkOption.NOFOLLOW_LINKS)) ours = LauncherServicesWorker.properties(instance.resolve(AutoMods.FILE)).getProperty("mode", "").equals("auto");
            if (!ours) return "";
            Set<String> here = LauncherServicesWorker.enabledMods(mods).keySet();
            if (smooth && here.contains("sodium") && !here.contains("iris")) { w.install(Json.map("instanceId", id, "versionId", IRIS_1201)); here = LauncherServicesWorker.enabledMods(mods).keySet(); }
            if (!here.contains("iris") || !here.contains("sodium")) return ""; // Iris is not out for this version yet
            String name = AddContent.shader(w, q, COMPLEMENTARY); Path packs = game.resolve("shaderpacks"), config = game.resolve("config");
            if (!there(packs.resolve(name + ".txt"))) LauncherServicesWorker.atomic(packs.resolve(name + ".txt"), LOWEST);
            w.mkdir(config);
            if (!there(config.resolve("iris.properties"))) LauncherServicesWorker.atomic(config.resolve("iris.properties"), "#AliLauncher: Complementary Reimagined, lowest settings. Turn it on in Video Settings, Shader Packs.\n"
                    + "enableShaders=false\nshaderPack=" + name + "\nmaxShadowRenderDistance=8\ndisableUpdateMessage=true\n");
            else { // BSL chosen by us, and the player never turned shaders on: choose the new one
                String now = Files.readString(config.resolve("iris.properties"));
                if (there(instance.resolve(MARKER)) && now.contains("enableShaders=false") && now.matches("(?s).*(^|\n)shaderPack=BSL[^\n]*\n.*")) LauncherServicesWorker.atomic(config.resolve("iris.properties"), now.replaceFirst("(?m)^shaderPack=BSL.*$", "shaderPack=" + java.util.regex.Matcher.quoteReplacement(name)));
            }
            LauncherServicesWorker.atomic(instance.resolve(MARKER), "schema=1\npack=" + name + "\n");
            return "Complementary shaders are ready. Turn them on in Video Settings, Shader Packs.";
        } catch (LauncherServicesWorker.Stopped stop) { throw stop; }
        catch (LauncherServicesWorker.NetworkProblem offline) { return ""; } // at the next start
        catch (IOException | RuntimeException other) { System.out.println("SHADER_SET " + id + " later: " + LauncherServicesWorker.flat(String.valueOf(other.getMessage()), 160)); return ""; }
    }

    /** mods.auto.shaders: every game that was there before 2.82. */
    static Object all(LauncherServicesWorker w) throws Exception {
        List<String> ids = new ArrayList<>(); int done = 0;
        try (DirectoryStream<Path> s = Files.newDirectoryStream(w.rootDirectory().resolve("instances"), "i-*")) { for (Path p : s) if (!done(p) && Files.isDirectory(p, LinkOption.NOFOLLOW_LINKS)) ids.add(p.getFileName().toString()); }
        Collections.sort(ids); for (String id : ids) { w.control(); if (!add(w, id).isEmpty()) done++; }
        return Json.map("changed", done, "message", "");
    }
}
