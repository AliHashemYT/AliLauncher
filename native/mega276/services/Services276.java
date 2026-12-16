package org.ps4java.services;

import java.io.*;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.FileTime;
import java.util.*;
import static org.ps4java.services.LauncherServicesWorker.*;

/** AliLauncher, created and maintained by AliHashemYT. 2.76 on the PC: crash reports and the update check.
 * Arguments: an empty folder, and (optional) a folder with real crash files of the PS4, which are printed as reports. */
public final class Services276 {
    static int checks, jobs; static Path root, data; static String answer; static int status = 200;
    static void check(boolean ok, String what) { checks++; if (!ok) throw new AssertionError(what); }
    static Map<String, Object> run(String action, boolean quiet) throws Exception {
        Path job = root.resolve("jobs/n" + (++jobs)); Files.createDirectories(job);
        LauncherServicesWorker w = new LauncherServicesWorker(root, job, (u, offset, etag) -> {
            check(u.equals("https://api.github.com/repos/AliHashemYT/AliLauncher/releases/latest"), u);
            if (status == 0) throw new NetworkProblem("api.github.com", 0, "dns_resolution");
            return new Reply(status, new HashMap<>(), new ByteArrayInputStream(answer.getBytes(StandardCharsets.UTF_8))); });
        Map<String, Object> q = Json.map("schema", 1, "action", action); if (quiet) q.put("quiet", true);
        Object o = w.dispatch(q); w.display(o); return Json.object(o);
    }
    static String url(Map<String, Object> o) throws Exception { StringBuilder b = new StringBuilder(); for (Object r : Json.array(o.get("rows"))) { String part = Json.text(Json.object(r), "id", ""); check(part.length() <= 380, "part"); b.append(part); } return b.toString(); }
    static String text(String url) throws Exception { return URLDecoder.decode(url, StandardCharsets.UTF_8); }
    static void game(String id, String version, String loader, long played) throws Exception {
        Path i = root.resolve("instances").resolve(id); Files.createDirectories(i.resolve("game/crash-reports")); Files.createDirectories(i.resolve("game/mods"));
        Files.writeString(i.resolve("instance.ini"), "schema=2\nid=" + id + "\nname=Secret Name\nminecraft=" + version + "\nloader=" + loader + "\nlastPlayed=" + played + "\n");
    }
    static void at(Path p, long ms) throws Exception { Files.setLastModifiedTime(p, FileTime.fromMillis(ms)); }

