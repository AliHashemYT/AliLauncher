/* AliLauncher — created and maintained by AliHashemYT.
 * 2.74: after a crash the launcher prepares a bug report for the GitHub page of the project. Nothing is uploaded and no
 * GitHub login is stored in the package: the player scans a QR code and sends the report with their own phone.
 * Every line goes through CrashPreview.sanitize (no names, tokens, addresses or folders). */
package org.ps4java.services;

import java.io.*;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

final class CrashReport {
    static final String ISSUES = "https://github.com/AliHashemYT/AliLauncher/issues/new";
    static final int MAX_URL = 840, PART = 380;
    static final long MAX_FILE = 4L << 20;
    static final String EARLY = "Error occurred during initialization";
    final LauncherServicesWorker w; final Path root;
    CrashReport(LauncherServicesWorker worker) { w = worker; root = w.rootDirectory(); }

    static final class Found { Path file; long time; boolean java; Map<String, String> game = new HashMap<>(); Path instance; }

    /** The answer has no rows when there is nothing new. quiet: only a crash that was not shown before. */
    Object check(Map<String, Object> q) throws Exception {
        boolean quiet = Json.flag(q, "quiet", false);
        Path stamp = root.resolve("crash-seen.ini");
        long seen = -1;
        if (Files.isRegularFile(stamp, LinkOption.NOFOLLOW_LINKS)) try {
            // 2.75: crashes of an older AliLauncher are not news either; they may be fixed by now.
            String[] known = Files.readString(stamp).trim().split("\\s+"); long time = Long.parseLong(known[0]);
            if (!quiet || known.length > 1 && known[1].equals(AppUpdate.VERSION)) seen = time;
        } catch (RuntimeException | IOException broken) { seen = -1; }
        Found found = newest();
        // The first start of this version: old crashes are not news.
        if (quiet && seen < 0) { mark(stamp, found == null ? 0 : found.time); return none(); }
        if (found == null || quiet && found.time <= seen) return none();
        if (found.time > seen) mark(stamp, found.time);
        List<String> lines = found.java ? virtualMachine(found.file) : minecraft(found.file);
        String version = found.game.getOrDefault("minecraft", "?"), loader = found.game.getOrDefault("loader", "vanilla");
        List<String> head = new ArrayList<>();
        head.add("AliLauncher " + AppUpdate.VERSION + " on PS4");
        head.add("Minecraft " + version + " (" + loader + ")");
        String mods = mods(found.instance); if (!mods.isEmpty()) head.add("Mods: " + mods);
        String problem = lines.isEmpty() ? "unknown problem" : lines.get(0);
        String title = clean("Crash in " + version + ": " + problem, 110);
        List<String> body = new ArrayList<>(); for (String l : head) body.add(clean(l, 260)); body.add("```"); for (String l : lines) body.add(clean(l, 170)); body.add("```");
        save(title, body);
        return Json.map("rows", rows(link(title, body), "Minecraft " + version + " crashed",
                "Your worlds are still there. To help fix this, scan the code with your phone and press the green button on GitHub. Nothing is sent by itself."), "message", "Crash report ready");
    }

    static Object none() { return Json.map("rows", new ArrayList<Object>(), "message", "No crash was found. Nice!"); }

    /** A long link does not fit in one field, so it comes in parts that the launcher joins again. */
    static List<Object> rows(String url, String title, String text) {
        List<Object> rows = new ArrayList<>();
        for (int at = 0; at < url.length(); at += PART) rows.add(Json.map("id", url.substring(at, Math.min(url.length(), at + PART)), "title", title, "description", text));
        return rows;
    }

    static String link(String title, List<String> body) {
        List<String> part = new ArrayList<>(body);
        while (true) {
            String url = ISSUES + "?title=" + enc(title) + "&body=" + enc(String.join("\n", part));
            if (url.length() <= MAX_URL || part.size() <= 4) {
                if (url.length() > MAX_URL) url = ISSUES + "?title=" + enc(title.substring(0, Math.min(90, title.length())));
                return url;
            }
            part.remove(part.size() - 2); // the last line of the log; the closing mark stays
        }
    }
    static String enc(String s) { return URLEncoder.encode(s, StandardCharsets.UTF_8); }

