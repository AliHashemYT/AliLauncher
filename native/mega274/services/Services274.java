package org.ps4java.services;

import java.io.*;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.FileTime;
import java.util.*;
import static org.ps4java.services.LauncherServicesWorker.*;

/** AliLauncher, created and maintained by AliHashemYT. 2.74 on the PC: crash reports and the update check.
 * Arguments: an empty folder, and (optional) a folder with real crash files of the PS4, which are printed as reports. */
public final class Services274 {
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
        check(s.contains("title=Crash in 26.4: java.lang.ClassNotFoundException: java.awt.Image") && s.contains("AliLauncher 2.74 on PS4") && s.contains("controlify-3, sodium-0.9") && !s.contains("off"), s);
        for (String secret : new String[]{"abc123", "192.168", "example.com", "SecretPlayer", "Secret Name", "/data/", "i-a"}) check(!s.contains(secret), secret);
        check(s.endsWith("```") && Files.readString(root.resolve("shared-reports/last-crash.txt")).contains("at net.minecraft.client.Thing.method0"), "full report");
        check(url(run("crash.check", true)).isEmpty(), "shown once"); check(url(run("crash.check", false)).equals(url), "Settings shows it again");
        // Java's own file: the game played last before it.
        Path vm = data.resolve("gpu-probe/v227-1-hs_err.log"); game("i-b", "1.20.1", "fabric", t + 200);
        Files.writeString(vm, "#\n# A fatal error has been detected by the Java Runtime Environment:\n#\n#  SIGSEGV (0xb) at pc=0x1, pid=1\n#\n# Problematic frame:\n# C  [x]  foo+0x1\n#\n\nJava frames: (J=compiled)\nj  net.minecraft.A.b()V+1\n\n"); at(vm, (t + 300) * 1000);
        s = text(url(run("crash.check", true))); check(s.contains("Crash in 1.20.1: SIGSEGV (0xb)") && s.contains("In: C  [x]  foo+0x1") && s.contains("net.minecraft.A.b()V+1"), s);

        answer = "{\"tag_name\":\"v2.75\",\"html_url\":\"https://github.com/AliHashemYT/AliLauncher/releases/tag/v2.75\"}";
        check(url(run("app.update", true)).equals("https://github.com/AliHashemYT/AliLauncher/releases/tag/v2.75"), "news"); check(url(run("app.update", true)).isEmpty(), "told once"); check(!url(run("app.update", false)).isEmpty(), "asked");
        answer = "{\"tag_name\":\"2.80\",\"html_url\":\"https://evil.example/x\"}"; check(url(run("app.update", false)).equals(AppUpdate.PAGE + "latest"), "only our page");
        for (String same : new String[]{"v2.74", "2.9", "2.73", "latest", ""}) { answer = "{\"tag_name\":\"" + same + "\"}"; check(url(run("app.update", false)).isEmpty(), same); }
        status = 404; check(Json.text(run("app.update", false), "message", "").startsWith("No public release"), "404"); status = 0; check(url(run("app.update", true)).isEmpty(), "offline, quiet");
        try { run("app.update", false); check(false, "offline"); } catch (NetworkProblem expected) { checks++; }
        check(AppUpdate.newer("2.100", "2.74") && AppUpdate.newer("3.0", "2.74") && !AppUpdate.newer("2.74.0", "2.74") && AppUpdate.version("AliLauncher-2.75").equals("2.75"), "numbers");
        if (a.length > 1) try (DirectoryStream<Path> real = Files.newDirectoryStream(Path.of(a[1]))) {
            for (Path f : real) { List<String> lines = f.toString().endsWith(".txt") ? CrashReport.minecraft(f) : CrashReport.virtualMachine(f); System.out.println("== " + f.getFileName()); for (String l : lines) System.out.println("   " + CrashReport.clean(l, 170)); }
        }
        System.out.println("SERVICES274_PASSED " + checks);
    }
}
