/* AliLauncher, created and maintained by AliHashemYT.
 * Starts Minecraft 26.4 and later through Fabric Loader on game25 (2.68), with the mods AliLauncher keeps (2.71).
 *
 * The AliLauncher build of Fabric Loader, Mixin and ASM live in /app0/game25/fabric/lib and are checked against
 * FabricPins before anything is loaded. Which mods are in <game>/mods:
 *   - a set the launcher downloaded (auto-mods.ini, see AutoMods.java), or
 *   - without one: the packaged set in /app0/game25/fabric/mods, copied once, and only when every mod of it accepts this
 *     Minecraft version by its own fabric.mod.json. Mods the player adds, removes or replaces are left alone
 *     (the marker .alilauncher-fabric26-seeded-v2 lists every default mod ever offered);
 *   - the small controller link, when there is a Controlify and the link's range fits.
 * With no mod at all the game starts without Fabric.
 *
 * Failed starts (the game ended before it lived 120 s, and was not closed normally after its first screen):
 *   - of a new downloaded set: after two, the last good set comes back (AutoMods.rollback);
 *   - of anything else: after two, the optional default mods (Controlify, its library, the link) are moved to
 *     mods/disabled-by-alilauncher; after two more this game starts without Fabric until a new AliLauncher build
 *     (FabricPins.BUILD) or a new downloaded set. A file alilauncher-vanilla.txt in the game folder also does that.
 * State: <game>/.alilauncher-fabric-state. */
package org.alilauncher.port263;

import java.io.File;
import java.io.InputStream;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

public final class FabricLaunch {
    static final String ROOT = "/app0/game25/fabric", STATE = ".alilauncher-fabric-state", PENDING = ".alilauncher-fabric-pending";
    static final String SEEDED_V1 = ".alilauncher-fabric26-seeded-v1", SEEDED = ".alilauncher-fabric26-seeded-v2", OPT_OUT = "alilauncher-vanilla.txt";
    static final long SURVIVE_MS = 120_000;
    static final int TRIM_AFTER = 2, MAX_FAILS = 4;
    static final String DISABLED = "disabled-by-alilauncher";
    private FabricLaunch() {}

    static Path root() { return Path.of(System.getProperty("alilauncher.fabric.root", ROOT)); }

    static String minecraft() { return System.getProperty("alilauncher.game25.version", FabricPins.MINECRAFT); }

    /** True when this start should use Fabric; the mods folder is then ready. Never throws. */
    public static boolean wanted(Path game) {
        try {
            if (!Files.isDirectory(root().resolve("lib"))) { System.out.println("ALI268 fabric: not packaged, vanilla"); return false; }
            if (Files.exists(game.resolve(OPT_OUT))) { System.out.println("ALI268 fabric: " + OPT_OUT + " present, vanilla"); return false; }
            StartProgress.show(StartProgress.MODS, 0, 0);
            AutoMods auto = null;
            boolean usable = true;
            try { auto = AutoMods.load(game, minecraft()); }
            catch (Exception unreadable) { usable = false; System.out.println("ALI271 mods: " + unreadable.getMessage() + ", left alone"); }
            Properties s = load(game);
            if (!FabricPins.BUILD.equals(s.getProperty("build"))) { s.clear(); s.setProperty("build", FabricPins.BUILD); s.setProperty("fails", "0"); }
            int fails = Integer.parseInt(s.getProperty("fails", "0"));
            boolean candidate = auto != null && auto.candidate() && !auto.set("mods").isEmpty();
            Path pending = game.resolve(PENDING);
            if (Files.exists(pending)) {
                // The failed start belongs to the new set only if that set was really running.
                boolean mine = candidate && Files.readString(pending).contains("set=" + AutoMods.hash(auto.set("mods")) + "\n");
                Files.deleteIfExists(pending);
                if (!mine) fails++;
                else if (auto.failed() < AutoMods.MAX_FAILS) System.out.println("ALI271 mods: a start with the new mods failed, trying once more");
            }
            if (candidate && auto.fails() >= AutoMods.MAX_FAILS) auto.rollback(root().resolve("mods"), packaged(), reviewed());
            if (auto != null && auto.prune()) auto.save();
            candidate = auto != null && auto.candidate() && !auto.set("mods").isEmpty();
            s.setProperty("fails", Integer.toString(fails));
            boolean fabric = candidate || fails < MAX_FAILS;
            if (fabric && !candidate && fails >= TRIM_AFTER && !"1".equals(s.getProperty("trimmed"))) {
                if (auto != null) { auto.block(auto.set("mods")); trim(game, auto.set("mods")); auto.prune(); auto.save(); } else trim(game, List.of());
                s.setProperty("trimmed", "1");
            }
            if (fabric) {
                if (usable) auto = defaults(game, root(), auto);
                link(game, root());
                if (!anyMod(game)) { fabric = false; System.out.println("ALI271 mods: none for Minecraft " + minecraft() + " here, starting without Fabric"); }
            }
            s.setProperty("mode", fabric ? "fabric" : "vanilla");
            save(game, s);
            System.out.println("ALI268 fabric: " + (fabric ? "Fabric start" : "vanilla start") + " (failed Fabric starts so far: " + fails + (candidate ? ", trying new mods" : "") + ")");
            return fabric;
        } catch (Throwable failure) {
            System.out.println("ALI268 fabric: state unreadable (" + failure + "), vanilla");
            return false;
        }
    }

