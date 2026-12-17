/* AliLauncher — created and maintained by AliHashemYT.
 * 2.78: "+ Add more" on the pages of a game. Mods, data packs, texture packs and shaders from Modrinth, for exactly the
 * Minecraft version of that game and into that game only. Mods work for every game that can run them (Fabric, and Forge
 * 1.8.9); before only 1.20.1 could download. Worlds are not offered by Modrinth, so they come from USB. */
package org.ps4java.services;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

final class AddContent {
    static final String[] TYPES = {"mod", "datapack", "resourcepack", "shader"}, FOLDERS = {"mods", "datapacks", "resourcepacks", "shaderpacks"};
    static final String[] WHAT = {"mod", "data pack", "texture pack", "shader"};
    private AddContent() {}
    /** This release does not fit this game; an older one might. */
    static final class Unfit extends IOException { private static final long serialVersionUID = 1; Unfit(String why) { super(why); } }
    /** True when a mod that is being added names a range for another mod that the installed copy is outside of. */
    static boolean outside(List<Map<String, Object>> adding, String id, String version) throws IOException {
        for (Map<String, Object> m : adding) if (m.get("depends") instanceof Map && Json.object(m.get("depends")).get(id) != null && Boolean.FALSE.equals(LauncherServicesWorker.versionFits(LauncherServicesWorker.anyOf(Json.object(m.get("depends")).get(id)), version))) return true;
        return false;
    }

    static int category(Map<String, Object> q) throws IOException { long c = Json.number(q, "category", 0); if (c < 0 || c > 3) throw new IOException("Unknown kind of content"); return (int) c; }
    private static Properties info(LauncherServicesWorker w, Map<String, Object> q) throws IOException { return LauncherServicesWorker.properties(w.instance(q).resolve("instance.ini")); }

    /** The Minecraft version of a game that can run mods; the worker then asks for mods of its loader. */
    static String game(LauncherServicesWorker w, Map<String, Object> q) throws Exception {
        Properties p = info(w, q); String mc = p.getProperty("minecraft", ""), loader = p.getProperty("loader", "");
        if (loader.equals("forge")) { w.loader = "forge"; return mc; }
        w.loader = "fabric"; if (loader.equals("fabric")) return mc;
        String no = AutoMods.noMods(w, q); if (no != null) throw new IOException(no);
        return mc;
    }
    private static String loader(LauncherServicesWorker w, Map<String, Object> q, int c) throws Exception {
        if (c == 0) { game(w, q); return w.loader; }
        return c == 1 ? "datapack" : c == 2 ? "minecraft" : info(w, q).getProperty("minecraft", "").equals("1.8.9") ? "optifine" : "iris";
    }
    /** Texture packs and shaders for 26.4 also load in 26.4.1. Mods and data packs must be made for the version itself. */
    private static List<List<String>> tries(String mc, int c) {
        List<List<String>> all = new ArrayList<>(); all.add(Arrays.asList(mc)); if (c >= 2) { List<String> line = AutoMods.line(mc); if (!line.isEmpty()) all.add(line); } return all;
    }

    static Object search(LauncherServicesWorker w, Map<String, Object> q) throws Exception {
        int c = category(q); String mc = info(w, q).getProperty("minecraft", ""), loader = loader(w, q, c), query = Json.text(q, "query", "");
        if (query.length() > 160) throw new IOException("Search text too long");
        long offset = Math.max(0, Math.min(100000, Json.number(q, "offset", 0))); Map<String, Object> data = null;
        for (List<String> versions : tries(mc, c)) {
            List<Object> facets = new ArrayList<>(); facets.add(Arrays.asList("project_type:" + TYPES[c]));
            List<String> any = new ArrayList<>(); for (String v : versions) any.add("versions:" + v); facets.add(any);
            if (c == 0 || c == 3) facets.add(Arrays.asList("categories:" + loader));
            data = Json.object(w.get(LauncherServicesWorker.MODRINTH + "/search?query=" + LauncherServicesWorker.enc(query) + "&facets=" + LauncherServicesWorker.enc(Json.encode(facets)) + "&index=relevance&offset=" + offset + "&limit=20"));
            if (Json.number(data, "total_hits", 0) > 0) break;
        }
        for (Object v : Json.array(data.get("hits"))) {
            w.control(); Map<String, Object> hit = Json.object(v); hit.put("ps4Compatibility", "Experimental"); String icon = Json.text(hit, "icon_url", "");
            if (!icon.isEmpty()) try { hit.put("iconPath", w.metadataIcon(icon)); } catch (LauncherServicesWorker.Stopped stop) { throw stop; } catch (Exception noPicture) { hit.put("iconUnavailable", true); }
        }
        return data;
    }

