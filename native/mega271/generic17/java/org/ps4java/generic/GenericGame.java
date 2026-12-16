/* AliLauncher, created and maintained by AliHashemYT.
 * 2.71: starts Minecraft 1.13 to 1.20.4 (not 1.20.1) on the Java 17 game program, game-c2.bin.
 *
 * One way for all these versions: the official client and its own libraries in their own class loader (GenericLoader),
 * the Orbis LWJGL 3.3.1 for all of them, and no patch that belongs to one version. Which versions are allowed is the
 * packaged list versions.ini; it pins the SHA-1 of Mojang's version file, and that file pins every other file. All of
 * them are checked again here, before a class is loaded.
 * RealMinecraftStart.run calls run() when the program was started with -Dps4java.generic17=true. */
package org.ps4java.generic;

import java.io.*;
import java.lang.management.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.regex.*;
import org.ps4java.auth.*;
import org.ps4java.launch.*;
import org.ps4java.services.Json;

public final class GenericGame {
    /** What differs between the console and the PC tests. */
    interface Platform {
        Path root();
        Path packaged();
        LaunchIdentity identity() throws IOException;
        OutputStream log(String name, Path game) throws IOException;
        void checkpoint(int phase);
        boolean terminated();
        AutoCloseable graphics() throws Exception;
        AutoCloseable audio() throws Exception;
        GenericPad pad();
    }

    private static final class Console implements Platform {
        private final boolean events;
        Console(boolean events) { this.events = events; }
        @Override public Path root() { return Path.of("/data/ps4java/launcher/v1"); }
        @Override public Path packaged() { return Path.of("/app0/runtime/generic17"); }
        @Override public LaunchIdentity identity() throws IOException { return LauncherAccount.game(false); }
        @Override public OutputStream log(String name, Path game) throws IOException { return InstanceSelection.output(name, game); }
        @Override public void checkpoint(int phase) { if (events) RealMinecraftStart.legacyCheckpoint(phase); }
        @Override public boolean terminated() { return events && RealMinecraftStart.legacyTerminationSignal() == 15; }
        @Override public AutoCloseable graphics() throws Exception { return RealMinecraftStart.legacyGlProvider(); }
        @Override public AutoCloseable audio() throws Exception { return RealMinecraftStart.legacyAudioProvider(); }
        @Override public GenericPad pad() { return new GenericPad(); }
    }

    static final Pattern VERSION = Pattern.compile("1\\.(1[3-9]|20)(\\.[0-9])?");
    static final String MAIN = "net.minecraft.client.main.Main", KNOT = "net.fabricmc.loader.impl.launch.knot.KnotClient";
    static final long PROVEN_MS = 120_000, TITLE_FRAMES_MS = 5_000;

    private final Platform platform;
    private final long started = System.nanoTime();
    private volatile boolean ended, signalled, shown;
    private volatile GenericMods mods;
    private int phase;
    private static volatile GenericGame current;

    private GenericGame(Platform platform) { this.platform = platform; }

    public static int run(String unusedConfiguration, String log, boolean events) throws Throwable { return run(new Console(events), log); }
    static int run(Platform platform, String log) throws Throwable { return new GenericGame(platform).start(log); }

    private long elapsed() { return (System.nanoTime() - started) / 1_000_000; }
    private void say(String text) { System.out.println("GENERIC17 " + elapsed() + " ms: " + text); }
    private synchronized void reach(int next, String text) {
        say(text);
        if (next != phase + 1 && !(next == 5 && phase >= 3)) return;
        phase = next;
        platform.checkpoint(next);
    }