    /** The packaged set was reviewed with exactly this version. */
    static boolean reviewed() { return FabricPins.MINECRAFT.equals(minecraft()); }

    /** The packaged set as entries, or empty when one of its mods does not accept this Minecraft version. */
    static List<AutoMods.Entry> packaged() {
        List<AutoMods.Entry> out = new ArrayList<>();
        for (String[] pin : FabricPins.MODS) {
            if (!reviewed()) {
                ModInfo info = ModInfo.read(root().resolve(pin[0]));
                if (info == null || !ModInfo.accepts(root(), info.minecraft, minecraft())) {
                    System.out.println("ALI271 mods: packaged " + pin[0] + " is not for Minecraft " + minecraft() + ", not added");
                    return List.of();
                }
            }
            out.add(new AutoMods.Entry(Path.of(pin[0]).getFileName().toString(), pin[1], pin[3]));
        }
        return out;
    }

    /** Adds the packaged set where the player has nothing from the launcher yet, and records it in auto-mods.ini. */
    static AutoMods defaults(Path game, Path root, AutoMods auto) throws Exception {
        if (auto != null && !auto.set("mods").isEmpty()) { offered(game, families()); return auto; }
        if (auto != null && auto.off()) return auto;
        List<AutoMods.Entry> set = packaged();
        if (set.isEmpty() || auto != null && auto.blocked(set)) return auto;
        Set<String> before = offered(game);
        seed(game, root);
        if (auto == null) auto = AutoMods.create(game, minecraft());
        List<AutoMods.Entry> here = new ArrayList<>();
        for (AutoMods.Entry e : set) {
            if (auto.intact(auto.mods, e)) here.add(e);
            else if (before.contains(family(e.file()))) auto.gone(e.id());
        }
        auto.set("mods", here);
        auto.p.setProperty("state", here.isEmpty() ? "none" : reviewed() ? "good" : "candidate");
        if (reviewed()) auto.set("good", here);
        auto.save();
        return auto;
    }