    static String clean(String line, int max) {
        String s = CrashPreview.sanitize(line.replace('\t', ' ')).trim();
        StringBuilder b = new StringBuilder(); for (int i = 0; i < s.length(); i++) { char c = s.charAt(i); b.append(c < 127 ? c : '?'); }
        return b.length() > max ? b.substring(0, max) : b.toString();
    }

    private void mark(Path stamp, long time) throws IOException { LauncherServicesWorker.atomic(stamp, time + " " + AppUpdate.VERSION + "\n"); }

    private void save(String title, List<String> body) {
        try {
            Path dir = root.resolve("shared-reports"); w.mkdir(dir);
            LauncherServicesWorker.atomic(dir.resolve("last-crash.txt"), title + "\n\n" + String.join("\n", body) + "\n");
        } catch (Exception ignored) { } // the code on the screen works without the file
    }

    private Found newest() throws IOException {
        Found best = null;
        Path instances = root.resolve("instances"); List<Path> all = list(instances, "i-*");
        for (Path instance : all) for (Path f : list(instance.resolve("game/crash-reports"), "crash-*.txt")) best = newer(best, f, false, instance);
        Path data = root.getParent() == null ? null : root.getParent().getParent();
        if (data != null) for (String run : new String[]{"port25", "port263", "gpu-probe"})
            for (Path f : list(data.resolve(run), "{j25-*hs-error.log,v2*hs_err.log}")) best = newer(best, f, true, null);
        // 2.75: a game that stopped while Java was starting leaves only a few lines, and no crash file.
        if (data != null) for (String run : new String[]{"port25", "port263"})
            for (Path f : list(data.resolve(run), "j25-*-java.log")) if (Files.size(f) < 8192 && String.join("\n", text(f)).contains(EARLY)) best = newer(best, f, true, null);
        if (best == null) return null;
        if (best.instance == null) { // the Java error file does not name the game: it is the one played last before it
            long last = -1;
            for (Path i : all) { Map<String, String> m = read(i); long t = number(m.get("lastPlayed")) * 1000; if (t > last && t <= best.time + 5000) { last = t; best.instance = i; } }
        }
        if (best.instance != null) best.game = read(best.instance);
        return best;
    }
    private static Found newer(Found best, Path f, boolean java, Path instance) throws IOException {
        if (!Files.isRegularFile(f, LinkOption.NOFOLLOW_LINKS) || Files.size(f) == 0 || Files.size(f) > MAX_FILE) return best;
        long time = Files.getLastModifiedTime(f, LinkOption.NOFOLLOW_LINKS).toMillis();
        // Minecraft's own report says more than the Java error file written right after it.
        if (best != null && time <= best.time + (java && !best.java ? 60000 : 0)) return best;
        Found n = new Found(); n.file = f; n.time = time; n.java = java; n.instance = instance; return n;
    }
    static List<Path> list(Path dir, String glob) {
        List<Path> out = new ArrayList<>();
        if (!Files.isDirectory(dir, LinkOption.NOFOLLOW_LINKS)) return out;
        try (DirectoryStream<Path> s = Files.newDirectoryStream(dir, glob)) { for (Path p : s) if (out.size() < 4096) out.add(p); } catch (IOException | RuntimeException unreadable) { }
        return out;
    }
    static long number(String s) { try { return s == null ? 0 : Long.parseLong(s.trim()); } catch (NumberFormatException e) { return 0; } }
    static Map<String, String> read(Path instance) {
        Map<String, String> m = new HashMap<>();
        try { for (String l : Files.readAllLines(instance.resolve("instance.ini"), StandardCharsets.UTF_8)) { int at = l.indexOf('='); if (at > 0) m.put(l.substring(0, at), l.substring(at + 1)); } } catch (IOException none) { }
        return m;
    }
    static String mods(Path instance) {
        if (instance == null) return "";
        List<String> names = new ArrayList<>(); for (Path p : list(instance.resolve("game/mods"), "*.jar")) names.add(p.getFileName().toString().replaceAll("\\.jar$", "").replaceAll("[^A-Za-z0-9._+-]", "_"));
        Collections.sort(names); int all = names.size();
        StringBuilder b = new StringBuilder(); int n = 0; for (String s : names) { if (b.length() + s.length() > 190) break; b.append(n++ == 0 ? "" : ", ").append(s); }
        return all == 0 ? "" : n < all ? all + ": " + b + " ..." : b.toString();
    }