    static Object details(LauncherServicesWorker w, Map<String, Object> q) throws Exception {
        Map<String, Object> p = Json.object(w.get(LauncherServicesWorker.MODRINTH + "/project/" + LauncherServicesWorker.identifier(Json.text(q, "projectId", ""))));
        return Json.map("rows", Arrays.asList(Json.map("id", Json.text(p, "id", ""), "title", "Choose another version of it", "description", Json.text(p, "description", ""))), "message", Json.text(p, "title", ""));
    }

    static List<Object> versions(LauncherServicesWorker w, Map<String, Object> q) throws Exception {
        int c = category(q); String project = LauncherServicesWorker.identifier(Json.text(q, "projectId", "")), mc = info(w, q).getProperty("minecraft", ""), loader = loader(w, q, c); List<Object> found = new ArrayList<>();
        for (List<String> versions : tries(mc, c)) {
            found = Json.array(w.get(LauncherServicesWorker.MODRINTH + "/project/" + project + "/version?loaders=" + LauncherServicesWorker.enc("[\"" + loader + "\"]") + "&game_versions=" + LauncherServicesWorker.enc(Json.encode(versions))));
            if (!found.isEmpty()) break;
        }
        return found;
    }

    /** Data packs, texture packs and shaders. Mods go the way of LauncherServicesWorker.install. */
    static Object add(LauncherServicesWorker w, Map<String, Object> q) throws Exception {
        int c = category(q); if (c == 0) return Json.text(q, "versionId", "").isEmpty() ? w.installRecommended(q, "mods.installRecommended") : w.install(q);
        Path instance = w.instance(q), game = instance.resolve("game"), folder; String world = Json.text(q, "world", "");
        if (c == 1) {
            if (world.isEmpty()) throw new IOException("Pick one of the worlds of this game first");
            Path save = LauncherServicesWorker.relative(game, world); if (!game.resolve("saves").equals(save.getParent()) || !Files.isDirectory(save, LinkOption.NOFOLLOW_LINKS)) throw new IOException("Pick one of the worlds of this game first");
            folder = save.resolve("datapacks");
        } else folder = game.resolve(FOLDERS[c]);
        Map<String, Object> chosen = null; String wanted = Json.text(q, "versionId", "");
        if (!wanted.isEmpty()) chosen = Json.object(w.get(LauncherServicesWorker.MODRINTH + "/version/" + LauncherServicesWorker.identifier(wanted)));
        else for (Object o : versions(w, q)) { Map<String, Object> v = Json.object(o); if (chosen == null) chosen = v; if (Json.text(v, "version_type", "").equals("release")) { chosen = v; break; } }
        if (chosen == null) throw new IOException("This " + WHAT[c] + " has no file for this Minecraft version.");
        boolean had = put(w, pick(chosen, false), folder, c);
        // Some data packs bring their own pictures.
        Map<String, Object> pictures = pick(chosen, true); if (c == 1 && pictures != null) put(w, pictures, game.resolve(FOLDERS[2]), 2);
        boolean old = info(w, q).getProperty("minecraft", "").equals("1.8.9");
        String say = had ? "You already have this " + WHAT[c] + "." : c == 1 ? "Added to " + world.substring(world.indexOf('/') + 1) + ". It works the next time you open that world."
                : c == 2 ? "Added. Turn it on in the game: Options, Resource Packs." : old && !info(w, q).getProperty("template", "").equals("optimized") ? "Added. Shaders need OptiFine in this game." : !old && !LauncherServicesWorker.enabledMods(instance.resolve("game/mods")).containsKey("iris") ? "Added. Shaders also need the mod Iris: open Mods, + Add more, and search for Iris." : "Added. Turn it on in the game: Options, Video Settings, Shaders.";
        if (c == 1 && pictures != null && !had) say += " It also has a texture pack to turn on.";
        return Json.map("instanceId", instance.getFileName().toString(), "changed", had ? 0 : 1, "message", say);
    }

