/* AliLauncher, created and maintained by AliHashemYT. 2.71 checks of the game25 boot classes (with the 2.68 and 2.69 ones).
 * Usage: java -cp <boot classes;2.69 boot jar;26.4 class path> org.alilauncher.port263.Boot271Test <fabric stage> <2.54 TransientBufferFix classes> <client jar>... */
package org.alilauncher.port263;

import java.lang.classfile.*;
import java.lang.constant.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

public final class Boot271Test {
    static int checks;
    static void ok(boolean c, String what) { if (!c) throw new AssertionError(what); checks++; System.out.println("ok " + what); }
    static void equal(Object a, Object b, String what) { if (!Objects.equals(a, b)) throw new AssertionError(what + ": " + a + " != " + b); checks++; System.out.println("ok " + what); }
    static Set<String> jars(Path mods) throws Exception { try (var s = Files.list(mods)) { return new TreeSet<>(s.map(p -> p.getFileName().toString()).filter(n -> n.endsWith(".jar")).toList()); } }
    static byte[] entry(Path jar, String name) throws Exception { try (ZipFile z = new ZipFile(jar.toFile())) { ZipEntry e = z.getEntry(name.replace('.', '/') + ".class"); return e == null ? null : z.getInputStream(e).readAllBytes(); } }

