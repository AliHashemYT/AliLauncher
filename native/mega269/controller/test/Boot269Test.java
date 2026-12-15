/* AliLauncher - created and maintained by AliHashemYT. 2.69 checks: the Controlify patch, KnotHooks.sharedSdl, default mods.
 * Usage: java -cp <boot classes;26.4 classpath> org.alilauncher.port263.Boot269Test <controlify jar> <stage with the controller mod> */
package org.alilauncher.port263;

import java.lang.classfile.*;
import java.lang.constant.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

public final class Boot269Test {
    static int checks;
    static void ok(boolean c, String what) { if (!c) throw new AssertionError(what); checks++; System.out.println("ok " + what); }
    static final String LINK = "alilauncher-controller-1.0.0.jar", CONTROLIFY = "controlify-4.1.0+mc26.4-universal.jar";
    static Set<String> jars(Path mods) throws Exception { try (var s = Files.list(mods)) { return new TreeSet<>(s.map(p -> p.getFileName().toString()).filter(n -> n.endsWith(".jar")).toList()); } }

    public static void main(String[] a) throws Throwable {
        byte[] raw;
        try (ZipFile z = new ZipFile(a[0])) { raw = z.getInputStream(z.getEntry(ControlifySdlFix.TARGET.replace('.', '/') + ".class")).readAllBytes(); }
        byte[] fixed = KnotHooks.transform(ControlifySdlFix.TARGET.replace('.', '/') + ".class", raw);
        ok(!Arrays.equals(raw, fixed), "Controlify 4.1.0's SDL loader is patched");
        ok(ClassFile.of().verify(fixed).isEmpty(), "the patched class verifies");
        ok(ClassFile.of().parse(fixed).methods().size() == ClassFile.of().parse(raw).methods().size(), "no method added or removed");
        ok(ControlifySdlFix.transform(fixed) == null, "an already changed body is not touched (not the known shape)");
        byte[] renamed = ClassFile.of().build(ClassDesc.of(ControlifySdlFix.TARGET), b -> b.withMethodBody("loadFromLwjgl", MethodTypeDesc.ofDescriptor(ControlifySdlFix.METHOD_TYPE),
            ClassFile.ACC_PRIVATE | ClassFile.ACC_STATIC, c -> c.aconst_null().areturn()));
        ok(KnotHooks.transform(ControlifySdlFix.TARGET, renamed) == renamed, "another Controlify version is left alone");

        ok(KnotHooks.sharedSdl(Boot269Test.class).isEmpty(), "without the controller mod: Optional.empty");
        // The patched loader, run for real in its own class loader with a stand-in for the mod.
        Path stand = Files.createTempDirectory("ali269");
        byte[] link = ClassFile.of().build(ClassDesc.of(KnotHooks.SHARED_SDL), b -> b.withFlags(ClassFile.ACC_PUBLIC).withMethodBody("open", MethodTypeDesc.ofDescriptor("()Ljava/lang/Object;"),
            ClassFile.ACC_PUBLIC | ClassFile.ACC_STATIC, c -> c.ldc("shared").areturn()));
        Files.createDirectories(stand.resolve("com/alihashemyt/padlink")); Files.write(stand.resolve("com/alihashemyt/padlink/PadLink.class"), link);
        try (URLClassLoader l = new URLClassLoader(new URL[]{stand.toUri().toURL()}, Boot269Test.class.getClassLoader())) {
            ok(KnotHooks.sharedSdl(Class.forName(KnotHooks.SHARED_SDL, true, l)).orElseThrow().equals("shared"), "with the controller mod: its SDL, found through the caller's class loader");
        }

        Path stage = Path.of(a[1]), tmp = Files.createTempDirectory("ali269");
        ok(FabricLaunch.family(CONTROLIFY).equals("controlify") && FabricLaunch.family(LINK).equals("alilauncher-controller")
            && FabricLaunch.family("yet_another_config_lib_v3-3.9.12+26.4-fabric.jar").equals("yet_another_config_lib_v3"), "mod names without versions");
        Set<String> all = new TreeSet<>();
        for (String[] p : FabricPins.MODS) all.add(Path.of(p[0]).getFileName().toString());
        ok(all.size() == 5 && all.contains(LINK), "the pins list the controller mod");

        Path fresh = tmp.resolve("fresh/mods"); FabricLaunch.seed(fresh.getParent(), stage);
        ok(jars(fresh).equals(all), "new instance: every default mod");
        Files.delete(fresh.resolve(CONTROLIFY)); Files.delete(fresh.resolve(LINK)); FabricLaunch.seed(fresh.getParent(), stage);
        ok(!jars(fresh).contains(CONTROLIFY) && !jars(fresh).contains(LINK), "deleted mods do not come back");

        Path v1 = tmp.resolve("v1/mods"); Files.createDirectories(v1);
        for (String n : all) if (!n.equals(LINK) && !n.startsWith("sodium")) Files.copy(stage.resolve("mods").resolve(n), v1.resolve(n));
        Files.writeString(v1.resolve("my-own-mod.jar"), "x");
        Files.writeString(v1.resolve(FabricLaunch.SEEDED_V1), "schema=1\nbuild=2.68\ncopied=" + String.join(",", all) + "\n");
        FabricLaunch.seed(v1.getParent(), stage);
        Set<String> want = new TreeSet<>(all); want.removeIf(n -> n.startsWith("sodium")); want.add("my-own-mod.jar");
        ok(jars(v1).equals(want), "2.68 instance: only the new mod is added; Sodium, deleted by the player, stays deleted");

        Path other = tmp.resolve("other/mods"); Files.createDirectories(other); Files.writeString(other.resolve("controlify-4.2.0+mc26.4.jar"), "x");
        FabricLaunch.seed(other.getParent(), stage);
        ok(!jars(other).contains(CONTROLIFY) && jars(other).contains(LINK), "a version the player installed is not doubled");

        Path t = tmp.resolve("trim/mods"); FabricLaunch.seed(t.getParent(), stage); FabricLaunch.trim(t.getParent());
        ok(jars(t).equals(new TreeSet<>(all.stream().filter(n -> n.startsWith("fabric-api") || n.startsWith("sodium")).toList()))
            && Files.isRegularFile(t.resolve(FabricLaunch.DISABLED).resolve(LINK)), "two failed starts: Controlify, its library and the controller mod move aside together");
        FabricLaunch.seed(t.getParent(), stage);
        ok(jars(t).size() == 2, "and stay aside");
        System.out.println("BOOT269_TEST ok checks=" + checks);
    }
}
