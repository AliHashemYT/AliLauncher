package org.ps4java.services;

import java.nio.file.*;
import java.util.*;
import java.util.stream.*;

/** AliLauncher, created and maintained by AliHashemYT. 2.81 on the PC: "+ Add more" with the real Modrinth, into made-up games of
 * every kind. The packaged parts (Fabric, versions) are those of the last package. usage: folder, package files. */
public final class AddContent281 {
    static int checks, jobs; static Path root;
    static void check(boolean ok, String what) { checks++; if (!ok) throw new AssertionError(what); }
    /** The console brings its own certificates; the PC uses those of its Java. */
    static LauncherServicesWorker.Reply load(String url, long offset, String etag) throws java.io.IOException {
        for (int n = 1; ; n++) try {
            java.net.HttpURLConnection c = (java.net.HttpURLConnection) new java.net.URL(url).openConnection(); c.setRequestProperty("User-Agent", "AliLauncher/2.81 (test)"); c.setConnectTimeout(15000); c.setReadTimeout(20000); if (offset > 0) c.setRequestProperty("Range", "bytes=" + offset + "-");
            int status = c.getResponseCode(); if (status == 429 && n < 4) { Thread.sleep(20000); continue; }
            return new LauncherServicesWorker.Reply(status, new HashMap<>(), status < 400 ? c.getInputStream() : new java.io.ByteArrayInputStream(new byte[0]));
        } catch (InterruptedException stop) { throw new java.io.IOException(stop); }
    }
    static Map<String, Object> run(String game, int category, String action, Object... more) throws Exception {
        Path job = root.resolve("jobs/a" + (++jobs)); Files.createDirectories(job);
        Map<String, Object> q = Json.map("schema", 1, "action", action, "instanceId", game, "category", category, "world", "", "query", ""); for (int n = 0; n < more.length; n += 2) q.put((String) more[n], more[n + 1]);
        LauncherServicesWorker w = new LauncherServicesWorker(root, job, AddContent281::load); Object o = w.dispatch(q); w.display(o);
        String shown = Files.readString(job.resolve("display.ini")); check(shown.startsWith("schema=1"), "display"); return o instanceof Map ? Json.object(o) : Json.map("versions", o);
    }
    static String fails(String game, int category, String action, Object... more) throws Exception { checks++; try { run(game, category, action, more); } catch (java.io.IOException e) { return String.valueOf(e.getMessage()); } throw new AssertionError("accepted"); }
    static Path game(String id, String mc, String loader, String route, String more) throws Exception {
        Path p = root.resolve("instances/" + id); for (String d : new String[]{"mods", "saves/My World", "resourcepacks", "shaderpacks"}) Files.createDirectories(p.resolve("game/" + d)); Files.writeString(p.resolve("game/saves/My World/level.dat"), "x");
        Files.writeString(p.resolve("instance.ini"), "schema=2\nid=" + id + "\nname=" + id + "\nminecraft=" + mc + "\nloader=" + loader + "\nheapMiB=1536\nlastPlayed=5\n" + more);
        if (!route.isEmpty()) Files.writeString(p.resolve(route + "-instance.ini"), Places.marker(route, mc)); return p;
    }
    static final Map<String, String> known = new HashMap<>();
    static String id(String slug) throws Exception { if (!known.containsKey(slug)) known.put(slug, Json.text(Json.object(Json.parse(new String(load(LauncherServicesWorker.MODRINTH + "/project/" + slug, 0, "").body.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8))), "id", "")); return known.get(slug); }
    static Set<String> in(Path folder) throws Exception { if (!Files.isDirectory(folder)) return new TreeSet<>(); try (Stream<Path> s = Files.list(folder)) { return s.map(f -> f.getFileName().toString()).filter(n -> !n.startsWith(".orbis")).collect(Collectors.toCollection(TreeSet::new)); } }
    static Set<String> ids(Path mods) throws Exception { return LauncherServicesWorker.enabledMods(mods).keySet(); }