    /** The controller link belongs to AliLauncher, not to the downloaded set. */
    static void link(Path game, Path root) {
        try {
            Path mods = game.resolve("mods");
            String name = Path.of(FabricPins.LINK[0]).getFileName().toString(), family = family(name);
            boolean controlify = false;
            try (var list = Files.newDirectoryStream(mods, "*.jar")) {
                for (Path f : list) {
                    String other = family(f.getFileName().toString());
                    if (other.equals(family) && !(f.getFileName().toString().equals(name) && !matches(f, FabricPins.LINK[1]))) return;
                    controlify |= other.equals("controlify");
                }
            } catch (NoSuchFileException noFolder) { return; }
            if (!controlify) return;
            Path aside = mods.resolve(DISABLED).resolve(name);
            // Offered before and gone: the player removed it. Moved aside by trim(): it belongs to the Controlify that is back.
            boolean trimmed = false;
            if (Files.isDirectory(mods.resolve(DISABLED))) try (var list = Files.newDirectoryStream(mods.resolve(DISABLED), "*.jar")) {
                for (Path f : list) trimmed |= family(f.getFileName().toString()).equals(family);
            }
            if (offered(game).contains(family) && !trimmed && !Files.exists(mods.resolve(name))) return;
            if (!ModInfo.accepts(root, List.of(FabricPins.LINK[4]), minecraft())) { System.out.println("ALI271 controller: the link is not for Minecraft " + minecraft()); return; }
            check(root.resolve(FabricPins.LINK[0]), FabricPins.LINK[1]);
            AutoMods.copy(root.resolve(FabricPins.LINK[0]), mods.resolve(name));
            Files.deleteIfExists(aside);
            offered(game, Set.of(family));
            System.out.println("ALI271 controller: added " + name);
        } catch (Exception failure) { System.out.println("ALI271 controller: link not added (" + failure + ")"); }
    }

    static boolean anyMod(Path game) throws Exception {
        String link = family(Path.of(FabricPins.LINK[0]).getFileName().toString());
        try (var list = Files.newDirectoryStream(game.resolve("mods"))) {
            for (Path f : list) if (Files.isDirectory(f) ? Files.isRegularFile(f.resolve("fabric.mod.json")) : f.getFileName().toString().endsWith(".jar") && !family(f.getFileName().toString()).equals(link)) return true;
        } catch (NoSuchFileException noFolder) {}
        return false;
    }

    public static void run(Path game, String[] arguments) throws Throwable {
        Path root = root();
        List<URL> urls = new ArrayList<>();
        StringBuilder classPath = new StringBuilder(System.getProperty("java.class.path", ""));
        for (String[] pin : FabricPins.LIBS) {
            Path jar = root.resolve(pin[0]);
            check(jar, pin[1]);
            urls.add(jar.toUri().toURL());
            classPath.append(File.pathSeparatorChar).append(jar);
        }
        KnotHooks.link = ControllerGate.open(game.resolve("mods"));
        Path pending = game.resolve(PENDING);
        Files.writeString(pending, "started=" + System.currentTimeMillis() + "\nset=" + running(game) + "\n");
        watch(game);

        System.setProperty("java.class.path", classPath.toString());
        System.setProperty("FabricMcEmu", " net.minecraft.client.main.Main ");
        System.setProperty("fabric.noGui", "true"); // its error window needs a desktop; the reason is in the log
        System.setProperty(FabricRoots.PROPERTY, game.resolve(".fabric/alilauncher-roots").toString());
        if (System.getProperty("sodium.checks.issue2561") == null) System.setProperty("sodium.checks.issue2561", "false");
        URLClassLoader loader = new URLClassLoader("alilauncher-fabric", urls.toArray(URL[]::new), FabricLaunch.class.getClassLoader());
        Thread.currentThread().setContextClassLoader(loader);
        System.out.println("ALI268 fabric: Knot with " + FabricPins.LIBS.length + " loader jars, mods in " + game.resolve("mods"));
        Class<?> knot = Class.forName("net.fabricmc.loader.impl.launch.knot.KnotClient", true, loader);
        try { knot.getMethod("main", String[].class).invoke(null, (Object) arguments); }
        catch (java.lang.reflect.InvocationTargetException failure) { throw failure.getCause(); }
        proven(game, "closed normally");  // normal return: not a failed start
    }

    static String running(Path game) {
        try { AutoMods a = AutoMods.load(game, minecraft()); return a == null ? "none" : AutoMods.hash(a.set("mods")); }
        catch (Exception unusable) { return "none"; }
    }