    /** The check of the 1.20.1 files at each start: quick when nothing changed, and it still finds every change. */
    static void official() throws Exception {
        Path shared = root.resolve("shared"), dir = shared.resolve("1.20.1"), a = dir.resolve("client.jar"), b = shared.resolve("libraries/x.jar"), index = shared.resolve("assets/indexes/5.json");
        for (Path p : new Path[]{a, b, index}) Files.createDirectories(p.getParent());
        Files.write(a, new byte[32 << 20]); Files.writeString(b, "library"); Map<String, Object> objects = new LinkedHashMap<>(); Path sound = null;
        for (int i = 0; i < 400; i++) { Path made = root.resolve("made.bin"); byte[] big = new byte[200000]; big[0] = (byte) i; big[1] = (byte) (i >> 8); Files.write(made, big); String sha = hashFile(made, "SHA-1");
            sound = shared.resolve("assets/objects/" + sha.substring(0, 2) + "/" + sha); Files.createDirectories(sound.getParent()); Files.move(made, sound, StandardCopyOption.REPLACE_EXISTING); objects.put("s" + i, Json.map("hash", sha, "size", 200000)); }
        Files.writeString(index, Json.encode(Json.map("objects", objects))); List<Object> list = new ArrayList<>();
        for (Path p : new Path[]{a, b, index}) list.add(Json.map("path", root.relativize(p).toString().replace('\\', '/'), "size", Files.size(p), "sha256", hashFile(p, "SHA-256")));
        Files.writeString(dir.resolve("installed.json"), Json.encode(Json.map("schema", 1, "version", "1.20.1", "files", list)));
        CheckedFiles.restart(); long t0 = System.nanoTime(); OfficialGameInstall.verify(root); long t1 = System.nanoTime(); CheckedFiles.restart(); long t2 = System.nanoTime(); OfficialGameInstall.verify(root); long t3 = System.nanoTime();
        System.out.println("first check " + (t1 - t0) / 1000000 + " ms, next start " + (t3 - t2) / 1000000 + " ms"); check((t3 - t2) * 2 < t1 - t0, "quick");
        long was = Files.getLastModifiedTime(b).toMillis(); Files.writeString(b, "librarY"); at(b, was + 5000); bad("a changed file"); Files.writeString(b, "library"); at(b, was + 9000); OfficialGameInstall.verify(root);
        Files.writeString(b, "library!"); at(b, was + 9000); bad("another size"); Files.delete(b); bad("a missing file"); Files.writeString(b, "library"); OfficialGameInstall.verify(root);
        byte[] good = Files.readAllBytes(sound), broken = good.clone(); broken[9]++; Files.write(sound, broken); at(sound, was + 5000); bad("a changed sound"); Files.write(sound, good); at(sound, was + 7000); OfficialGameInstall.verify(root);
        CheckedFiles.restart(); Files.writeString(shared.resolve("checked-files.ini"), "garbage\n\0\0 1 2 3 4 5\n"); OfficialGameInstall.verify(root); checks++;
        // Damage that keeps size and time: not seen by the quick check, but by Repair, because a job reads every byte.
        Files.write(sound, broken); at(sound, was + 7000); CheckedFiles.restart(); OfficialGameInstall.verify(root);
        new LauncherServicesWorker(root, root.resolve("jobs/n1"), null); bad("a job reads everything"); check(!OfficialGameInstall.valid(sound, sound.getFileName().toString(), 200000), "repair"); Files.write(sound, good); OfficialGameInstall.verify(root);
    }
    static void bad(String what) throws Exception { try { OfficialGameInstall.verify(root); } catch (IOException expected) { checks++; return; } check(false, what); }

