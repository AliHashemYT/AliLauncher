/* AliLauncher, created and maintained by AliHashemYT.
 * 2.71: Fabric and the automatic mods of a generic17 game: whether this start uses Fabric, and what happens to a set
 * of mods that does not work. Same files and same rules as Minecraft 26.4 (game25/FabricLaunch, AutoMods and
 * CONTRACT-FORMAT.md): <instance>/auto-mods.ini, <instance>/auto-mods-good/, <game>/.alilauncher-fabric-state.
 *
 *   - Nothing in mods/, alilauncher-vanilla.txt, or a version listed as vanilla: no Fabric.
 *   - A new set (state=candidate) whose start failed twice is replaced by the last good set, or taken out, and blocked.
 *   - Anything else that fails twice: the controller mod AliLauncher added is moved to mods/disabled-by-alilauncher;
 *     after four failures this game starts without Fabric until the launcher brings a new set or AliLauncher is updated.
 *   - A start failed when the game ended before 120 s without a normal close. A normal close never counts as failed.
 * Only files named in mods= with their recorded SHA-256 are ever replaced, moved or removed. */
package org.ps4java.generic;

import java.io.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.stream.Collectors;

final class GenericMods {
    static final String FILE = "auto-mods.ini", GOOD = "auto-mods-good", STATE = ".alilauncher-fabric-state", PENDING = ".alilauncher-fabric-pending",
        OPT_OUT = "alilauncher-vanilla.txt", DISABLED = "disabled-by-alilauncher", BUILD = "2.71-generic17-1";
    static final int CANDIDATE_FAILS = 2, TRIM_AFTER = 2, MAX_FAILS = 4, MAX_BLOCKED = 8;
    static final List<String> ORDER = List.of("schema", "mode", "minecraft", "state", "mods", "good", "blocked", "lastCheck", "missing", "fails");
    /** Mod ids of controller mods. One of them in mods/ means the pad belongs to it and not to GenericPad. */
    static final Set<String> CONTROLLER = Set.of("controlify", "midnightcontrols", "lambdacontrols", "controllable", "controllerx");
    static final Set<String> OPTIONAL = Set.of("controlify", "yet_another_config_lib_v3", "midnightcontrols", "midnightlib");

    record Entry(String file, String sha, String id) {
        @Override public String toString() { return file + ":" + sha + ":" + id; }
    }

    private final Path game, mods, store, ini;
    private final String minecraft;
    /** null = no auto-mods.ini, or one that is not ours to touch. */
    private Properties auto;

    GenericMods(Path game, String minecraft) {
        this.game = game; this.minecraft = minecraft;
        mods = game.resolve("mods"); store = game.resolveSibling(GOOD); ini = game.resolveSibling(FILE);
        try { auto = read(ini); if (auto != null) { set("mods"); set("good"); } }
        catch (Exception unusable) { auto = null; say(FILE + " left alone (" + unusable.getMessage() + ")"); }
    }

    static void say(String text) { System.out.println("GENERIC17 mods: " + text); }

