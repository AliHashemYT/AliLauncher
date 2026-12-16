/* AliLauncher, created and maintained by AliHashemYT.
 * 2.71: <instance>/auto-mods.ini, the set of mods AliLauncher itself keeps up to date (Sodium, Controlify and the
 * libraries they need). The launcher downloads a new set and writes state=candidate; this side decides from real
 * starts whether it stays:
 *   - the game lives 120 s and reached a screen, or is closed normally after a screen: state=good, and the files are
 *     copied to <instance>/auto-mods-good;
 *   - two failed starts: the last good set comes back (or the packaged one, or no automatic mods) and this set is
 *     written to blocked=, so the launcher does not bring it again.
 * Only files named in mods= whose SHA-256 is still the recorded one are ever replaced or removed. What the player
 * removed, turned off or replaced stays as the player left it and leaves the set (removed=<mod ids> says so).
 * Format: CONTRACT-FORMAT.md. */
package org.alilauncher.port263;

import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

final class AutoMods {
    static final String FILE = "auto-mods.ini", GOOD = "auto-mods-good";
    static final int MAX_FAILS = 2, MAX_BLOCKED = 8;
    static final List<String> ORDER = List.of("schema", "mode", "minecraft", "state", "mods", "good", "blocked", "lastCheck", "missing", "fails");

    record Entry(String file, String sha, String id) {
        @Override public String toString() { return file + ":" + sha + ":" + id; }
    }

    final Path game, mods, store, ini;
    final Properties p = new Properties();
    private AutoMods(Path game) { this.game = game; mods = game.resolve("mods"); store = game.resolveSibling(GOOD); ini = game.resolveSibling(FILE); }

    /** Null when there is no file. Throws when there is one this version cannot use; the caller then touches nothing. */
    static AutoMods load(Path game, String minecraft) throws Exception {
        AutoMods a = new AutoMods(game);
        if (!Files.exists(a.ini, LinkOption.NOFOLLOW_LINKS)) return null;
        if (!Files.isRegularFile(a.ini, LinkOption.NOFOLLOW_LINKS) || Files.size(a.ini) > (64 << 10)) throw new IllegalStateException(FILE + " is not a plain small file");
        try (var r = Files.newBufferedReader(a.ini, StandardCharsets.UTF_8)) { a.p.load(r); }
        if (!"1".equals(a.p.getProperty("schema")) || !minecraft.equals(a.p.getProperty("minecraft"))) throw new IllegalStateException(FILE + " is for something else");
        a.set("mods"); a.set("good"); // both must parse
        return a;
    }

    static AutoMods create(Path game, String minecraft) {
        AutoMods a = new AutoMods(game);
        for (String k : ORDER) a.p.setProperty(k, "");
        a.p.setProperty("schema", "1"); a.p.setProperty("mode", "auto"); a.p.setProperty("minecraft", minecraft);
        a.p.setProperty("state", "none"); a.p.setProperty("lastCheck", "0"); a.p.setProperty("fails", "0");
        return a;
    }

    boolean candidate() { return "candidate".equals(p.getProperty("state")); }
    boolean off() { return "off".equals(p.getProperty("mode")); }
    int fails() { try { return Math.max(0, Integer.parseInt(p.getProperty("fails", "0").trim())); } catch (NumberFormatException e) { return 0; } }

    static List<Entry> parse(String text) {
        List<Entry> out = new ArrayList<>();
        if (text == null || text.isBlank()) return out;
        for (String part : text.trim().split(";")) {
            String[] f = part.split(":");
            if (f.length != 3 || !f[0].matches("[A-Za-z0-9][A-Za-z0-9._+-]{0,120}\\.jar") || !f[1].matches("[0-9a-f]{64}") || !f[2].matches("[a-z][a-z0-9_-]{1,63}"))
                throw new IllegalStateException(FILE + " has a bad entry");
            out.add(new Entry(f[0], f[1], f[2]));
        }
        return out;
    }