    static Path stage, tmp;
    static final String LINK = "alilauncher-controller-1.1.0.jar", OLD_LINK = "alilauncher-controller-1.0.0.jar", CONTROLIFY = "controlify-4.1.0+mc26.4-universal.jar",
        SODIUM = "sodium-fabric-0.9.4+mc26.4.jar", API = "fabric-api-0.169.4+26.4.jar", YACL = "yet_another_config_lib_v3-3.9.12+26.4-fabric.jar";
    static final Set<String> FOUR = new TreeSet<>(Set.of(API, SODIUM, YACL, CONTROLIFY)), ALL = new TreeSet<>(Set.of(API, SODIUM, YACL, CONTROLIFY, LINK));
    static int games;
    static Path game() throws Exception { Path g = tmp.resolve("i-" + games++ + "/game"); Files.createDirectories(g); return g; }
    static void fail(Path game) throws Exception { Files.writeString(game.resolve(FabricLaunch.PENDING), "started=1\nset=" + FabricLaunch.running(game) + "\n"); }
    static AutoMods auto(Path game) throws Exception { return AutoMods.load(game, FabricLaunch.minecraft()); }
    static Path fakeMod(Path folder, String file, String id) throws Exception {
        Files.createDirectories(folder);
        try (var out = new ZipOutputStream(Files.newOutputStream(folder.resolve(file)))) {
            out.putNextEntry(new ZipEntry("fabric.mod.json"));
            out.write(("{\"schemaVersion\":1,\"id\":\"" + id + "\",\"version\":\"9.9.9\",\"description\":\"" + file + "\",\"depends\":{\"minecraft\":\"*\"}}").getBytes());
            out.closeEntry();
        }
        return folder.resolve(file);
    }
    static AutoMods.Entry entryOf(Path jar, String id) throws Exception {
        return new AutoMods.Entry(jar.getFileName().toString(), HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(jar))), id);
    }
    /** What the launcher does: replaces the files of the set with new ones and writes a candidate. */
    static List<AutoMods.Entry> candidate(Path game, String version) throws Exception {
        AutoMods a = auto(game);
        if (a == null) a = AutoMods.create(game, FabricLaunch.minecraft());
        for (var e : a.set("mods")) Files.deleteIfExists(a.mods.resolve(e.file()));
        List<AutoMods.Entry> set = new ArrayList<>();
        for (String id : List.of("fabric-api", "sodium", "controlify")) set.add(entryOf(fakeMod(a.mods, id + "-" + version + ".jar", id), id));
        a.set("mods", set); a.p.setProperty("state", "candidate"); a.p.setProperty("fails", "0"); a.save();
        return set;
    }

    public static void main(String[] a) throws Throwable {
        stage = Path.of(a[0]); tmp = Files.createTempDirectory("ali271");
        System.setProperty("alilauncher.fabric.root", stage.toString());
        KnotHooks.link = true;
        Path c264 = null;
        for (int i = 2; i < a.length; i++) { Path c = Path.of(a[i]); if (c.getFileName().toString().equals("26.4.jar")) c264 = c; }
        classes(c264, Path.of(a[1]), a);
        controlify();
        roots();
        seeding();
        failures();
        automatic();
        versions();
        System.out.println("BOOT271_TEST ok checks=" + checks);
    }

    static void classes(Path c264, Path old, String[] a) throws Throwable {
        for (String n : new String[]{PipelineCompileLock.TARGET, JnaBootstrapFix.TARGET, IoPoolCap.TARGET, TransientBufferFix.TARGET, ScreenHook.TARGET}) {
            byte[] raw = entry(c264, n), dotted = KnotHooks.transform(n, raw), resource = KnotHooks.transform(n.replace('.', '/') + ".class", raw);
            ok(!Arrays.equals(raw, dotted) && Arrays.equals(dotted, resource), "transform changes " + n + " (class or resource name)");
            ok(ClassFile.of().verify(dotted).isEmpty(), "and the result verifies");
        }
        byte[] other = entry(c264, "net.minecraft.util.Mth");
        ok(KnotHooks.transform("net.minecraft.util.Mth", other) == other, "other classes untouched");
        ok(KnotHooks.transform(PipelineCompileLock.TARGET, new byte[]{1, 2, 3}).length == 3, "broken class bytes pass through unchanged");
        for (String n : new String[]{"java.lang.String", "org.lwjgl.system.MemoryUtil", "org.alilauncher.port263.TransientBufferFix", "org.ps4java.auth.LauncherAccount"}) ok(KnotHooks.parentFirst(n, "java."), "parent-first " + n);
        for (String n : new String[]{"net.minecraft.client.Minecraft", "com.mojang.blaze3d.platform.Window", "net.caffeinemc.mods.sodium.client.SodiumClientMod", "javax.Foo", "org.lwjglx.Foo"}) ok(!KnotHooks.parentFirst(n, "java."), "Knot loads " + n);
        ok(KnotHooks.loadParent(ClassLoader.getSystemClassLoader(), "java.lang.String") == String.class, "java. classes from the platform loader");

        // The shape based transient fix against the pinned one of 2.54, run from its own class files.
        for (int i = 2; i < a.length; i++) {
            Path jar = Path.of(a[i]);
            byte[] raw = entry(jar, TransientBufferFix.TARGET), block = entry(jar, TransientBufferFix.ALLOCATION);
            byte[] now = TransientBufferFix.transform(raw, block);
            ok(now != null && ClassFile.of().verify(now).isEmpty(), jar.getFileName() + ": transient buffers fit" + (TransientBufferFix.reviewed(raw) ? "" : " by shape only"));
            ok(TransientBufferFix.fits(ClassFile.of().parse(raw), block), jar.getFileName() + ": the shape alone fits too");
            if (TransientBufferFix.reviewed(raw)) {
                try (URLClassLoader l = new URLClassLoader(new URL[]{old.toUri().toURL()}, null)) {
                    var m = l.loadClass("org.alilauncher.port263.TransientBufferFix").getDeclaredMethod("transform", byte[].class); m.setAccessible(true);
                    ok(Arrays.equals((byte[]) m.invoke(null, (Object) raw), now), jar.getFileName() + ": byte-identical to the 2.54 fix");
                }
            } else ok(TransientBufferFix.transform(raw, null) == null, "no VulkanAllocation: left alone");
            // A Minecraft that unmaps by itself must not be unmapped twice.
            byte[] fixedByMojang = ClassFile.of().transformClass(ClassFile.of().parse(raw), ClassTransform.transformingMethodBodies(TransientBufferFix::target, new CodeTransform() {
                @Override public void atStart(CodeBuilder b) { b.lconst_0().lconst_0().invokestatic(ClassDesc.of("org.lwjgl.util.vma.Vma"), "vmaUnmapMemory", MethodTypeDesc.ofDescriptor("(JJ)V")); }
                @Override public void accept(CodeBuilder b, CodeElement e) { b.with(e); }
            }));
            ok(TransientBufferFix.transform(fixedByMojang, block) == null, jar.getFileName() + ": a class that unmaps by itself is left alone");
        }
        ok(KnotHooks.transform(ScreenHook.TARGET, other) == other, "a Screen of another shape is left alone");
    }

    static void controlify() throws Throwable {
        Path jar = stage.resolve("mods").resolve(CONTROLIFY);
        byte[] raw = entry(jar, ControlifySdlFix.TARGET), fixed = KnotHooks.transform(ControlifySdlFix.TARGET.replace('.', '/') + ".class", raw);
        ok(!Arrays.equals(raw, fixed) && ClassFile.of().verify(fixed).isEmpty(), "Controlify 4.1.0's SDL loader is patched");
        ok(ControlifySdlFix.transform(fixed) == null, "an already changed body is not touched");
        KnotHooks.link = false;
        ok(KnotHooks.transform(ControlifySdlFix.TARGET, raw) == raw, "gate closed: Controlify's loader is left alone");
        KnotHooks.link = true;
        ok(KnotHooks.sharedSdl(Boot271Test.class).isEmpty(), "without the controller mod: Optional.empty");
        Path stand = Files.createTempDirectory(tmp, "stand");
        byte[] link = ClassFile.of().build(ClassDesc.of(KnotHooks.SHARED_SDL), b -> b.withFlags(ClassFile.ACC_PUBLIC).withMethodBody("open", MethodTypeDesc.ofDescriptor("()Ljava/lang/Object;"),
            ClassFile.ACC_PUBLIC | ClassFile.ACC_STATIC, c -> c.ldc("shared").areturn()));
        Files.createDirectories(stand.resolve("com/alihashemyt/padlink")); Files.write(stand.resolve("com/alihashemyt/padlink/PadLink.class"), link);
        try (URLClassLoader l = new URLClassLoader(new URL[]{stand.toUri().toURL()}, Boot271Test.class.getClassLoader())) {
            ok(KnotHooks.sharedSdl(Class.forName(KnotHooks.SHARED_SDL, true, l)).orElseThrow().equals("shared"), "with the controller mod: its SDL");
        }
        equal(ControllerGate.digest(jar), FabricPins.SDL_API[0], "Java and Python compute the same SDL interface digest");
        Path g = game(), mods = g.resolve("mods");
        ok(!ControllerGate.open(mods), "gate: no mods folder");
        Files.createDirectories(mods); Files.copy(jar, mods.resolve(CONTROLIFY));
        ok(ControllerGate.open(mods), "gate: Controlify 4.1.0 fits the link");
        fakeMod(mods, "controlify-9.jar", "controlify"); ok(!ControllerGate.open(mods), "gate: two Controlify files");
        Files.delete(mods.resolve(CONTROLIFY)); ok(!ControllerGate.open(mods), "gate: a Controlify with another SDL interface");
    }

    static void roots() throws Throwable {
        Path roots = tmp.resolve("roots");
        System.setProperty(FabricRoots.PROPERTY, roots.toString());
        Path jar = stage.resolve("mods").resolve(SODIUM), r1 = FabricRoots.root(jar), r2 = FabricRoots.root(jar);
        ok(Files.isDirectory(r1) && r1.equals(r2) && Files.isRegularFile(r1.resolve("fabric.mod.json")), "mod archive extracted once and reused");
        Path bad = tmp.resolve("bad.jar");
        try (var out = new ZipOutputStream(Files.newOutputStream(bad))) { out.putNextEntry(new ZipEntry("../escape.txt")); out.write(1); out.closeEntry(); }
        ok(FabricRoots.root(bad).equals(bad) && !Files.exists(tmp.resolve("escape.txt")), "unsafe archive stays an archive");
        ok(FabricRoots.root(stage.resolve("mods")).equals(stage.resolve("mods")), "folders are left alone");
        Path stale = roots.resolve("0123456789abcdef01234567"), foreign = roots.resolve("my-folder");
        Files.createDirectories(stale.resolve("a/b")); Files.writeString(stale.resolve("a/b/c"), "x"); Files.createDirectories(foreign);
        FabricRoots.forgetUnused();
        ok(!Files.exists(stale) && Files.isDirectory(foreign) && Files.isDirectory(r1), "folders of old mods are removed, used and foreign ones stay");
    }

    static void seeding() throws Throwable {
        ok(FabricLaunch.family(CONTROLIFY).equals("controlify") && FabricLaunch.family(LINK).equals("alilauncher-controller")
            && FabricLaunch.family(YACL).equals("yet_another_config_lib_v3"), "mod names without versions");
        Path g = game(), m = g.resolve("mods");
        ok(FabricLaunch.wanted(g), "first start of a 26.4 game uses Fabric");
        equal(jars(m), ALL, "with the packaged mods and the controller link");
        AutoMods auto = auto(g);
        equal(new TreeSet<>(AutoMods.names(auto.set("mods"))), FOUR, "auto-mods.ini lists the four mods, not the link");
        ok(auto.p.getProperty("state").equals("good") && auto.p.getProperty("mode").equals("auto") && auto.set("good").size() == 4, "the reviewed set counts as good");
        String ini = Files.readString(g.resolveSibling(AutoMods.FILE));
        ok(ini.startsWith("schema=1\nmode=auto\nminecraft=26.4\nstate=good\nmods=") && !ini.contains("\\"), "plain key=value lines");
        Files.delete(m.resolve(CONTROLIFY)); Files.delete(m.resolve(LINK));
        ok(FabricLaunch.wanted(g) && !jars(m).contains(CONTROLIFY) && !jars(m).contains(LINK), "deleted mods do not come back");
        ok(auto(g).p.getProperty("removed").equals("controlify") && auto(g).set("mods").size() == 3, "and leave the set");
        for (String n : jars(m)) Files.delete(m.resolve(n));
        ok(!FabricLaunch.wanted(g) && jars(m).isEmpty(), "every mod deleted: starts without Fabric, nothing comes back");

        // A 2.69 game: five files and the v2 marker, no auto-mods.ini.
        Path g69 = game(), m69 = g69.resolve("mods"); Files.createDirectories(m69);
        for (String n : FOUR) Files.copy(stage.resolve("mods").resolve(n), m69.resolve(n));
        Files.write(m69.resolve(OLD_LINK), new byte[]{1}); Files.writeString(m69.resolve("my-own-mod.jar"), "x");
        Files.writeString(m69.resolve(FabricLaunch.SEEDED), "schema=2\nbuild=2.69\noffered=alilauncher-controller,controlify,fabric-api,sodium-fabric,yet_another_config_lib_v3\n");
        Files.writeString(g69.resolve(FabricLaunch.STATE), "build=2.69\nfails=0\nmode=fabric\n");
        Set<String> before = jars(m69);
        ok(FabricLaunch.wanted(g69) && jars(m69).equals(before), "a 2.69 game keeps exactly its files");
        ok(auto(g69).p.getProperty("state").equals("good") && auto(g69).set("mods").size() == 4, "and gets auto-mods.ini");

        Path v1 = game(), mv = v1.resolve("mods"); Files.createDirectories(mv);
        for (String n : FOUR) if (!n.equals(SODIUM)) Files.copy(stage.resolve("mods").resolve(n), mv.resolve(n));
        Files.writeString(mv.resolve(FabricLaunch.SEEDED_V1), "schema=1\nbuild=2.68\ncopied=x\n");
        FabricLaunch.wanted(v1);
        equal(jars(mv), new TreeSet<>(Set.of(API, YACL, CONTROLIFY, LINK)), "a 2.68 game gets only the link; Sodium, deleted by the player, stays deleted");
        ok(auto(v1).p.getProperty("removed").equals("sodium"), "which is written down for the launcher");

        Path own = game(), mo = own.resolve("mods"); fakeMod(mo, "controlify-4.2.0+mc26.4.jar", "controlify");
        FabricLaunch.wanted(own);
        ok(!jars(mo).contains(CONTROLIFY) && jars(mo).contains(LINK) && auto(own).set("mods").size() == 3, "a version the player installed is not doubled and not in the set");

        Path cut = game(), mc = cut.resolve("mods"); Files.createDirectories(mc); Files.write(mc.resolve(SODIUM), new byte[100]);
        FabricLaunch.wanted(cut);
        ok(FabricLaunch.matches(mc.resolve(SODIUM), FabricPins.MODS[1][1]), "a copy damaged by a power cut is repaired");

        Path off = game(); AutoMods o = AutoMods.create(off, "26.4"); o.p.setProperty("mode", "off"); o.save();
        ok(!FabricLaunch.wanted(off) && !Files.exists(off.resolve("mods").resolve(SODIUM)), "mode=off: no packaged mods");
        Path offline = game(); AutoMods none = AutoMods.create(offline, "26.4"); none.p.setProperty("missing", "sodium,controller"); none.p.setProperty("futureKey", "kept"); none.save();
        ok(FabricLaunch.wanted(offline) && jars(offline.resolve("mods")).equals(ALL), "launcher was offline (state=none): packaged mods");
        ok(auto(offline).p.getProperty("futureKey").equals("kept"), "unknown keys are kept");
        Path broken = game(); Files.writeString(broken.resolveSibling(AutoMods.FILE), "schema=1\nminecraft=26.4\nstate=good\nmods=../evil.jar:00:x\n");
        ok(!FabricLaunch.wanted(broken) && Files.readString(broken.resolveSibling(AutoMods.FILE)).contains("evil"), "a damaged auto-mods.ini: nothing is touched");
    }

    static void failures() throws Throwable {
        Path g = game(), m = g.resolve("mods");
        FabricLaunch.wanted(g); fail(g);
        ok(FabricLaunch.wanted(g) && jars(m).equals(ALL), "one failed start: nothing changes");
        fail(g);
        ok(FabricLaunch.wanted(g) && jars(m).equals(new TreeSet<>(Set.of(API, SODIUM))) && Files.isRegularFile(m.resolve(FabricLaunch.DISABLED).resolve(LINK))
            && Files.isRegularFile(m.resolve(FabricLaunch.DISABLED).resolve(CONTROLIFY)), "two: Controlify, its library and the link move aside together");
        AutoMods a = auto(g);
        ok(a.set("mods").size() == 2 && a.p.getProperty("missing").equals("controller") && !a.p.containsKey("removed") && a.blocked(FabricLaunch.packaged()), "written down as missing, not as removed by the player");
        fail(g); ok(FabricLaunch.wanted(g) && jars(m).size() == 2, "three: still Fabric");
        fail(g); ok(!FabricLaunch.wanted(g), "four failed starts in a row: without Fabric");
        ok(!FabricLaunch.wanted(g), "and it stays so");
        Files.writeString(g.resolve(FabricLaunch.STATE), "build=2.67\nfails=9\n");
        ok(FabricLaunch.wanted(g), "a new build resets the fallback");
        for (int i = 0; i < 3; i++) { fail(g); FabricLaunch.wanted(g); }
        FabricLaunch.clearFailures(g);
        for (int i = 0; i < 2; i++) { fail(g); FabricLaunch.wanted(g); }
        fail(g); ok(FabricLaunch.wanted(g), "a start that lasted resets the count");
        Files.writeString(g.resolve(FabricLaunch.OPT_OUT), ""); ok(!FabricLaunch.wanted(g), "alilauncher-vanilla.txt: without Fabric");
        Files.delete(g.resolve(FabricLaunch.OPT_OUT));
        System.setProperty("alilauncher.fabric.root", tmp.resolve("none").toString()); ok(!FabricLaunch.wanted(g), "no packaged Fabric: without Fabric");
        System.setProperty("alilauncher.fabric.root", stage.toString());
        for (String[] pin : FabricPins.LIBS) FabricLaunch.check(stage.resolve(pin[0]), pin[1]);
        ok(true, "all " + FabricPins.LIBS.length + " loader jars match their pins");
    }

    static void automatic() throws Throwable {
        // Good path: the launcher installs a newer set before the first start.
        Path g = game(), m = g.resolve("mods");
        Set<String> first10 = new TreeSet<>(Set.of("fabric-api-1.0.jar", "sodium-1.0.jar", "controlify-1.0.jar", LINK)); // made-up name, gitleaks:allow
        List<AutoMods.Entry> one = candidate(g, "1.0");
        ok(FabricLaunch.wanted(g) && jars(m).equals(first10), "a downloaded set: no packaged mods next to it, but the link");
        FabricLaunch.proven(g, "test");
        ok(auto(g).p.getProperty("state").equals("good") && auto(g).set("good").equals(one) && jars(g.resolveSibling(AutoMods.GOOD)).size() == 3, "a start that lasts makes it good, with copies");
        ok(auto(g).settled(), "and then nothing is left to do");

        // Bad update: two failures, back to the good one.
        List<AutoMods.Entry> two = candidate(g, "2.0");
        Files.writeString(m.resolve("player.jar"), "mine");
        ok(FabricLaunch.wanted(g), "the update is tried"); fail(g);
        ok(FabricLaunch.wanted(g) && auto(g).fails() == 1 && jars(m).contains("sodium-2.0.jar"), "one failed start: tried again");
        fail(g);
        ok(FabricLaunch.wanted(g) && auto(g).set("mods").equals(one) && auto(g).p.getProperty("state").equals("good") && auto(g).blocked(two) && auto(g).fails() == 0, "two: the last good set is back and the new one is blocked");
        Set<String> withPlayer = new TreeSet<>(first10); withPlayer.add("player.jar");
        equal(jars(m), withPlayer, "its files too; the player's mod is untouched");
        ok(FabricLaunch.load(g).getProperty("fails").equals("0"), "the general count did not move");

        // The player removed Sodium and replaced Controlify while the bad update was in place.
        candidate(g, "3.0"); Files.delete(m.resolve("sodium-3.0.jar")); Files.writeString(m.resolve("controlify-3.0.jar"), "mine");
        FabricLaunch.wanted(g); fail(g); FabricLaunch.wanted(g); fail(g); FabricLaunch.wanted(g);
        ok(!jars(m).contains("sodium-1.0.jar") && Files.readString(m.resolve("controlify-3.0.jar")).equals("mine") && !jars(m).contains("controlify-1.0.jar")
            && jars(m).contains("fabric-api-1.0.jar"), "rollback leaves the player's choices alone");

        // A failure of the old set is not blamed on an update installed afterwards.
        Path late = game(); candidate(late, "1.0"); FabricLaunch.wanted(late); FabricLaunch.proven(late, "test"); fail(late); candidate(late, "2.0");
        FabricLaunch.wanted(late);
        ok(auto(late).fails() == 0 && FabricLaunch.load(late).getProperty("fails").equals("1"), "a failed start counts for the set that was running");

        // First download ever is bad: the packaged set of 26.4 replaces it.
        Path first = game(); candidate(first, "1.0");
        FabricLaunch.wanted(first); fail(first); FabricLaunch.wanted(first); fail(first);
        ok(FabricLaunch.wanted(first) && jars(first.resolve("mods")).equals(ALL) && auto(first).p.getProperty("state").equals("good"), "no good set yet: the packaged one");

        // Interrupted rollback: good files are back, the bad ones partly deleted, the ini is still the candidate.
        Path cut = game(); Path mc = cut.resolve("mods"); List<AutoMods.Entry> good = candidate(cut, "1.0"); FabricLaunch.wanted(cut); FabricLaunch.proven(cut, "test"); candidate(cut, "2.0");
        fail(cut); FabricLaunch.wanted(cut); auto(cut).failed();
        for (var e : good) Files.copy(cut.resolveSibling(AutoMods.GOOD).resolve(e.file()), mc.resolve(e.file()));
        Files.delete(mc.resolve("sodium-2.0.jar"));
        ok(FabricLaunch.wanted(cut) && jars(mc).equals(first10) && !auto(cut).p.containsKey("removed"), "a rollback cut off by a power loss is finished");

        Path lost = game(); candidate(lost, "1.0"); FabricLaunch.wanted(lost); FabricLaunch.proven(lost, "test"); candidate(lost, "2.0");
        try (var s = Files.list(lost.resolveSibling(AutoMods.GOOD))) { Files.delete(s.findFirst().orElseThrow()); }
        fail(lost); FabricLaunch.wanted(lost); fail(lost);
        ok(FabricLaunch.wanted(lost) && jars(lost.resolve("mods")).equals(ALL), "good copies damaged: the whole packaged set, never half a set");

        // Trimmed Controlify comes back with a new set, and its link with it.
        Path t = game(); FabricLaunch.wanted(t); fail(t); FabricLaunch.wanted(t); fail(t); FabricLaunch.wanted(t); candidate(t, "5.0");
        ok(FabricLaunch.wanted(t) && jars(t.resolve("mods")).contains(LINK), "a new Controlify after a trim gets its link again");
        FabricLaunch.proven(t, "test"); ok(!FabricLaunch.load(t).containsKey("trimmed"), "and the trim is forgotten once it works");

        // Vanilla mode after four failures: a new set gets its chance.
        Path v = game(); FabricLaunch.wanted(v); for (int i = 0; i < 4; i++) { fail(v); FabricLaunch.wanted(v); }
        ok(!FabricLaunch.wanted(v), "without Fabric after four failures"); candidate(v, "6.0"); ok(FabricLaunch.wanted(v), "a new set is tried there too");
        Files.delete(v.resolve("mods/sodium-6.0.jar")); ok(FabricLaunch.wanted(v) && auto(v).set("mods").size() == 2, "a removed file leaves the candidate");

        ok(!FabricLaunch.crashed(g, 0), "no crash report"); Files.createDirectories(g.resolve("crash-reports")); Files.writeString(g.resolve("crash-reports/crash-1.txt"), "x");
        ok(FabricLaunch.crashed(g, System.currentTimeMillis()) && !FabricLaunch.crashed(g, System.currentTimeMillis() + 60_000), "only a new crash report counts");
    }

    static void versions() throws Throwable {
        String[][] table = {{"~26.4-", "26.4.1-rc-3", "yes"}, {"26.4.x", "26.4.1-rc-3", "yes"}, {"~26.4", "26.4.1-rc-3", "yes"}, {">=26.4 <26.5", "26.4.1", "yes"}, {"26.4", "26.4.1", "no"},
            {">=26.4- <26.5-", "26.4", "yes"}, {">=26.4- <26.5-", "26.4.1-rc-3", "yes"}, {">=26.4- <26.5-", "26.4-rc-1", "yes"}, {">=26.4- <26.5-", "26.5-snapshot-1", "no"},
            {">=26.4- <26.5-", "26.5", "no"}, {">=26.4- <26.5-", "26.3", "no"}, {"*", "27.1", "yes"}, {"not a range ???", "26.4", "no"}};
        for (String[] r : table) equal(ModInfo.accepts(stage, List.of(r[0]), r[1]) ? "yes" : "no", r[2], "range " + r[0] + " and " + r[1]);
        for (String[] pin : FabricPins.MODS) ok(ModInfo.accepts(stage, ModInfo.read(stage.resolve(pin[0])).minecraft, "26.4") && ModInfo.read(stage.resolve(pin[0])).id.equals(pin[3]), pin[0] + " accepts 26.4");

        System.setProperty("alilauncher.game25.version", "26.4.1-rc-3");
        Path g = game();
        ok(FabricLaunch.wanted(g) && jars(g.resolve("mods")).equals(ALL) && auto(g).p.getProperty("state").equals("candidate"), "26.4.1-rc-3: the packaged mods fit by their own ranges and are on trial");
        fail(g); FabricLaunch.wanted(g); fail(g);
        ok(!FabricLaunch.wanted(g) && jars(g.resolve("mods")).equals(Set.of(LINK)) && auto(g).p.getProperty("state").equals("none"), "they fail twice there: the game starts without mods");
        ok(!FabricLaunch.wanted(g) && jars(g.resolve("mods")).equals(Set.of(LINK)), "and they do not come back");
        System.setProperty("alilauncher.game25.version", "26.5");
        Path n = game();
        ok(!FabricLaunch.wanted(n) && !Files.exists(n.resolve("mods")) && !Files.exists(n.resolveSibling(AutoMods.FILE)), "26.5: no packaged mod fits, nothing is added, starts without Fabric");
        fakeMod(n.resolve("mods"), "controlify-9.jar", "controlify");
        ok(FabricLaunch.wanted(n) && !jars(n.resolve("mods")).contains(LINK), "26.5 with the player's Controlify: Fabric, without the 26.4 link");
        System.clearProperty("alilauncher.game25.version");
        equal(Integer.toHexString(StartProgress.encode(StartProgress.MODS, 12, 52)), "4100c034", "progress number");
        equal(StartProgress.encode(StartProgress.MODS, 99999, -3), StartProgress.encode(1, 4095, 0), "progress limits");
    }
}