    private Properties read(Path file) throws IOException {
        if (!Files.exists(file, LinkOption.NOFOLLOW_LINKS)) return null;
        if (!Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS) || Files.size(file) > 64 << 10) throw new IOException("not a plain small file");
        Properties p = new Properties();
        try (Reader r = Files.newBufferedReader(file, StandardCharsets.UTF_8)) { p.load(r); }
        if (!"1".equals(p.getProperty("schema")) || !minecraft.equals(p.getProperty("minecraft"))) throw new IOException("it is for something else");
        return p;
    }

    /** True when this start uses Fabric; mods/ is then ready. Any doubt about the state means no Fabric and no change. */
    boolean prepare(boolean listed) {
        try {
            if (!listed) { say("this version starts without Fabric"); return false; }
            if (Files.exists(game.resolve(OPT_OUT))) { say(OPT_OUT + " is there, no Fabric"); return false; }
            Properties s = state();
            if (!BUILD.equals(s.getProperty("build"))) { s.clear(); s.setProperty("build", BUILD); }
            int fails = number(s, "fails");
            Path pending = game.resolve(PENDING);
            if (Files.exists(pending)) {
                // The failed start belongs to the new set only if exactly that set was running.
                boolean mine = candidate() && Files.readString(pending).contains("set=" + hash(set("mods")) + "\n");
                if (mine) { auto.setProperty("fails", Integer.toString(number(auto, "fails") + 1)); save(); say("a start with the new mods failed"); }
                else fails++;
                s.setProperty("fails", Integer.toString(fails));
                saveState(s);
                Files.deleteIfExists(pending);
            }
            if (candidate() && number(auto, "fails") >= CANDIDATE_FAILS) rollback();
            if (auto != null && prune()) save();
            boolean trying = candidate(), fabric = trying || fails < MAX_FAILS;
            if (fabric && !trying && fails >= TRIM_AFTER && !"1".equals(s.getProperty("trimmed"))) { trim(); s.setProperty("trimmed", "1"); }
            if (fabric && !any()) { fabric = false; say("no mods here, starting without Fabric"); }
            s.setProperty("fails", Integer.toString(fails));
            s.setProperty("mode", fabric ? "fabric" : "vanilla");
            saveState(s);
            say((fabric ? "Fabric start" : "start without Fabric") + ", failed starts so far " + fails + (trying ? ", trying new mods" : ""));
            return fabric;
        } catch (Throwable failure) {
            say("state unreadable (" + failure + "), starting without Fabric");
            return false;
        }
    }

    /** Controlify asks at its first start whether it may download a PC library, and stops when it can not load it.
     * Its settings say no from the beginning, as in the 1.20.1 set. Everything else in the file stays as it is. */
    private void settings() {
        Path file = game.resolve("config/controlify.json");
        try {
            if (!Files.exists(file, LinkOption.NOFOLLOW_LINKS)) {
                Files.createDirectories(file.getParent());
                Files.writeString(file, "{\"current_controller\": \"\", \"controllers\": {}, \"global\": {\"delegate_setup\": false, \"load_vibration_natives\": false, \"vibration_onboarded\": true}}\n");
            } else if (Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS) && Files.size(file) < 4 << 20) {
                String old = Files.readString(file), now = old.replaceFirst("(\"load_vibration_natives\"\\s*:\\s*)true", "$1false").replaceFirst("(\"vibration_onboarded\"\\s*:\\s*)false", "$1true");
                if (!now.equals(old)) Files.writeString(file, now);
            }
        } catch (IOException | RuntimeException failure) { say("controlify.json left alone (" + failure + ")"); }
    }

    /** Right before Fabric takes over. */
    void started() throws IOException {
        if (controller()) settings();
        Files.writeString(game.resolve(PENDING), "started=" + System.currentTimeMillis() + "\nset=" + (auto == null ? "none" : hash(set("mods"))) + "\n");
    }

    /** The game was closed normally before anything was proved: not a failure, and not a success either. */
    synchronized void closed() {
        try { Files.deleteIfExists(game.resolve(PENDING)); } catch (IOException ignored) {}
    }

    /** This start works. */
    synchronized void proven(String how) {
        try {
            Files.deleteIfExists(game.resolve(PENDING));
            Properties s = state();
            boolean tried = candidate();
            if (number(s, "fails") != 0 || tried && s.containsKey("trimmed")) { s.setProperty("fails", "0"); if (tried) s.remove("trimmed"); saveState(s); }
            if (auto == null) return;
            auto = read(ini);
            if (auto == null || set("mods").isEmpty()) return;
            if ("good".equals(auto.getProperty("state")) && set("good").equals(set("mods")) && set("good").stream().allMatch(e -> intact(store, e))) return;
            prune();
            List<Entry> now = set("mods");
            Files.createDirectories(store);
            for (Entry e : now) if (!intact(store, e)) copy(mods.resolve(e.file), store.resolve(e.file));
            set("good", now);
            auto.setProperty("state", now.isEmpty() ? "none" : "good");
            auto.setProperty("fails", "0");
            save();
            Set<String> keep = now.stream().map(Entry::file).collect(Collectors.toSet());
            try (DirectoryStream<Path> list = Files.newDirectoryStream(store)) {
                for (Path f : list) if (!keep.contains(f.getFileName().toString()) && Files.isRegularFile(f, LinkOption.NOFOLLOW_LINKS)) Files.delete(f);
            }
            say("this set works (" + how + "): " + keep);
        } catch (Throwable failure) { say("could not keep this set as the good one (" + failure + ")"); }
    }

    /** Is there a controller mod that Fabric will load? */
    boolean controller() {
        try (DirectoryStream<Path> list = Files.newDirectoryStream(mods, "*.jar")) {
            for (Path f : list) if (CONTROLLER.contains(modId(f))) return true;
        } catch (IOException noFolder) {}
        return false;
    }

    static String modId(Path jar) {
        try (java.util.zip.ZipFile zip = new java.util.zip.ZipFile(jar.toFile())) {
            java.util.zip.ZipEntry entry = zip.getEntry("fabric.mod.json");
            if (entry == null || entry.getSize() > 1 << 20) return "";
            String text;
            try (InputStream in = zip.getInputStream(entry)) { text = new String(in.readNBytes(1 << 20), StandardCharsets.UTF_8); }
            // Some mods have real line ends inside strings. Fabric reads them, the strict parser does not.
            Object id = org.ps4java.services.Json.object(org.ps4java.services.Json.parse(text.replace("﻿", "").replaceAll("[\\x00-\\x1f]", " "))).get("id");
            return id instanceof String ? (String) id : "";
        } catch (IOException | RuntimeException notAMod) { return ""; }
    }

    private boolean any() throws IOException {
        try (DirectoryStream<Path> list = Files.newDirectoryStream(mods)) {
            for (Path f : list) if (Files.isDirectory(f) ? Files.isRegularFile(f.resolve("fabric.mod.json")) : f.getFileName().toString().endsWith(".jar")) return true;
        } catch (NoSuchFileException noFolder) {}
        return false;
    }

    // auto-mods.ini

    private boolean candidate() { return auto != null && "candidate".equals(auto.getProperty("state")) && !set("mods").isEmpty(); }

    static List<Entry> parse(String text) {
        List<Entry> out = new ArrayList<>();
        if (text == null || text.isBlank()) return out;
        for (String part : text.trim().split(";")) {
            String[] f = part.split(":");
            if (f.length != 3 || !f[0].matches("[A-Za-z0-9][A-Za-z0-9._+-]{0,120}\\.jar") || !f[1].matches("[0-9a-f]{64}") || !f[2].matches("[a-z][a-z0-9_-]{1,63}"))
                throw new IllegalStateException("bad entry");
            out.add(new Entry(f[0], f[1], f[2]));
        }
        return out;
    }

    private List<Entry> set(String key) { return parse(auto.getProperty(key)); }
    private void set(String key, List<Entry> entries) { auto.setProperty(key, entries.stream().map(Entry::toString).collect(Collectors.joining(";"))); }

    static String hash(List<Entry> entries) {
        return hex(digest().digest(entries.stream().map(Entry::toString).sorted().collect(Collectors.joining(";")).getBytes(StandardCharsets.US_ASCII)));
    }

    private static MessageDigest digest() {
        try { return MessageDigest.getInstance("SHA-256"); } catch (NoSuchAlgorithmException impossible) { throw new IllegalStateException(impossible); }
    }

    static String hex(byte[] b) { StringBuilder s = new StringBuilder(); for (byte x : b) s.append(Character.forDigit(x >> 4 & 15, 16)).append(Character.forDigit(x & 15, 16)); return s.toString(); }

    static String sha256(Path file) throws IOException {
        MessageDigest d = digest();
        try (InputStream in = Files.newInputStream(file)) { byte[] b = new byte[1 << 16]; for (int n; (n = in.read(b)) > 0; ) d.update(b, 0, n); }
        return hex(d.digest());
    }

    private static boolean intact(Path folder, Entry e) {
        Path f = folder.resolve(e.file);
        try { return Files.isRegularFile(f, LinkOption.NOFOLLOW_LINKS) && sha256(f).equals(e.sha); } catch (IOException unreadable) { return false; }
    }

    private void word(String key, String word) {
        Set<String> all = new LinkedHashSet<>();
        for (String s : auto.getProperty(key, "").split(",")) if (!s.isBlank()) all.add(s.trim());
        if (all.add(word)) auto.setProperty(key, String.join(",", all));
    }

    private void block(List<Entry> entries) {
        if (entries.isEmpty()) return;
        List<String> all = new ArrayList<>();
        for (String s : auto.getProperty("blocked", "").split(",")) if (!s.isBlank()) all.add(s.trim());
        if (all.contains(hash(entries))) return;
        all.add(hash(entries));
        auto.setProperty("blocked", String.join(",", all.subList(Math.max(0, all.size() - MAX_BLOCKED), all.size())));
    }

    /** Drops entries whose file the player removed, turned off or replaced. True when something changed. */
    private boolean prune() {
        List<Entry> keep = new ArrayList<>(), all = set("mods");
        for (Entry e : all) {
            if (intact(mods, e)) keep.add(e);
            else if (intact(mods.resolve(DISABLED), e)) { if (CONTROLLER.contains(e.id)) word("missing", "controller"); }
            else word("removed", e.id);
        }
        if (keep.size() == all.size()) return false;
        set("mods", keep);
        if (keep.isEmpty()) { auto.setProperty("state", "none"); auto.setProperty("fails", "0"); }
        return true;
    }

    private void rollback() throws IOException {
        List<Entry> bad = set("mods"), good = set("good"), now = new ArrayList<>();
        block(bad);
        boolean usable = !good.isEmpty() && !Arrays.asList(auto.getProperty("blocked").split(",")).contains(hash(good)) && good.stream().allMatch(e -> intact(mods, e) || intact(store, e));
        // The old files first, then the failed ones go: an interrupted rollback simply runs again.
        if (usable) for (Entry e : good) {
            if (!intact(mods, e)) {
                Entry was = bad.stream().filter(b -> b.id.equals(e.id)).findFirst().orElse(null);
                boolean players = was != null && !intact(mods, was) || Files.exists(mods.resolve(e.file)) && (was == null || !was.file.equals(e.file)) || was == null && has(e.id);
                if (players) { word("removed", e.id); continue; }
                copy(store.resolve(e.file), mods.resolve(e.file));
            }
            now.add(e);
        }
        for (Entry b : bad) if (now.stream().noneMatch(e -> e.file.equals(b.file)) && intact(mods, b)) Files.delete(mods.resolve(b.file));
        set("mods", now);
        set("good", now);
        auto.setProperty("state", now.isEmpty() ? "none" : "good");
        auto.setProperty("fails", "0");
        save();
        say("the new mods failed twice, " + (now.isEmpty() ? "taken out" : "back to " + now.stream().map(Entry::file).collect(Collectors.joining(", "))));
    }

    private boolean has(String id) {
        try (DirectoryStream<Path> list = Files.newDirectoryStream(mods, "*.jar")) { for (Path f : list) if (id.equals(modId(f))) return true; } catch (IOException noFolder) {}
        return false;
    }

    private void trim() throws IOException {
        if (auto == null) return;
        Path off = mods.resolve(DISABLED);
        for (Entry e : set("mods")) {
            if (!OPTIONAL.contains(e.id) || !intact(mods, e)) continue;
            Files.createDirectories(off);
            Files.move(mods.resolve(e.file), off.resolve(e.file), StandardCopyOption.REPLACE_EXISTING);
            say("two failed starts, moved " + e.file + " to mods/" + DISABLED);
        }
        prune();
        save();
    }

    /** Complete or not there at all, also when the console is switched off during the copy. */
    private static void copy(Path from, Path to) throws IOException {
        Path part = to.resolveSibling(to.getFileName() + ".tmp");
        Files.createDirectories(to.getParent());
        Files.copy(from, part, StandardCopyOption.REPLACE_EXISTING);
        finish(part, to);
    }

    private static void finish(Path part, Path to) throws IOException {
        try (FileChannel disk = FileChannel.open(part, StandardOpenOption.WRITE)) { disk.force(true); }
        Files.move(part, to, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
    }

    private void save() throws IOException {
        Set<String> keys = new LinkedHashSet<>(ORDER);
        keys.addAll(new TreeSet<>(auto.stringPropertyNames()));
        StringBuilder b = new StringBuilder();
        for (String k : keys) { String v = auto.getProperty(k); if (v != null) b.append(k).append('=').append(v.replace("\\", "\\\\").replace("\n", " ")).append('\n'); }
        Path part = ini.resolveSibling(FILE + ".game-tmp");
        Files.writeString(part, b.toString(), StandardCharsets.UTF_8);
        finish(part, ini);
    }

    // <game>/.alilauncher-fabric-state

    private static int number(Properties p, String key) { try { return Math.max(0, Integer.parseInt(p.getProperty(key, "0").trim())); } catch (NumberFormatException e) { return 0; } }

    private Properties state() throws IOException {
        Properties p = new Properties();
        Path f = game.resolve(STATE);
        if (Files.isRegularFile(f, LinkOption.NOFOLLOW_LINKS)) try (Reader r = Files.newBufferedReader(f, StandardCharsets.UTF_8)) { p.load(r); } catch (IllegalArgumentException damaged) { p.clear(); }
        return p;
    }

    private void saveState(Properties p) throws IOException {
        StringBuilder b = new StringBuilder();
        for (String k : new TreeSet<>(p.stringPropertyNames())) b.append(k).append('=').append(p.getProperty(k)).append('\n');
        Path part = game.resolve(STATE + ".tmp");
        Files.writeString(part, b.toString(), StandardCharsets.UTF_8);
        finish(part, game.resolve(STATE));
    }
}