    List<Entry> set(String key) { return parse(p.getProperty(key)); }
    void set(String key, List<Entry> entries) { p.setProperty(key, text(entries)); }
    static String text(List<Entry> entries) { return String.join(";", entries.stream().map(Entry::toString).toList()); }

    static String hash(List<Entry> entries) {
        try {
            byte[] b = String.join(";", entries.stream().map(Entry::toString).sorted().toList()).getBytes(StandardCharsets.US_ASCII);
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
        } catch (java.security.NoSuchAlgorithmException impossible) { throw new IllegalStateException(impossible); }
    }

    boolean blocked(List<Entry> entries) { return Arrays.asList(p.getProperty("blocked", "").split(",")).contains(hash(entries)); }
    void block(List<Entry> entries) {
        if (entries.isEmpty() || blocked(entries)) return;
        List<String> all = new ArrayList<>(Arrays.stream(p.getProperty("blocked", "").split(",")).filter(s -> !s.isBlank()).toList());
        all.add(hash(entries));
        p.setProperty("blocked", String.join(",", all.subList(Math.max(0, all.size() - MAX_BLOCKED), all.size())));
    }

    private boolean has(String key, String word) { return Arrays.asList(p.getProperty(key, "").split(",")).contains(word); }
    void gone(String id) { word("removed", id); }

    private void word(String key, String word) {
        Set<String> all = new LinkedHashSet<>();
        for (String s : p.getProperty(key, "").split(",")) if (!s.isBlank()) all.add(s.trim());
        if (all.add(word)) p.setProperty(key, String.join(",", all));
    }

    boolean intact(Path folder, Entry e) { Path f = folder.resolve(e.file); return Files.isRegularFile(f, LinkOption.NOFOLLOW_LINKS) && FabricLaunch.matches(f, e.sha); }

    /** Drops every entry whose file is not ours any more. True when something changed. */
    boolean prune() {
        List<Entry> keep = new ArrayList<>(), all = set("mods");
        for (Entry e : all) {
            if (intact(mods, e)) keep.add(e);
            // Moved aside by FabricLaunch.trim, not by the player: a newer one may come back.
            else if (Files.isRegularFile(mods.resolve(FabricLaunch.DISABLED).resolve(e.file))) { if (e.id.equals("controlify")) word("missing", "controller"); }
            else word("removed", e.id);
        }
        // A mod that is in the set again is not "removed" any more.
        String before = p.getProperty("removed"), after = before == null ? null : String.join(",", Arrays.stream(before.split(",")).filter(id -> keep.stream().noneMatch(e -> e.id.equals(id))).toList());
        if (before != null && after.isEmpty()) p.remove("removed"); else if (before != null) p.setProperty("removed", after);
        if (keep.size() == all.size()) return !Objects.equals(before, after) && before != null;
        set("mods", keep);
        if (keep.isEmpty()) { p.setProperty("state", "none"); p.setProperty("fails", "0"); }
        return true;
    }

    /** One more failed start of the candidate. Returns the count. */
    int failed() throws Exception {
        int n = fails() + 1;
        p.setProperty("fails", Integer.toString(n));
        save();
        return n;
    }