    private int start(String log) throws Throwable {
        Path root = platform.root();
        String id = properties(root.resolve("selected.ini")).getProperty("id", "");
        if (!id.matches("i-[a-z0-9-]{1,45}")) throw new IOException("Invalid instance ID");
        Path instance = folder(root.resolve("instances").resolve(id));
        Properties info = properties(instance.resolve("instance.ini"));
        Path marker = instance.resolve("port17-instance.ini");
        Properties port = properties(marker);
        String version = port.getProperty("minecraft", "");
        if (!VERSION.matcher(version).matches() || !Files.readString(marker).equals("schema=1\nminecraft=" + version + "\nnativeJava=17\nfreshProfile=true\n")
            || !id.equals(info.getProperty("id")) || !version.equals(info.getProperty("minecraft"))) throw new IOException("This game was not made for this start");
        Path game = folder(instance.resolve("game"));
        for (String d : new String[]{"saves", "mods", "config", "resourcepacks", "shaderpacks", "screenshots", "logs"}) {
            Path p = game.resolve(d);
            if (!Files.exists(p, LinkOption.NOFOLLOW_LINKS)) Files.createDirectory(p);
            folder(p);
        }
        PrintStream out = System.out, err = System.err;
        ClassLoader before = Thread.currentThread().getContextClassLoader();
        try (LaunchIdentity identity = platform.identity(); PrintStream file = new PrintStream(platform.log(log, game), true, StandardCharsets.UTF_8)) {
            if (!identity.ownershipVerified()) throw new IOException("Minecraft Java ownership is required for this start");
            PrintStream guarded = identity.guarded(file);
            System.setOut(guarded);
            System.setErr(guarded);
            current = this;
            try { return launch(version, root, game, identity); }
            catch (Throwable failure) {
                if (failure instanceof InvocationTargetException && failure.getCause() != null) failure = failure.getCause();
                say("failed: " + failure.getClass().getName());
                failure.printStackTrace(System.err);
                throw new IOException("Minecraft " + version + " did not start (" + failure.getClass().getName() + "); see the game log");
            } finally {
                ended = true;
                Thread.currentThread().setContextClassLoader(before);
                System.setOut(out);
                System.setErr(err);
            }
        }
    }

    private int launch(String version, Path root, Path game, LaunchIdentity identity) throws Throwable {
        String[] row = listed(platform.packaged().resolve("versions.ini"), version);
        VersionFiles files = new VersionFiles(root, version, row[2]);
        say("Minecraft " + version + ", " + files.classpath.size() + " checked archives, " + row[1]);
        Path logging = platform.packaged().resolve("log4j2.xml");
        System.setProperty("log4j.configurationFile", logging.toUri().toString());
        System.setProperty("log4j2.configurationFile", logging.toUri().toString());
        System.setProperty("log4j2.formatMsgNoLookups", "true");
        System.setProperty("java.awt.headless", "true");
        int minor = Integer.parseInt(version.split("\\.")[1]);
        settings(game, minor);
        String[] arguments = identity.arguments(files.arguments(game, root));
        // The name "msa" is newer than these versions; it only says where the (same, checked) account lives.
        if (minor < 17) for (int i = 0; i < arguments.length - 1; i++) if (arguments[i].equals("--userType")) arguments[i + 1] = "mojang";

        GenericMods mods = new GenericMods(game, version);
        boolean fabric = mods.prepare(row[4].equals("fabric"));
        List<Path> paths = new ArrayList<>();
        if (fabric) paths.addAll(fabricFiles(platform.packaged().resolve("fabric"), version));
        paths.addAll(files.classpath);
        List<URL> urls = new ArrayList<>();
        for (Path p : paths) urls.add(p.toUri().toURL());
        try (AutoCloseable audio = platform.audio(); AutoCloseable graphics = platform.graphics(); GenericLoader loader = new GenericLoader(urls.toArray(new URL[0]), GenericGame.class.getClassLoader())) {
            // With a controller mod the pad is its job. A start that failed there falls back to this one.
            if (!fabric || !mods.controller()) GenericHooks.pad = platform.pad();
            Thread.currentThread().setContextClassLoader(loader);
            reach(1, "class loader ready");
            Method main;
            if (fabric) {
                StringBuilder classPath = new StringBuilder();
                for (Path p : paths) classPath.append(classPath.length() == 0 ? "" : File.pathSeparator).append(p);
                System.setProperty("java.class.path", classPath.toString());
                System.setProperty("fabric.gameVersion", version);
                System.setProperty("fabric.gameJarPath.client", files.classpath.get(0).toString());
                System.setProperty("fabric.modsFolder", game.resolve("mods").toString());
                System.setProperty("fabric.debug.disableClassPathIsolation", "true");
                if (System.getProperty("sodium.checks.issue2561") == null) System.setProperty("sodium.checks.issue2561", "false");
                main = Class.forName(KNOT, true, loader).getMethod("main", String[].class);
                mods.started();
                this.mods = mods;
            } else {
                Class<?> entry = Class.forName(MAIN, true, loader);
                if (entry.getClassLoader() != loader) throw new SecurityException("Another Minecraft is in the way");
                main = entry.getMethod("main", String[].class);
            }
            Thread observer = new Thread(() -> observe(loader, fabric), "AliLauncher generic17 observer");
            observer.setDaemon(true);
            observer.start();
            reach(2, fabric ? "Fabric started" : "Minecraft started");
            try { main.invoke(null, (Object) arguments); }
            finally { ended = true; Arrays.fill(arguments, null); }
            reach(5, "Minecraft returned");
            leaving(0);
            return 0;
        }
    }