    /** A crash report of Minecraft: the exception, its causes and the first steps of each. */
    static List<String> minecraft(Path file) throws IOException {
        List<String> out = new ArrayList<>(); String description = ""; int steps = 0; boolean in = false;
        for (String l : text(file)) {
            if (l.startsWith("Description: ")) { description = l.substring(13); continue; }
            if (l.startsWith("A detailed walkthrough")) break;
            if (description.isEmpty()) continue;
            if (l.startsWith("\tat ")) { if (in && steps++ < 4) out.add("at " + shorter(l.substring(4))); continue; }
            if (l.isBlank() || l.startsWith("\t...")) continue;
            if (!in || l.startsWith("Caused by: ")) { out.add(l); steps = 0; in = true; }
            if (out.size() > 30) break;
        }
        // The last cause is what went wrong; it goes first, where the link is never cut.
        int last = -1; for (int i = 0; i < out.size(); i++) if (out.get(i).startsWith("Caused by: ")) last = i;
        if (last > 0) { List<String> moved = new ArrayList<>(out.subList(last, out.size())); moved.set(0, moved.get(0).substring(11)); moved.addAll(out.subList(0, last)); out = moved; }
        if (!description.isEmpty()) out.add(Math.min(1, out.size()), "While: " + description);
        return out;
    }
    static String shorter(String step) { int at = step.lastIndexOf("//"); return at >= 0 ? step.substring(at + 2) : step.replaceFirst("^[^/(]*/", ""); }

    /** A crash of Java itself: the header, the code that ran and the first Java steps. */
    static List<String> virtualMachine(Path file) throws IOException {
        List<String> out = new ArrayList<>(); int frames = -1; boolean problem = false;
        if (String.join("\n", text(file)).contains(EARLY)) { for (String l : text(file)) if (!l.isBlank() && !l.startsWith(EARLY) && out.size() < 12) out.add(l.trim()); out.add("While: Java was starting"); return out; }
        for (String l : text(file)) {
            if (l.startsWith("#") && l.length() > 2) {
                String s = l.substring(1).trim();
                if (s.startsWith("Problematic frame")) { problem = true; continue; }
                if (problem) { out.add("In: " + s); problem = false; continue; }
                if (s.startsWith("SIG") || s.startsWith("Internal Error") || s.startsWith("fatal error") || s.startsWith("guarantee") || s.startsWith("assert") || s.startsWith("Out of Memory") || s.startsWith("Native memory") || s.startsWith("Error:")) out.add(s);
                continue;
            }
            if (l.startsWith("siginfo:")) out.add(l);
            else if (l.startsWith("Current CompileTask:")) frames = 4;
            else if (l.startsWith("Java frames:") || l.startsWith("Native frames:")) frames = 0;
            else if (l.startsWith("Current thread")) out.add(l.replaceAll("0x[0-9a-f]+", "").replaceAll("\\[.*", ""));
            else if (frames >= 0 && frames < 6) { if (l.isBlank()) frames = -1; else { frames++; out.add(l.trim()); } }
            if (out.size() > 24) break;
        }
        return out;
    }
    private static List<String> text(Path f) throws IOException { return Arrays.asList(new String(Files.readAllBytes(f), StandardCharsets.UTF_8).split("\r?\n")); }
}
