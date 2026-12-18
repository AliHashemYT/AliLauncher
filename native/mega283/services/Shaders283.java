package org.ps4java.services;

import java.nio.file.*;
import java.util.*;

/** AliLauncher, created and maintained by AliHashemYT. 2.83 on the PC: Sodium, the controller mod, Iris and Complementary from the real Modrinth, into
 * made-up games. usage: folder, package files, 1.20.1 game of the package. */
public final class Shaders283 {
    static int checks; static void check(boolean ok, String what) { checks++; if (!ok) throw new AssertionError(what); }
    static String read(Path p) throws Exception { return Files.readString(p); }
    public static void main(String[] a) throws Exception {
        AddContent283.root = Path.of(a[0]).toAbsolutePath().resolve("launcher/v1"); Files.createDirectories(AddContent283.root.resolve("jobs")); Places.APP = Path.of(a[1]);
        for (String mc : a[3].split(",")) {
            String route = mc.startsWith("26") ? "port25" : mc.equals("1.20.1") ? "" : "port17"; Path p = AddContent283.game("i-" + mc.replace('.', '-'), mc, route.isEmpty() ? "fabric" : "vanilla", route, "fabricLoader=0.16.14\n"), game = p.resolve("game"), mods = game.resolve("mods");
            if (route.isEmpty()) { Files.writeString(p.resolve(ShaderSet.SMOOTH), "schema=1\n"); try (DirectoryStream<Path> s = Files.newDirectoryStream(Path.of(a[2], "mods"))) { for (Path f : s) Files.copy(f, mods.resolve(f.getFileName().toString())); } }
            if (route.equals("port25")) Files.writeString(p.resolve("auto-mods.ini"), "schema=1\nmode=auto\nminecraft=" + mc + "\nstate=none\nmods=\ngood=\nfails=0\nlastCheck=0\nmissing=sodium,controller\n");
            String id = p.getFileName().toString(), said = Json.text(AddContent283.run(id, 0, "mods.auto", "quiet", true), "message", ""); Map<String, Map<String, Object>> in = LauncherServicesWorker.enabledMods(mods);
            StringBuilder b = new StringBuilder(); for (String m : in.keySet()) b.append(m).append(' ').append(Json.text(in.get(m), "version", "")).append(", "); System.out.println(mc + ": " + said + "\n   " + b + "\n   shader packs " + AddContent283.in(game.resolve("shaderpacks")));
            if (!in.containsKey("iris")) { check(AddContent283.in(game.resolve("shaderpacks")).isEmpty(), "no shaders without Iris"); continue; }
            check(in.containsKey("sodium"), "sodium"); if (in.containsKey("controlify")) check(in.containsKey("fabric-api"), mc + ": Controlify without Fabric API stops the game at its start"); for (String m : in.keySet()) check(LauncherServicesWorker.clashes(in.get(m), in).isEmpty(), mc + " " + LauncherServicesWorker.clashes(in.get(m), in));
            String pack = LauncherServicesWorker.properties(p.resolve(ShaderSet.MARKER)).getProperty("pack"), iris = read(game.resolve("config/iris.properties")); check(pack.startsWith("Complementary") && Files.size(game.resolve("shaderpacks/" + pack)) > 500000, pack);
            check(read(game.resolve("shaderpacks/" + pack + ".txt")).equals(ShaderSet.LOWEST) && iris.contains("shaderPack=" + pack + "\n") && iris.contains("enableShaders=false\n"), "settings");
            // The pack really knows every one of these settings.
            try (java.util.zip.ZipFile z = new java.util.zip.ZipFile(game.resolve("shaderpacks/" + pack).toFile())) {
                StringBuilder all = new StringBuilder(); for (var e = z.entries(); e.hasMoreElements(); ) { var f = e.nextElement(); if (f.getName().matches("shaders/lib/common.glsl|shaders/shaders.properties")) all.append(new String(z.getInputStream(f).readAllBytes(), java.nio.charset.StandardCharsets.UTF_8)); }
                for (String l : ShaderSet.LOWEST.split("\n")) check(all.toString().contains(l.substring(0, l.indexOf('='))), l);
            }
            // A game that has the BSL of 2.81, shaders never turned on: the new pack is chosen once.
            Files.writeString(p.resolve(ShaderSet.MARKER), "schema=1\npack=BSL_v10.1.9.zip\n"); Files.writeString(game.resolve("config/iris.properties"), "#x\nenableShaders=false\nshaderPack=BSL_v10.1.9.zip\ncolorSpace=SRGB\n");
            AddContent283.run(id, 0, "mods.auto.shaders", "quiet", true); check(read(game.resolve("config/iris.properties")).equals("#x\nenableShaders=false\nshaderPack=" + pack + "\ncolorSpace=SRGB\n"), "from BSL");
            check(LauncherServicesWorker.properties(p.resolve(ShaderSet.MARKER)).getProperty("pack").equals(pack) && AddContent283.in(game.resolve("shaderpacks")).size() == 2, "once");
            // BSL that is in use stays chosen.
            Files.writeString(p.resolve(ShaderSet.MARKER), "schema=1\npack=BSL_v10.1.9.zip\n"); Files.writeString(game.resolve("config/iris.properties"), "enableShaders=true\nshaderPack=BSL_v10.1.9.zip\n");
            AddContent283.run(id, 0, "mods.auto.shaders", "quiet", true); check(read(game.resolve("config/iris.properties")).equals("enableShaders=true\nshaderPack=BSL_v10.1.9.zip\n"), "BSL in use");
            // The player's choice stays: changed settings, a deleted pack, shaders turned on.
            Files.writeString(game.resolve("config/iris.properties"), "enableShaders=true\n"); Files.delete(game.resolve("shaderpacks/" + pack)); Set<String> had = AddContent283.in(mods);
            AddContent283.run(id, 0, "mods.auto", "quiet", true); AddContent283.run(id, 0, "mods.auto.shaders", "quiet", true);
            check(read(game.resolve("config/iris.properties")).equals("enableShaders=true\n") && !Files.exists(game.resolve("shaderpacks/" + pack)) && AddContent283.in(mods).equals(had), "the player's choice");
        }
        System.out.println("SHADERS283_PASSED " + checks);
    }
}