    /** The game calls System.exit itself when the player quits; GenericHooks.exit comes here first. */
    static void leaving(int code) {
        GenericGame g = current;
        if (g == null) return;
        g.ended = true;
        System.out.println("GENERIC17 " + g.elapsed() + " ms: the game leaves with code " + code + ", pictures " + GenericHooks.frames.get() + memory());
        System.out.println("GENERIC17 hooks used: " + new TreeSet<>(ClassRedirect.done));
        GenericMods m = g.mods;
        g.mods = null;
        if (m == null || code != 0) return;
        if (g.shown && !g.signalled) m.proven("closed normally"); else m.closed();
    }

    private void observe(GenericLoader loader, boolean fabric) {
        Screen screen = fabric ? new Screen() : null;
        long first = 0, lastFrames = 0, moving = 0, report = 0;
        try {
            while (!ended) {
                Thread.sleep(100);
                long frames = GenericHooks.frames.get(), now = elapsed();
                if (frames != lastFrames) { lastFrames = frames; moving = now; }
                if (first == 0 && frames >= 2) { first = now; reach(3, "pictures are shown"); }
                if (first != 0 && !shown) {
                    String name = screen == null ? null : screen.name();
                    if (name != null) { shown = true; reach(4, "screen " + name); }
                    else if ((screen == null || screen.broken) && frames > 2 && now - first >= TITLE_FRAMES_MS && now - moving < 1000) { shown = true; reach(4, "pictures go on for 5 s, title not identified"); }
                }
                if (!signalled && platform.terminated()) {
                    signalled = true;
                    say("SIGTERM, " + (GenericHooks.close() ? "the game is asked to save and quit" : "no window yet"));
                }
                GenericMods m = mods;
                if (m != null && shown && now - moving < 2000 && now >= PROVEN_MS) { mods = null; m.proven("running for " + now / 1000 + " s"); }
                if (now >= report) { report = now + 10_000; say("pictures " + frames + memory()); }
            }
        } catch (InterruptedException done) { Thread.currentThread().interrupt(); }
        catch (Throwable failure) { System.err.println("GENERIC17 observer stopped: " + failure); }
    }

    /** Fabric gives the game's classes the same names in every version from 1.14 on, so here the screen can be asked. */
    private static final class Screen {
        boolean broken;
        private Field client, screen, overlay;
        String name() {
            if (broken) return null;
            try {
                if (client == null) {
                    ClassLoader knot = Thread.currentThread().getContextClassLoader();
                    for (Thread t : Thread.getAllStackTraces().keySet()) if (t.getName().equals("Render thread") || t.getName().equals("Client thread") || t.getName().equals("main")) {
                        ClassLoader c = t.getContextClassLoader();
                        if (c != null && c.getClass().getName().contains("Knot")) knot = c;
                    }
                    Class<?> type = Class.forName("net.minecraft.class_310", false, knot);
                    screen = open(type.getDeclaredField("field_1755"));
                    for (Field f : type.getDeclaredFields()) if (f.getName().equals("field_18175")) overlay = open(f);
                    client = open(type.getDeclaredField("field_1700"));
                }
                Object game = client.get(null);
                if (game == null || overlay != null && overlay.get(game) != null) return null;
                Object s = screen.get(game);
                if (s == null) return null;
                String n = s.getClass().getName();
                return n.equals("net.minecraft.class_442") ? "title" : n;
            } catch (ReflectiveOperationException | RuntimeException | LinkageError other) {
                broken = true;
                System.out.println("GENERIC17 screen cannot be asked: " + other);
                return null;
            }
        }
        private static Field open(Field f) { f.setAccessible(true); return f; }
    }

    private static String memory() {
        StringBuilder b = new StringBuilder();
        for (MemoryPoolMXBean p : ManagementFactory.getMemoryPoolMXBeans()) {
            String n = p.getName();
            if (n.contains("Old") || n.contains("etaspace") || n.contains("lass Space") || n.contains("ode"))
                b.append(", ").append(n).append(' ').append(p.getUsage().getUsed() >> 20).append('/').append(p.getPeakUsage().getUsed() >> 20).append(" MiB");
        }
        return b.append(" (now/peak)").toString();
    }

    // Input files