    /** Two ways to prove a start: 120 s alive (a new set must also have reached a screen), or a normal close after a screen. */
    static void watch(Path game) {
        long started = System.currentTimeMillis();
        boolean candidate;
        try { AutoMods a = AutoMods.load(game, minecraft()); candidate = a != null && a.candidate(); } catch (Exception unusable) { candidate = false; }
        boolean trying = candidate;
        Thread survive = new Thread(() -> {
            try {
                Thread.sleep(Long.getLong("alilauncher.fabric.surviveMs", SURVIVE_MS));
                // A new Sodium that hangs while loading is alive too: wait for the first screen if it can be seen.
                while (trying && KnotHooks.screenHooked && !KnotHooks.screenSeen) Thread.sleep(1000);
                proven(game, "running for " + (System.currentTimeMillis() - started) / 1000 + " s");
                FabricRoots.forgetUnused();
            } catch (Throwable ignored) {}
        }, "AliLauncher fabric start check");
        survive.setDaemon(true);
        survive.start();
        try {
            Runtime.getRuntime().addShutdownHook(new Thread(() -> {
                if (KnotHooks.screenSeen && Files.exists(game.resolve(PENDING)) && !crashed(game, started)) proven(game, "closed normally after its first screen");
            }, "AliLauncher normal close"));
        } catch (IllegalStateException closing) {}
    }

    /** Minecraft writes a crash report before it exits because of an error. */
    static boolean crashed(Path game, long since) {
        File[] reports = game.resolve("crash-reports").toFile().listFiles((dir, name) -> name.endsWith(".txt"));
        if (reports != null) for (File f : reports) if (f.lastModified() >= since - 2_000) return true;
        return false;
    }

    static synchronized void proven(Path game, String how) {
        boolean first = Files.exists(game.resolve(PENDING));
        clearFailures(game);
        try {
            AutoMods a = AutoMods.load(game, minecraft());
            if (a == null || a.set("mods").isEmpty() || a.settled()) return;
            boolean tried = a.candidate();
            a.good();
            if (tried) { Properties s = load(game); if (s.remove("trimmed") != null) save(game, s); }
            if (tried) System.out.println("ALI271 mods: the new mods work (" + how + "): " + AutoMods.names(a.set("mods")));
        } catch (Throwable failure) { if (first) System.out.println("ALI271 mods: could not keep this set as the good one (" + failure + ")"); }
    }

    static synchronized void clearFailures(Path game) {
        try {
            Files.deleteIfExists(game.resolve(PENDING));
            Properties s = load(game);
            if (!"0".equals(s.getProperty("fails"))) { s.setProperty("fails", "0"); save(game, s); }
        } catch (Throwable ignored) {}
    }

    /** Default mods of 2.68, whose marker did not list them. */
    static final Set<String> V1_MODS = Set.of("fabric-api", "sodium-fabric", "yet_another_config_lib_v3", "controlify");

    /** A mod file's name without its version: "controlify-4.1.0+mc26.4-universal.jar" -> "controlify". */
    static String family(String file) { return file.replaceFirst("-v?[0-9].*$", "").replaceFirst("\\.jar$", "").toLowerCase(Locale.ROOT); }

    static Set<String> families() {
        Set<String> out = new TreeSet<>();
        for (String[] pin : FabricPins.MODS) out.add(family(Path.of(pin[0]).getFileName().toString()));
        return out;
    }

    /** Every default mod this game was ever offered. */
    static Set<String> offered(Path game) throws Exception {
        Path marker = game.resolve("mods").resolve(SEEDED);
        Set<String> offered = new TreeSet<>();
        if (Files.exists(marker)) {
            Properties p = new Properties();
            try (var r = Files.newBufferedReader(marker, StandardCharsets.UTF_8)) { p.load(r); }
            for (String s : p.getProperty("offered", "").split(",")) if (!s.isBlank()) offered.add(s.trim());
        } else if (Files.exists(game.resolve("mods").resolve(SEEDED_V1))) offered.addAll(V1_MODS);
        return offered;
    }