    /** The candidate failed twice. packaged: the reviewed set of this package when it fits this version, else empty. */
    void rollback(Path packagedFolder, List<Entry> packaged, boolean packagedReviewed) throws Exception {
        List<Entry> bad = set("mods"), target = List.of();
        String state = "none";
        block(bad);
        List<Entry> good = set("good");
        if (!good.isEmpty() && !blocked(good) && good.stream().allMatch(e -> source(e, packagedFolder) != null)) { target = good; state = "good"; }
        else if (!packaged.isEmpty() && !blocked(packaged) && packaged.stream().allMatch(e -> source(e, packagedFolder) != null)) { target = packaged; state = packagedReviewed ? "good" : "candidate"; }
        List<Entry> now = new ArrayList<>();
        // The old files first, then the failed ones go: an interrupted rollback can simply run again.
        for (Entry e : target) {
            if (!intact(mods, e)) {
                Entry was = bad.stream().filter(b -> b.id.equals(e.id)).findFirst().orElse(null);
                boolean players = was != null ? !intact(mods, was) : has("removed", e.id) || family(e.file);
                if (players || Files.exists(mods.resolve(e.file)) && (was == null || !was.file.equals(e.file))) { word("removed", e.id); continue; }
                copy(source(e, packagedFolder), mods.resolve(e.file));
            }
            now.add(e);
        }
        for (Entry b : bad) if (now.stream().noneMatch(e -> e.file.equals(b.file)) && intact(mods, b)) Files.delete(mods.resolve(b.file));
        set("mods", now);
        if (state.equals("good") && !now.isEmpty()) set("good", now); else set("good", List.of());
        p.setProperty("state", now.isEmpty() ? "none" : state);
        p.setProperty("fails", "0");
        save();
        System.out.println("ALI271 mods: the new mods failed twice, " + (now.isEmpty() ? "removed" : "back to " + names(now)));
    }

    private boolean family(String file) throws Exception {
        try (var list = Files.newDirectoryStream(mods, "*.jar")) { for (Path f : list) if (FabricLaunch.family(f.getFileName().toString()).equals(FabricLaunch.family(file))) return true; }
        catch (NoSuchFileException noFolder) { return false; }
        return false;
    }

    private Path source(Entry e, Path packagedFolder) {
        for (Path folder : new Path[]{mods, store, packagedFolder}) if (folder != null && intact(folder, e)) return folder.resolve(e.file);
        return null;
    }

    /** The running set proved itself: it becomes the set to go back to, with its own copies. */
    void good() throws Exception {
        prune();
        List<Entry> now = set("mods");
        Files.createDirectories(store);
        for (Entry e : now) if (!intact(store, e)) copy(mods.resolve(e.file), store.resolve(e.file));
        set("good", now);
        p.setProperty("state", now.isEmpty() ? "none" : "good");
        p.setProperty("fails", "0");
        save();
        Set<String> keep = new HashSet<>(now.stream().map(Entry::file).toList());
        try (var list = Files.newDirectoryStream(store)) { for (Path f : list) if (!keep.contains(f.getFileName().toString()) && Files.isRegularFile(f, LinkOption.NOFOLLOW_LINKS)) Files.delete(f); }
    }

    /** True when good() would change nothing. */
    boolean settled() { return "good".equals(p.getProperty("state")) && p.getProperty("good", "").equals(p.getProperty("mods", "")) && fails() == 0 && set("good").stream().allMatch(e -> intact(store, e)); }

    static List<String> names(List<Entry> entries) { return entries.stream().map(Entry::file).toList(); }

    /** Complete or not there at all, also when the console is switched off during the copy. */
    static void copy(Path from, Path to) throws Exception {
        Path part = to.resolveSibling(to.getFileName() + ".tmp");
        Files.createDirectories(to.getParent());
        // As a stream: the packaged files are read-only, and Files.copy(Path, Path) would give the copy the same permissions.
        try (InputStream in = Files.newInputStream(from)) { Files.copy(in, part, StandardCopyOption.REPLACE_EXISTING); }
        try (FileChannel disk = FileChannel.open(part, StandardOpenOption.WRITE)) { disk.force(true); }
        Files.move(part, to, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
    }

    void save() throws Exception {
        Set<String> keys = new LinkedHashSet<>(ORDER);
        keys.addAll(new TreeSet<>(p.stringPropertyNames()));
        StringBuilder b = new StringBuilder();
        for (String k : keys) { String v = p.getProperty(k); if (v != null) b.append(k).append('=').append(v.replace("\\", "\\\\").replace("\n", " ")).append('\n'); }
        Path part = ini.resolveSibling(FILE + ".game-tmp");
        Files.writeString(part, b.toString(), StandardCharsets.UTF_8);
        try (FileChannel disk = FileChannel.open(part, StandardOpenOption.WRITE)) { disk.force(true); }
        Files.move(part, ini, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
    }
}