    private static Path folder(Path p) throws IOException {
        if (Files.isSymbolicLink(p) || !Files.isDirectory(p, LinkOption.NOFOLLOW_LINKS)) throw new IOException("Missing or unsafe folder " + p.getFileName());
        return p;
    }

    private static void plain(Path p, long limit) throws IOException {
        if (!Files.isRegularFile(p, LinkOption.NOFOLLOW_LINKS) || Files.size(p) > limit) throw new IOException("Missing game file " + p.getFileName());
    }

    private static Properties properties(Path p) throws IOException {
        plain(p, 8192);
        Properties v = new Properties();
        try (InputStream in = Files.newInputStream(p)) { v.load(in); }
        return v;
    }

    /** version, stable|experimental, sha1 of the version file, asset index, fabric|vanilla */
    static String[] listed(Path list, String version) throws IOException {
        plain(list, 8192);
        for (String line : Files.readAllLines(list, StandardCharsets.US_ASCII)) {
            if (line.isEmpty() || line.startsWith("#")) continue;
            String[] f = line.split(" ", -1);
            if (f.length != 5 || !VERSION.matcher(f[0]).matches() || !f[1].matches("stable|experimental") || !f[2].matches("[0-9a-f]{40}")
                || !f[3].matches("[A-Za-z0-9._-]{1,32}") || !f[4].matches("fabric|vanilla")) throw new IOException("Damaged version list");
            if (f[0].equals(version)) return f;
        }
        throw new IOException("Minecraft " + version + " is not in this AliLauncher's list");
    }

    static String digest(Path file, String algorithm) throws IOException {
        try (InputStream in = Files.newInputStream(file)) {
            MessageDigest d = MessageDigest.getInstance(algorithm);
            byte[] b = new byte[1 << 16];
            for (int n; (n = in.read(b)) > 0; ) d.update(b, 0, n);
            return GenericMods.hex(d.digest());
        } catch (NoSuchAlgorithmException impossible) { throw new IOException(impossible); }
    }

    private static void check(Path p, String sha1, long size) throws IOException {
        plain(p, 1L << 30);
        if (size >= 0 && Files.size(p) != size || !digest(p, "SHA-1").equals(sha1)) throw new IOException("Damaged game file " + p.getFileName() + "; install this version again");
    }

    /** The files of one version, as its own version file lists them. */
    static final class VersionFiles {
        /** The client first. */
        final List<Path> classpath = new ArrayList<>();
        private final Map<String, Object> json;
        private final String version, index;

        VersionFiles(Path root, String version, String sha1) throws IOException {
            this.version = version;
            Path folder = folder(root.resolve("shared/generic17").resolve(version));
            if (!"1".equals(properties(folder.resolve("ready.ini")).getProperty("schema")) || !version.equals(properties(folder.resolve("ready.ini")).getProperty("version"))) throw new IOException("Minecraft " + version + " is not completely installed");
            check(folder.resolve("version.json"), sha1, -1);
            json = Json.object(Json.parse(Files.readString(folder.resolve("version.json"))));
            if (!version.equals(Json.text(json, "id", "")) || !MAIN.equals(Json.text(json, "mainClass", ""))) throw new IOException("Unexpected version file");
            add(folder.resolve("client.jar"), Json.object(Json.object(json.get("downloads")).get("client")));
            Path libraries = folder(root.resolve("shared/libraries"));
            for (Object item : Json.array(json.get("libraries"))) {
                Map<String, Object> artifact = library(Json.object(item));
                if (artifact == null) continue;
                Path p = libraries.resolve(Json.text(artifact, "path", "")).normalize();
                if (!p.startsWith(libraries) || p.equals(libraries)) throw new IOException("Unsafe library path");
                if (!classpath.contains(p)) add(p, artifact);
            }
            Map<String, Object> assets = Json.object(json.get("assetIndex"));
            index = Json.text(assets, "id", "");
            if (!index.matches("[A-Za-z0-9._-]{1,32}")) throw new IOException("Invalid asset index");
            check(root.resolve("shared/assets/indexes").resolve(index + ".json"), Json.text(assets, "sha1", ""), Json.number(assets, "size", -1));
        }

        private void add(Path p, Map<String, Object> file) throws IOException {
            check(p, Json.text(file, "sha1", ""), Json.number(file, "size", -1));
            classpath.add(p);
        }