    public static void main(String[] a) throws Exception {
        root = Path.of(a[0]).toAbsolutePath().resolve("launcher/v1"); Files.createDirectories(root.resolve("jobs")); Places.APP = Path.of(a[1]);
        Path n = game("i-new", "26.4", "vanilla", "port25", ""), o = game("i-1201", "1.20.1", "fabric", "", "fabricLoader=0.16.14\ntemplate=modpack\n"), f = game("i-189", "1.8.9", "forge", "", "forgeLoader=11.15.1.2318\ntemplate=optimized\n"), plain = game("i-plain", "1.20.1", "vanilla", "", ""), g = game("i-old", "1.19.4", "vanilla", "port17", "");
        for (Path p : new Path[]{n, o, f, g}) { // mods, by the search and by its button
            String id = p.getFileName().toString(); Map<String, Object> hits = run(id, 0, "add.search"); List<Object> rows = Json.array(hits.get("hits")); check(rows.size() == 20, id + " mods " + rows.size());
            check(Json.array(Json.object(rows.get(0)).get("versions")).contains(LauncherServicesWorker.properties(p.resolve("instance.ini")).getProperty("minecraft")), "for this version"); System.out.println(id + " mods found: " + hits.get("total_hits"));
        }
        for (Path p : new Path[]{n, o, g}) {
            String id = p.getFileName().toString(); System.out.println(id + ": " + Json.text(run(id, 0, "add.install", "projectId", id("modmenu")), "message", "")); check(ids(p.resolve("game/mods")).contains("modmenu"), "mod menu"); System.out.println("   " + in(p.resolve("game/mods")));
            Set<String> once = in(p.resolve("game/mods")); run(id, 0, "add.install", "projectId", id("modmenu")); check(in(p.resolve("game/mods")).equals(once), "again");
        }
        // Shaders: Iris brings the Sodium it needs, also when another one is here.
        for (Path p : new Path[]{n, g}) { String id = p.getFileName().toString(); run(id, 0, "add.install", "projectId", id("sodium")); Set<String> before = in(p.resolve("game/mods")); System.out.println(id + " Iris: " + Json.text(run(id, 0, "add.install", "projectId", id("iris")), "message", "")); check(ids(p.resolve("game/mods")).containsAll(Arrays.asList("iris", "sodium")), "iris"); System.out.println("   " + before + "\n   " + in(p.resolve("game/mods"))); check(LauncherServicesWorker.clashes(p.resolve("game/mods")).isEmpty(), "fits"); }
        // A list of updates works for these games too.
        check(Json.array(run("i-new", 0, "content.updates").get("rows")).size() >= 4, "updates");
        Map<String, Object> forge = run("i-189", 0, "add.search", "query", "patcher"); check(Json.array(forge.get("hits")).size() > 0, "forge search");
        String added = ""; for (Object h : Json.array(run("i-189", 0, "add.search").get("hits"))) { String slug = Json.text(Json.object(h), "project_id", ""); try { run("i-189", 0, "add.install", "projectId", slug); added = slug; break; } catch (java.io.IOException why) { System.out.println("   forge " + slug + ": " + why.getMessage()); } }
        check(!added.isEmpty() && in(f.resolve("game/mods")).size() > 0, "forge mod"); System.out.println("i-189 added " + added + " " + in(f.resolve("game/mods")));
        check(fails("i-plain", 0, "add.search").contains("without mods"), "plain game"); check(in(plain.resolve("game/mods")).isEmpty(), "plain game stays plain");

        String[] packs = {"", "terralith", "faithful-32x", "complementary-reimagined"}, folders = {"", "saves/My World/datapacks", "resourcepacks", "shaderpacks"};
        for (int c = 1; c <= 3; c++) for (Path p : new Path[]{n, o, f, g}) {
            String id = p.getFileName().toString(); if (c == 1 && p == f) continue; // no data packs in 1.8.9
            Map<String, Object> found = run(id, c, "add.search"); List<Object> hits = Json.array(found.get("hits")); check(hits.size() == 20, id + " " + c + " " + hits.size()); check(!Json.text(Json.object(hits.get(0)), "iconPath", "").isEmpty(), "pictures");
            Path to = p.resolve("game/" + folders[c]); String first = ""; int tries = 0;
            for (Object h : hits) { String project = Json.text(Json.object(h), "project_id", ""); if (++tries > 6) break;
                try { Map<String, Object> done = run(id, c, "add.install", "projectId", project, "world", "saves/My World"); first = project; System.out.println(id + " " + AddContent.WHAT[c] + " " + in(to) + ": " + Json.text(done, "message", "")); break; } catch (java.io.IOException why) { System.out.println("   " + id + " " + Json.text(Json.object(h), "slug", "") + ": " + why.getMessage()); } }
            check(!first.isEmpty() && tries <= 2, "one of the first works"); Set<String> now = in(to); check(now.size() == 1 && now.iterator().next().endsWith(".zip"), "one file " + now);
            check(Json.text(run(id, c, "add.install", "projectId", first, "world", "saves/My World"), "message", "").startsWith("You already have"), "twice"); check(in(to).equals(now), "still one");
            List<Object> all = Json.array(run(id, c, "add.versions", "projectId", first).get("versions")); check(!all.isEmpty(), "versions"); check(Json.array(run(id, c, "add.details", "projectId", first).get("rows")).size() == 1, "details");
            if (all.size() > 1) { run(id, c, "add.install", "versionId", Json.text(Json.object(all.get(all.size() - 1)), "id", ""), "world", "saves/My World"); check(in(to).containsAll(now), "the first one stays"); }
            check(Json.array(run(id, c, "content.list").get("rows")).size() == in(to).size(), "on the page of the game");
        }
        // A file that is already there is never replaced.
        Path mine = n.resolve("game/resourcepacks/" + in(n.resolve("game/resourcepacks")).iterator().next()); Files.writeString(mine, "mine"); String project = Json.text(Json.object(Json.array(run("i-new", 2, "add.search").get("hits")).get(0)), "project_id", ""); run("i-new", 2, "add.install", "projectId", project); check(Files.readString(mine).equals("mine"), "kept");
        check(fails("i-new", 1, "add.install", "projectId", id("terralith")).startsWith("Pick one"), "world"); check(fails("i-new", 1, "add.install", "projectId", id("terralith"), "world", "saves/../../../x").length() > 0, "outside"); check(fails("i-new", 1, "add.install", "projectId", id("terralith"), "world", "mods").startsWith("Pick one"), "not a world");
        check(AddContent.name("\u00a7bMy P\u00e4ck/..\\x.zip").equals("My P_ck_.._x.zip") && AddContent.name(".zip").equals("pack.zip"), "names " + AddContent.name("\u00a7bMy P\u00e4ck/..\\x.zip"));
        for (Path p : new Path[]{n, o, f, g, plain}) try (Stream<Path> s = Files.walk(p)) { check(s.noneMatch(x -> x.toString().endsWith(".adding") || x.getFileName().toString().equals("mods.staging")), "nothing left behind"); }
        System.out.println("ADD281_PASSED " + checks);
    }
}