    /** 2.81: the newest release of a shader pack for this game; the name of its file. */
    static String shader(LauncherServicesWorker w, Map<String, Object> game, String project) throws Exception {
        Map<String, Object> q = new LinkedHashMap<>(game), chosen = null; q.put("category", 3); q.put("projectId", project);
        List<Object> offered = versions(w, q);
        // The page names a new Minecraft version late; a shader pack hardly ever cares, so then its newest release.
        if (offered.isEmpty()) offered = Json.array(w.get(LauncherServicesWorker.MODRINTH + "/project/" + project + "/version?include_changelog=false"));
        for (Object o : offered) { Map<String, Object> v = Json.object(o); if (!project.equals(Json.text(v, "project_id", ""))) continue; if (chosen == null) chosen = v; if (Json.text(v, "version_type", "").equals("release")) { chosen = v; break; } }
        if (chosen == null) throw new IOException("no file for this version");
        Map<String, Object> file = pick(chosen, false); put(w, file, w.instance(game).resolve("game/shaderpacks"), 3); return name(Json.text(file, "filename", ""));
    }

    /** The ZIP of a version: the main one, or the texture pack that belongs to a data pack. */
    private static Map<String, Object> pick(Map<String, Object> version, boolean pictures) throws IOException {
        Map<String, Object> best = null;
        for (Object o : Json.array(version.get("files"))) {
            Map<String, Object> f = Json.object(o); Object type = f.get("file_type"); boolean extra = type instanceof String && ((String) type).endsWith("-resource-pack");
            if (extra != pictures || !Json.text(f, "filename", "").toLowerCase(Locale.ROOT).endsWith(".zip")) continue;
            if (best == null || Json.flag(f, "primary", false)) best = f;
        }
        if (best == null && !pictures) throw new IOException("This one has no ZIP file, so it cannot be added here."); return best;
    }

    /** True when the same file is there already. Nothing is ever overwritten. */
    private static boolean put(LauncherServicesWorker w, Map<String, Object> file, Path folder, int c) throws Exception {
        String sha = Json.text(Json.object(file.get("hashes")), "sha512", ""), name = name(Json.text(file, "filename", ""));
        Path object = w.download(Json.text(file, "url", ""), sha, "SHA-512", Json.number(file, "size", -1)); check(object, c); w.mkdir(folder); w.progress("add-file", 0, 1, "Adding it to the game");
        Path target = null;
        for (int n = 1; n < 100 && target == null; n++) for (String end : new String[]{"", ".disabled"}) {
            Path t = LauncherServicesWorker.checked(w.rootDirectory(), folder.resolve((n == 1 ? name : name.substring(0, name.length() - 4) + " (" + n + ").zip") + end));
            if (!Files.exists(t, LinkOption.NOFOLLOW_LINKS)) { if (!end.isEmpty()) target = folder.resolve(t.getFileName().toString().replaceFirst("\\.disabled$", "")); continue; }
            if (Files.isRegularFile(t, LinkOption.NOFOLLOW_LINKS) && LauncherServicesWorker.hash(t, "SHA-512").equals(sha)) return true;
            break;
        }
        if (target == null) throw new IOException("This game already has too many files with this name.");
        Path stage = folder.resolve("." + LauncherServicesWorker.hash(object, "SHA-1").substring(0, 12) + ".adding"); Files.deleteIfExists(stage);
        try { LauncherServicesWorker.streamCopy(object, stage); w.control(); LauncherServicesWorker.moveNew(stage, target); } finally { Files.deleteIfExists(stage); }
        return false;
    }
    /** A name every page of the launcher, the game and a USB stick can handle. */
    static String name(String file) {
        String s = file.substring(0, Math.max(0, file.length() - 4)).replaceAll("\u00a7.", "").replaceAll("[^A-Za-z0-9 ._+()-]", "_").replaceAll("^[ ._]+", "").replaceAll("[ .]+$", "");
        if (s.length() > 80) s = s.substring(0, 80).trim(); return (s.isEmpty() ? "pack" : s) + ".zip";
    }
    private static void check(Path zip, int c) throws IOException {
        boolean good = false;
        try (ZipFile z = new ZipFile(zip.toFile())) { if (c != 3) good = z.getEntry("pack.mcmeta") != null; else for (Enumeration<? extends ZipEntry> e = z.entries(); !good && e.hasMoreElements(); ) good = e.nextElement().getName().startsWith("shaders/"); }
        if (!good) throw new IOException("This file is not a " + WHAT[c] + " the game can read, so it was not added.");
    }
}