        /** The artifact of a library that belongs on the class path, or null: not for Linux, LWJGL (the Orbis build is
         *  linked in) and archives that only hold another system's native code (names with a fourth part). */
        static Map<String, Object> library(Map<String, Object> lib) throws IOException {
            String name = Json.text(lib, "name", "");
            if (name.startsWith("org.lwjgl:") || name.split(":").length != 3 || !lib.containsKey("downloads")) return null;
            if (lib.containsKey("rules")) {
                boolean allowed = false;
                for (Object r : Json.array(lib.get("rules"))) {
                    Map<String, Object> rule = Json.object(r);
                    String os = rule.containsKey("os") ? Json.text(Json.object(rule.get("os")), "name", "") : "";
                    if (rule.containsKey("features") || !os.isEmpty() && !os.equals("linux")) continue;
                    allowed = Json.text(rule, "action", "").equals("allow");
                }
                if (!allowed) return null;
            }
            Object artifact = Json.object(lib.get("downloads")).get("artifact");
            return artifact == null ? null : Json.object(artifact);
        }

        String[] arguments(Path game, Path root) throws IOException {
            Map<String, String> values = new HashMap<>();
            values.put("version_name", version);
            values.put("game_directory", game.toString());
            values.put("assets_root", root.resolve("shared/assets").toString());
            values.put("assets_index_name", index);
            values.put("version_type", Json.text(json, "type", "release"));
            values.put("user_properties", "{}");
            // LaunchIdentity puts the real account values in place of these.
            for (String k : new String[]{"auth_player_name", "auth_uuid", "auth_access_token", "clientid", "auth_xuid", "user_type"}) values.put(k, "0");
            List<String> out = new ArrayList<>();
            for (Object a : Json.array(Json.object(json.get("arguments")).get("game"))) {
                if (!(a instanceof String)) continue; // choices such as the demo or quick play
                Matcher m = Pattern.compile("\\$\\{([a-z_]+)}").matcher((String) a);
                StringBuilder b = new StringBuilder();
                while (m.find()) {
                    if (!values.containsKey(m.group(1))) throw new IOException("Unknown start option " + m.group(1));
                    m.appendReplacement(b, Matcher.quoteReplacement(values.get(m.group(1))));
                }
                out.add(m.appendTail(b).toString());
            }
            Collections.addAll(out, "--width", size("ps4java.width", "1280"), "--height", size("ps4java.height", "720"));
            return out.toArray(new String[0]);
        }

        /** The Orbis window exists only in the launcher's picture sizes. */
        private static String size(String key, String normal) {
            String v = System.getProperty(key, normal);
            return v.matches("[1-9][0-9]{2,3}") ? v : normal;
        }
    }

    /** First start only: settings that fit the console. Later everything belongs to the player. */
    static void settings(Path game, int minor) throws IOException {
        Path options = game.resolve("options.txt");
        if (Files.exists(options, LinkOption.NOFOLLOW_LINKS)) return;
        String text = "renderDistance:6\n" + (minor >= 18 ? "simulationDistance:5\n" : "") + (minor >= 16 ? "graphicsMode:0\n" : "fancyGraphics:false\n")
            + "maxFps:60\npauseOnLostFocus:false\ntutorialStep:none\n" + (minor >= 19 ? "onboardAccessibility:false\n" : "");
        Files.writeString(options, text, StandardCharsets.US_ASCII, StandardOpenOption.CREATE_NEW);
    }

    /** The packaged loader files, checked against fabric/pins.ini (lines: file sha256), and the names of this version. */
    static List<Path> fabricFiles(Path folder, String version) throws IOException {
        List<Path> out = new ArrayList<>();
        String own = "intermediary-" + version + ".jar";
        boolean names = false;
        for (String line : Files.readAllLines(folder.resolve("pins.ini"), StandardCharsets.US_ASCII)) {
            if (line.isEmpty() || line.startsWith("#")) continue;
            String[] f = line.split(" ");
            if (f.length != 2 || !f[0].matches("[A-Za-z0-9][A-Za-z0-9._+-]{0,120}\\.jar") || !f[1].matches("[0-9a-f]{64}")) throw new IOException("Damaged Fabric file list");
            if (f[0].startsWith("intermediary-") && !f[0].equals(own)) continue;
            Path p = folder.resolve(f[0]);
            plain(p, 64 << 20);
            if (!digest(p, "SHA-256").equals(f[1])) throw new IOException("Damaged Fabric file " + f[0]);
            names |= f[0].equals(own);
            out.add(p);
        }
        if (!names) throw new IOException("No Fabric names for " + version);
        return out;
    }
}
