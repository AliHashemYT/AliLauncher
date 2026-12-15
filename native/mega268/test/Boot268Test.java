/* AliLauncher — created and maintained by AliHashemYT. 2.68 checks for KnotHooks, FabricRoots and FabricLaunch.
 * Usage: java -cp <boot classes;26.4 classpath> org.alilauncher.port263.Boot268Test <26.4 client jar> <fabric stage> */
package org.alilauncher.port263;

import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

public final class Boot268Test {
    static int checks;
    static void ok(boolean c, String what) { if (!c) throw new AssertionError(what); checks++; System.out.println("ok " + what); }

    public static void main(String[] a) throws Throwable {
        Path client = Path.of(a[0]), stage = Path.of(a[1]);
        try (ZipFile z = new ZipFile(client.toFile())) {
            for (String n : new String[]{PipelineCompileLock.TARGET, JnaBootstrapFix.TARGET, IoPoolCap.TARGET, KnotHooks.TRANSIENT}) {
                byte[] raw = z.getInputStream(z.getEntry(n.replace('.', '/') + ".class")).readAllBytes();
                byte[] dotted = KnotHooks.transform(n, raw), resource = KnotHooks.transform(n.replace('.', '/') + ".class", raw);
                ok(!Arrays.equals(raw, dotted) && Arrays.equals(dotted, resource), "transform changes " + n + " (class or resource name)");
            }
            byte[] other = z.getInputStream(z.getEntry("net/minecraft/util/Mth.class")).readAllBytes();
            ok(KnotHooks.transform("net.minecraft.util.Mth", other) == other, "other classes untouched");
        }
        ok(KnotHooks.transform(PipelineCompileLock.TARGET, new byte[]{1, 2, 3}).length == 3, "broken class bytes pass through unchanged");
        for (String n : new String[]{"java.lang.String", "org.lwjgl.system.MemoryUtil", "org.alilauncher.port263.TransientBufferFix", "org.ps4java.auth.LauncherAccount"})
            ok(KnotHooks.parentFirst(n, "java."), "parent-first " + n);
        for (String n : new String[]{"net.minecraft.client.Minecraft", "com.mojang.blaze3d.platform.Window", "net.caffeinemc.mods.sodium.client.SodiumClientMod", "javax.Foo", "org.lwjglx.Foo"})
            ok(!KnotHooks.parentFirst(n, "java."), "Knot loads " + n);
        ok(KnotHooks.loadParent(ClassLoader.getSystemClassLoader(), "java.lang.String") == String.class, "java. classes from the platform loader");

        Path tmp = Files.createTempDirectory("ali268");
        Path game = tmp.resolve("game"), roots = tmp.resolve("roots");
        Files.createDirectories(game);
        System.setProperty(FabricRoots.PROPERTY, roots.toString());
        Path jar = stage.resolve("mods/sodium-fabric-0.9.4+mc26.4.jar");
        Path r1 = FabricRoots.root(jar), r2 = FabricRoots.root(jar);
        ok(Files.isDirectory(r1) && r1.equals(r2) && Files.isRegularFile(r1.resolve("fabric.mod.json")), "mod archive extracted once and reused");
        Path bad = tmp.resolve("bad.jar");
        try (var out = new ZipOutputStream(Files.newOutputStream(bad))) { out.putNextEntry(new ZipEntry("../escape.txt")); out.write(1); out.closeEntry(); }
        ok(FabricRoots.root(bad).equals(bad) && !Files.exists(tmp.resolve("escape.txt")), "unsafe archive stays an archive");
        ok(FabricRoots.root(stage.resolve("mods")).equals(stage.resolve("mods")), "folders are left alone");

        System.setProperty("alilauncher.fabric.root", stage.toString());
        ok(FabricLaunch.wanted(game), "first start uses Fabric");
        FabricLaunch.seed(game, stage);
        try (var s = Files.list(game.resolve("mods"))) { ok(s.filter(p -> p.toString().endsWith(".jar")).count() == FabricPins.MODS.length, "default mods seeded"); }
        Files.delete(game.resolve("mods/sodium-fabric-0.9.4+mc26.4.jar"));
        FabricLaunch.seed(game, stage);
        ok(!Files.exists(game.resolve("mods/sodium-fabric-0.9.4+mc26.4.jar")), "a removed default mod is not added back");
        Files.writeString(game.resolve(FabricLaunch.PENDING), "x");
        ok(FabricLaunch.wanted(game), "one failed start: still Fabric");
        Files.writeString(game.resolve(FabricLaunch.PENDING), "x");
        ok(FabricLaunch.wanted(game) && Files.isRegularFile(game.resolve("mods/disabled-by-alilauncher/controlify-4.1.0+mc26.4-universal.jar"))
            && Files.isRegularFile(game.resolve("mods/fabric-api-0.169.4+26.4.jar")), "two failed starts: optional mods moved aside");
        Files.writeString(game.resolve(FabricLaunch.PENDING), "x");
        ok(FabricLaunch.wanted(game), "three failed starts: still Fabric");
        FabricLaunch.clearFailures(game);
        ok(FabricLaunch.wanted(game), "a start that lasted resets the count");
        for (int i = 0; i < 4; i++) { Files.writeString(game.resolve(FabricLaunch.PENDING), "x"); FabricLaunch.wanted(game); }
        ok(!FabricLaunch.wanted(game), "four failed starts in a row: vanilla");
        Files.writeString(game.resolve(".alilauncher-fabric-state"), "build=2.67\nfails=9\n");
        ok(FabricLaunch.wanted(game), "a new build resets the fallback");
        Files.writeString(game.resolve(FabricLaunch.OPT_OUT), "");
        ok(!FabricLaunch.wanted(game), "alilauncher-vanilla.txt forces vanilla");
        System.setProperty("alilauncher.fabric.root", tmp.resolve("none").toString());
        Files.delete(game.resolve(FabricLaunch.OPT_OUT));
        ok(!FabricLaunch.wanted(game), "no packaged Fabric: vanilla");
        for (String[] pin : FabricPins.LIBS) FabricLaunch.check(stage.resolve(pin[0]), pin[1]);
        ok(true, "all " + FabricPins.LIBS.length + " loader jars match their pins");
        System.out.println("BOOT268_TEST ok checks=" + checks);
    }
}