    public static void main(String[] a) throws Exception {
        data = Path.of(a[0]).toAbsolutePath(); root = data.resolve("launcher/v1"); Files.createDirectories(root.resolve("jobs")); Files.createDirectories(data.resolve("port25")); Files.createDirectories(data.resolve("gpu-probe"));
        long t = 1797440000L;
        check(url(run("crash.check", false)).isEmpty(), "nothing yet");
        game("i-a", "26.4", "fabric", t); game("i-b", "1.20.1", "fabric", t - 1000);
        for (String m : new String[]{"sodium-0.9.jar", "controlify-3.jar", "off.jar.disabled"}) Files.writeString(root.resolve("instances/i-a/game/mods/" + m), "x");
        Path old = root.resolve("instances/i-b/game/crash-reports/crash-old.txt"); Files.writeString(old, "x"); at(old, (t - 900) * 1000);
        check(url(run("crash.check", true)).isEmpty(), "old crashes are not news"); check(url(run("crash.check", true)).isEmpty(), "still not");
        Path crash = root.resolve("instances/i-a/game/crash-reports/crash-2026-12-16_17.00.00-client.txt");
        StringBuilder long_ = new StringBuilder(); for (int i = 0; i < 60; i++) long_.append("\tat knot//net.minecraft.client.Thing.method").append(i).append("(Thing.java:").append(i).append(")\n");
        Files.writeString(crash, "---- Minecraft Crash Report ----\n// Oops.\n\nTime: 2026-12-16 17:00:00\nDescription: Updating screen events\n\njava.lang.IllegalStateException: bad token=abc123secret\n" + long_
                + "Caused by: java.lang.ClassNotFoundException: java.awt.Image /data/ps4java/launcher/v1/instances/i-a/x 192.168.1.44 someone@example.com\n" + long_ + "\n\nA detailed walkthrough of the error, its code path and all known details is as follows:\nPlayer: SecretPlayer\n");
        at(crash, (t + 100) * 1000);
        Map<String, Object> o = run("crash.check", true); String url = url(o), s = text(url);
        check(url.startsWith("https://github.com/AliHashemYT/AliLauncher/issues/new?title=") && url.length() <= CrashReport.MAX_URL, "link " + url.length());
        check(s.contains("title=Crash in 26.4: java.lang.ClassNotFoundException: java.awt.Image") && s.contains("AliLauncher 2.76 on PS4") && s.contains("controlify-3, sodium-0.9") && !s.contains("off"), s);
        for (String secret : new String[]{"abc123", "192.168", "example.com", "SecretPlayer", "Secret Name", "/data/", "i-a"}) check(!s.contains(secret), secret);
        check(s.endsWith("```") && Files.readString(root.resolve("shared-reports/last-crash.txt")).contains("at net.minecraft.client.Thing.method0"), "full report");
        check(url(run("crash.check", true)).isEmpty(), "shown once"); check(url(run("crash.check", false)).equals(url), "Settings shows it again");
        // Java's own file: the game played last before it.
        Path vm = data.resolve("gpu-probe/v227-1-hs_err.log"); game("i-b", "1.20.1", "fabric", t + 200);
        Files.writeString(vm, "#\n# A fatal error has been detected by the Java Runtime Environment:\n#\n#  SIGSEGV (0xb) at pc=0x1, pid=1\n#\n# Problematic frame:\n# C  [x]  foo+0x1\n#\n\nJava frames: (J=compiled)\nj  net.minecraft.A.b()V+1\n\n"); at(vm, (t + 300) * 1000);
        s = text(url(run("crash.check", true))); check(s.contains("Crash in 1.20.1: SIGSEGV (0xb)") && s.contains("In: C  [x]  foo+0x1") && s.contains("net.minecraft.A.b()V+1"), s);

        // 26.4 under 2.74: Java stopped before the game, and left three lines (real text of the PS4).
        Path early = data.resolve("port25/j25-9-java.log"); game("i-a", "26.4", "vanilla", t + 300);
        Files.writeString(early, "\nError occurred during initialization of boot layer\njava.lang.LayerInstantiationException: Class loader (instance of): 'app' tried to define prohibited package name: java.util.prefs\n"); at(early, (t + 310) * 1000);
        Files.writeString(data.resolve("port25/j25-8-java.log"), "a normal log\n");
        s = text(url(run("crash.check", true))); check(s.contains("Crash in 26.4: java.lang.LayerInstantiationException") && s.contains("While: Java was starting"), s);
        // A new version of the launcher does not report what happened under the old one.
        Files.writeString(root.resolve("crash-seen.ini"), "1\n"); check(url(run("crash.check", true)).isEmpty(), "crashes of the old version"); check(!url(run("crash.check", false)).isEmpty(), "Settings still shows it");
        official();

        answer = "{\"tag_name\":\"v2.77\",\"html_url\":\"https://github.com/AliHashemYT/AliLauncher/releases/tag/v2.77\"}";
        check(url(run("app.update", true)).equals("https://github.com/AliHashemYT/AliLauncher/releases/tag/v2.77"), "news"); check(url(run("app.update", true)).isEmpty(), "told once"); check(!url(run("app.update", false)).isEmpty(), "asked");
        answer = "{\"tag_name\":\"2.80\",\"html_url\":\"https://evil.example/x\"}"; check(url(run("app.update", false)).equals(AppUpdate.PAGE + "latest"), "only our page");
        for (String same : new String[]{"v2.76", "2.9", "2.75", "2.74", "latest", ""}) { answer = "{\"tag_name\":\"" + same + "\"}"; check(url(run("app.update", false)).isEmpty(), same); }
        status = 404; check(Json.text(run("app.update", false), "message", "").startsWith("No public release"), "404"); status = 0; check(url(run("app.update", true)).isEmpty(), "offline, quiet");
        try { run("app.update", false); check(false, "offline"); } catch (NetworkProblem expected) { checks++; }
        check(AppUpdate.newer("2.100", "2.75") && AppUpdate.newer("3.0", "2.75") && !AppUpdate.newer("2.75.0", "2.75") && AppUpdate.version("AliLauncher-2.77").equals("2.77"), "numbers");
        if (a.length > 1) try (DirectoryStream<Path> real = Files.newDirectoryStream(Path.of(a[1]))) {
            for (Path f : real) { List<String> lines = f.toString().endsWith(".txt") ? CrashReport.minecraft(f) : CrashReport.virtualMachine(f); System.out.println("== " + f.getFileName()); for (String l : lines) System.out.println("   " + CrashReport.clean(l, 170)); }
        }
        System.out.println("SERVICES276_PASSED " + checks);
    }
}