    static void offered(Path game, Set<String> more) throws Exception {
        Path mods = game.resolve("mods"), marker = mods.resolve(SEEDED), tmp = mods.resolve(SEEDED + ".tmp");
        Set<String> all = offered(game);
        if (!all.addAll(more) && Files.exists(marker)) return;
        Files.createDirectories(mods);
        Files.writeString(tmp, "schema=2\nbuild=" + FabricPins.BUILD + "\noffered=" + String.join(",", all) + "\n");
        Files.move(tmp, marker, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
    }

    /** Copies the packaged mods this game was never offered. A mod the player deleted, replaced or moved stays that way. */
    static void seed(Path game, Path root) throws Exception {
        Path mods = game.resolve("mods");
        Set<String> offered = offered(game);
        if (offered.containsAll(families())) return;
        Files.createDirectories(mods);
        Set<String> present = new HashSet<>();
        try (var list = Files.newDirectoryStream(mods, "*.jar")) { for (Path f : list) present.add(family(f.getFileName().toString())); }
        List<String> copied = new ArrayList<>();
        int done = 0;
        for (String[] pin : FabricPins.MODS) {
            StartProgress.show(StartProgress.MODS, ++done, FabricPins.MODS.length);
            Path source = root.resolve(pin[0]);
            String name = source.getFileName().toString(), family = family(name);
            // A file with exactly our name but other contents is a copy a power cut damaged (2.68 copied straight to the name).
            boolean damaged = Files.isRegularFile(mods.resolve(name)) && !matches(mods.resolve(name), pin[1]);
            if (offered.contains(family) || present.contains(family) && !damaged) continue;
            check(source, pin[1]);
            AutoMods.copy(source, mods.resolve(name));
            copied.add(name);
        }
        offered(game, families());
        System.out.println("ALI268 fabric: default mods added " + copied);
    }

    static final Set<String> OPTIONAL = Set.of("controlify", "yet_another_config_lib_v3", "alilauncher-controller");

    /** Moves the optional mods AliLauncher put there (unchanged files only) out of the mods folder. */
    static void trim(Path game, List<AutoMods.Entry> set) {
        Map<String, String> ours = new LinkedHashMap<>();
        for (String[] pin : FabricPins.MODS) if ("optional".equals(pin[2])) ours.put(Path.of(pin[0]).getFileName().toString(), pin[1]);
        for (String[] pin : FabricPins.LINKS) ours.put(Path.of(pin[0]).getFileName().toString(), pin[1]);
        for (AutoMods.Entry e : set) if (OPTIONAL.contains(e.id())) ours.put(e.file(), e.sha());
        try {
            Path mods = game.resolve("mods"), off = mods.resolve(DISABLED);
            for (var e : ours.entrySet()) {
                Path f = mods.resolve(e.getKey());
                if (!Files.isRegularFile(f) || !matches(f, e.getValue())) continue;
                Files.createDirectories(off);
                Files.move(f, off.resolve(f.getFileName()), StandardCopyOption.REPLACE_EXISTING);
                System.out.println("ALI268 fabric: two failed starts, moved " + f.getFileName() + " to mods/" + DISABLED);
            }
        } catch (Throwable failure) { System.out.println("ALI268 fabric: trim failed " + failure); }
    }

    static boolean matches(Path file, String sha256) {
        try { check(file, sha256); return true; } catch (Exception other) { return false; }
    }

    static void check(Path file, String sha256) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (InputStream in = Files.newInputStream(file)) {
            byte[] buffer = new byte[1 << 16];
            for (int n; (n = in.read(buffer)) > 0; ) digest.update(buffer, 0, n);
        }
        String actual = HexFormat.of().formatHex(digest.digest());
        if (!actual.equals(sha256)) throw new SecurityException("AliLauncher Fabric file changed: " + file + " " + actual);
    }

    static Properties load(Path game) throws Exception {
        Properties p = new Properties();
        Path f = game.resolve(STATE);
        if (Files.isRegularFile(f)) try (var r = Files.newBufferedReader(f, StandardCharsets.UTF_8)) { p.load(r); }
        return p;
    }

    static void save(Path game, Properties p) throws Exception {
        Path f = game.resolve(STATE), tmp = game.resolve(STATE + ".tmp");
        StringBuilder b = new StringBuilder();
        for (String k : new TreeSet<>(p.stringPropertyNames())) b.append(k).append('=').append(p.getProperty(k)).append('\n');
        Files.writeString(tmp, b.toString(), StandardCharsets.UTF_8);
        Files.move(tmp, f, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
    }
}
