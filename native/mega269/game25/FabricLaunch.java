/* AliLauncher — created and maintained by AliHashemYT.
 * 2.68: Minecraft 26.4 with Fabric Loader on game25.
 *
 * Every 26.4 instance starts through Fabric (Knot) with the AliLauncher build of Fabric Loader 0.20.1.
 * The loader, Mixin and ASM jars live in /app0/game25/fabric/lib and are checked against the SHA-256
 * values in FabricPins before anything is loaded. On the first Fabric start of an instance the default
 * mods in /app0/game25/fabric/mods are copied into <game>/mods; mods the player adds or removes
 * afterwards are left alone. The marker (v2) lists every default mod ever offered to the instance, so a
 * later build adds only mods that are new in that build.
 *
 * Fallback: a start counts as failed when the game ends (crash or exit) within 120 s. After two failed
 * Fabric starts in a row, the optional default mods AliLauncher added (Controlify, its config library and the controller link)
 * are moved to mods/disabled-by-alilauncher; after two more, this instance runs vanilla 26.4 until a new
 * AliLauncher build (FabricPins.BUILD) is installed. A file named alilauncher-vanilla.txt in the game
 * folder also forces vanilla. All state is in <game>/.alilauncher-fabric-state. */
package org.alilauncher.port263;

import java.io.File;
import java.io.InputStream;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.channels.FileChannel;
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

    /** True when this start should use Fabric. Never throws. */
    public static boolean wanted(Path game) {
        try {
            if (!Files.isDirectory(root().resolve("lib"))) { System.out.println("ALI268 fabric: not packaged, vanilla"); return false; }
            if (Files.exists(game.resolve(OPT_OUT))) { System.out.println("ALI268 fabric: " + OPT_OUT + " present, vanilla"); return false; }
            Properties s = load(game);
            if (!FabricPins.BUILD.equals(s.getProperty("build"))) { s.clear(); s.setProperty("build", FabricPins.BUILD); s.setProperty("fails", "0"); }
            int fails = Integer.parseInt(s.getProperty("fails", "0"));
            if (Files.exists(game.resolve(PENDING))) { fails++; Files.deleteIfExists(game.resolve(PENDING)); }
            s.setProperty("fails", Integer.toString(fails));
            boolean fabric = fails < MAX_FAILS;
            if (fabric && fails >= TRIM_AFTER && !"1".equals(s.getProperty("trimmed"))) { trim(game); s.setProperty("trimmed", "1"); }
            s.setProperty("mode", fabric ? "fabric" : "vanilla");
            save(game, s);
            System.out.println("ALI268 fabric: " + (fabric ? "Fabric start" : "vanilla start") + " (failed Fabric starts so far: " + fails + ")");
            return fabric;
        } catch (Throwable failure) {
            System.out.println("ALI268 fabric: state unreadable (" + failure + "), vanilla");
            return false;
        }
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
        seed(game, root);
        Path pending = game.resolve(PENDING);
        Files.writeString(pending, "started=" + System.currentTimeMillis() + "\n");
        Thread survive = new Thread(() -> {
            try { Thread.sleep(SURVIVE_MS); clearFailures(game); } catch (Throwable ignored) {}
        }, "AliLauncher fabric start check");
        survive.setDaemon(true);
        survive.start();

        System.setProperty("java.class.path", classPath.toString());
        System.setProperty("FabricMcEmu", " net.minecraft.client.main.Main ");
        System.setProperty(FabricRoots.PROPERTY, game.resolve(".fabric/alilauncher-roots").toString());
        if (System.getProperty("sodium.checks.issue2561") == null) System.setProperty("sodium.checks.issue2561", "false");
        URLClassLoader loader = new URLClassLoader("alilauncher-fabric", urls.toArray(URL[]::new), FabricLaunch.class.getClassLoader());
        Thread.currentThread().setContextClassLoader(loader);
        System.out.println("ALI268 fabric: Knot with " + FabricPins.LIBS.length + " loader jars, mods in " + game.resolve("mods"));
        Class<?> knot = Class.forName("net.fabricmc.loader.impl.launch.knot.KnotClient", true, loader);
        try { knot.getMethod("main", String[].class).invoke(null, (Object) arguments); }
        catch (java.lang.reflect.InvocationTargetException failure) { throw failure.getCause(); }
        clearFailures(game);  // normal return: not a failed start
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

    /** Copies the default mods this instance was never offered. A mod the player deleted, replaced or moved stays that way. */
    static void seed(Path game, Path root) throws Exception {
        Path mods = game.resolve("mods"), marker = mods.resolve(SEEDED), old = mods.resolve(SEEDED_V1);
        Set<String> offered = new TreeSet<>();
        if (Files.exists(marker)) {
            Properties p = new Properties();
            try (var r = Files.newBufferedReader(marker, StandardCharsets.UTF_8)) { p.load(r); }
            for (String s : p.getProperty("offered", "").split(",")) if (!s.isBlank()) offered.add(s.trim());
        } else if (Files.exists(old)) offered.addAll(V1_MODS);
        boolean known = true;
        for (String[] pin : FabricPins.MODS) known &= offered.contains(family(Path.of(pin[0]).getFileName().toString()));
        if (known && Files.exists(marker)) return;
        Files.createDirectories(mods);
        Set<String> present = new HashSet<>();
        try (var list = Files.newDirectoryStream(mods, "*.jar")) { for (Path f : list) present.add(family(f.getFileName().toString())); }
        List<String> copied = new ArrayList<>();
        for (String[] pin : FabricPins.MODS) {
            Path source = root.resolve(pin[0]);
            String name = source.getFileName().toString(), family = family(name);
            // A file with exactly our name but other contents is a copy a power cut damaged (2.68 copied straight to the name).
            boolean damaged = Files.isRegularFile(mods.resolve(name)) && !matches(mods.resolve(name), pin[1]);
            if (!offered.add(family) || present.contains(family) && !damaged) continue;
            check(source, pin[1]);
            // Complete or not there at all: a console switched off during the copy must not leave half a mod.
            Path part = mods.resolve(name + ".tmp");
            Files.copy(source, part, StandardCopyOption.REPLACE_EXISTING);
            try (FileChannel disk = FileChannel.open(part, StandardOpenOption.WRITE)) { disk.force(true); }
            Files.move(part, mods.resolve(name), StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
            copied.add(name);
        }
        Path tmp = mods.resolve(SEEDED + ".tmp");
        Files.writeString(tmp, "schema=2\nbuild=" + FabricPins.BUILD + "\noffered=" + String.join(",", offered) + "\n");
        Files.move(tmp, marker, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        System.out.println("ALI268 fabric: default mods added " + copied);
    }

    /** Moves the optional mods AliLauncher seeded (unchanged files only) out of the mods folder. */
    static void trim(Path game) {
        try {
            Path mods = game.resolve("mods"), off = mods.resolve(DISABLED);
            for (String[] pin : FabricPins.MODS) {
                if (pin.length < 3 || !"optional".equals(pin[2])) continue;
                Path f = mods.resolve(Path.of(pin[0]).getFileName().toString());
                if (!Files.isRegularFile(f)) continue;
                try { check(f, pin[1]); } catch (Throwable changed) { continue; }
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
