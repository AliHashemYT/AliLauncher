/* AliLauncher by AliHashemYT. Host test for the 2.64 boot-jar additions, run against a real client jar's classpath. */
package org.alilauncher.port263;

import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

public class Boot264Test {
    static int checks;
    static volatile double sink;
    static void spin() { double x = 0; for (int i = 0; i < 100000; i++) x += Math.sqrt(i); sink = x; }
    static void check(boolean ok, String what) { if (!ok) throw new AssertionError(what); checks++; }

    public static void main(String[] a) throws Throwable {
        ClassLoader loader = Boot264Test.class.getClassLoader();
        byte[] original;
        try (var in = loader.getResourceAsStream("com/mojang/blaze3d/pipeline/PipelineBuilder.class")) { original = in.readAllBytes(); }
        byte[] bytes = PipelineCompileLock.transform(original);
        check(bytes != null, "26.4 PipelineBuilder recognised");
        try { PipelineCompileLock.transform(bytes); check(false, "second rewrite refused"); } catch (java.io.IOException expected) { check(true, ""); }
        // Real install: defines the class in the client's package; then link+verify it.
        check(PipelineCompileLock.install(), "install");
        Class<?> pb = Class.forName("com.mojang.blaze3d.pipeline.PipelineBuilder", true, loader);
        Method pub = null, locked = null, unlocked = null;
        for (Method m : pb.getDeclaredMethods()) {
            if (m.getName().equals("compilePipeline") && m.getParameterCount() == 3) pub = m;
            if (m.getName().equals(PipelineCompileLock.LOCKED)) locked = m;
            if (m.getName().equals(PipelineCompileLock.UNLOCKED)) unlocked = m;
        }
        check(pub != null && Modifier.isPublic(pub.getModifiers()) && !Modifier.isStatic(pub.getModifiers()), "public wrapper kept");
        check(locked != null && Modifier.isStatic(locked.getModifiers()) && Modifier.isSynchronized(locked.getModifiers()) && Modifier.isPrivate(locked.getModifiers()), "static synchronized lock");
        check(unlocked != null && Modifier.isPrivate(unlocked.getModifiers()) && !Modifier.isStatic(unlocked.getModifiers()), "private original");
        // The wrapper goes through the lock: while another thread holds PipelineBuilder.class, a call must wait.
        Object device = Proxy.newProxyInstance(loader, new Class<?>[]{Class.forName("com.mojang.renderpearl.api.device.GpuDevice", false, loader)}, (p, m, args) -> {
            if (m.getReturnType() == boolean.class) return false; if (m.getReturnType() == int.class) return 0; return null; });
        // The constructor needs LWJGL natives; the lock test only needs an instance, so skip it.
        Field uf = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe"); uf.setAccessible(true);
        Object builder = Class.forName("sun.misc.Unsafe").getMethod("allocateInstance", Class.class).invoke(uf.get(null), pb);
        {
            final Object b = builder; final Method call = pub;
            CountDownLatch held = new CountDownLatch(1), release = new CountDownLatch(1);
            Thread holder = new Thread(() -> { synchronized (pb) { held.countDown(); try { release.await(); } catch (InterruptedException e) {} } });
            holder.start(); held.await();
            CompletableFuture<Throwable> worker = CompletableFuture.supplyAsync(() -> { try { call.invoke(b, null, null, null); return null; } catch (Throwable t) { return t; } });
            Thread.sleep(400);
            check(!worker.isDone(), "compile waits for the lock");
            release.countDown();
            Throwable t = worker.get(10, TimeUnit.SECONDS);
            check(t instanceof InvocationTargetException && t.getCause() instanceof NullPointerException, "original body ran after the lock: " + t);
            check(Arrays.stream(t.getCause().getStackTrace()).anyMatch(e -> e.getMethodName().equals(PipelineCompileLock.UNLOCKED)), "through ali$compileUnlocked");
        }
        // GameDistances.
        Path root = Files.createTempDirectory("ali264");
        Path g1 = Files.createDirectories(root.resolve("fresh"));
        check(GameDistances.change(g1).startsWith("new options.txt custom"), "fresh");
        check(Files.readString(g1.resolve("options.txt")).equals("version:" + a[0] + "\ngraphicsPreset:\"custom\"\nrenderDistance:8\nsimulationDistance:6\n"), "fresh body: " + Files.readString(g1.resolve("options.txt")));
        check(GameDistances.change(g1).equals("already applied"), "marker");
        Path g2 = Files.createDirectories(root.resolve("defaults"));
        // The reporter's real 2.63 options.txt (fancy, 16/12), when given.
        if (a.length > 1) {
            Path real = Files.createDirectories(root.resolve("real"));
            String before = Files.readString(Path.of(a[1]));
            Files.writeString(real.resolve("options.txt"), before);
            check(GameDistances.change(real).startsWith("defaults lowered"), "real file");
            String after = Files.readString(real.resolve("options.txt"));
            check(after.equals(before.replace("graphicsPreset:\"fancy\"", "graphicsPreset:\"custom\"").replace("\nrenderDistance:16\n", "\nrenderDistance:8\n").replace("\nsimulationDistance:12\n", "\nsimulationDistance:6\n")), "real file: only three lines change");
        }
        Files.writeString(g2.resolve("options.txt"), "version:4790\nrenderDistance:16\ngraphicsPreset:\"fancy\"\nguiScale:2\nsimulationDistance:12\nlang:\"en_us\"\n");
        check(GameDistances.change(g2).startsWith("defaults lowered"), "defaults");
        check(Files.readString(g2.resolve("options.txt")).equals("version:4790\nrenderDistance:8\ngraphicsPreset:\"custom\"\nguiScale:2\nsimulationDistance:6\nlang:\"en_us\"\n"), "defaults body");
        Path g4 = Files.createDirectories(root.resolve("nopreset"));
        Files.writeString(g4.resolve("options.txt"), "renderDistance:16\nsimulationDistance:12\n");
        check(GameDistances.change(g4).startsWith("defaults lowered") && Files.readString(g4.resolve("options.txt")).equals("renderDistance:8\nsimulationDistance:6\ngraphicsPreset:\"custom\"\n"), "missing preset loads as fancy");
        for (String chosen : new String[]{"fast", "fabulous", "custom"}) {
            Path g5 = Files.createDirectories(root.resolve("preset-" + chosen));
            String body = "graphicsPreset:\"" + chosen + "\"\nrenderDistance:16\nsimulationDistance:12\n";
            Files.writeString(g5.resolve("options.txt"), body);
            check(GameDistances.change(g5).equals("player values kept") && Files.readString(g5.resolve("options.txt")).equals(body), "preset " + chosen + " kept");
        }
        Files.writeString(g2.resolve("options.txt"), "renderDistance:16\nsimulationDistance:12\n");
        check(GameDistances.change(g2).equals("already applied") && Files.readString(g2.resolve("options.txt")).contains("renderDistance:16"), "player's later 16 kept");
        Path g3 = Files.createDirectories(root.resolve("player"));
        Files.writeString(g3.resolve("options.txt"), "renderDistance:16\nsimulationDistance:10\n");
        check(GameDistances.change(g3).equals("player values kept") && Files.readString(g3.resolve("options.txt")).equals("renderDistance:16\nsimulationDistance:10\n"), "player values");
        check(Files.exists(g3.resolve(GameDistances.MARKER)), "marker after player values");
        check(!Files.exists(g2.resolve("options.txt.ali-tmp")), "no temp left");
        // GameSampler: a fake busy "Server thread"; the sampler must name its frame and report GC fields.
        check(GameSampler.group("Worker-Main-12").equals("Worker-Main") && GameSampler.group("Server thread").equals("Server thread"), "groups");
        var captured = new java.io.ByteArrayOutputStream(); var old = System.out;
        System.setOut(new java.io.PrintStream(captured, true));
        Thread busy = new Thread(() -> { while (!Thread.currentThread().isInterrupted()) spin(); }, "Server thread");
        busy.setDaemon(true); busy.start();
        GameSampler.start();
        Thread.sleep(1500); busy.interrupt(); busy.join(); Thread.sleep(800);
        System.setOut(old);
        String out = captured.toString();
        check(out.contains("ALI265 sampler started"), "sampler started");
        check(out.matches("(?s).*ALI265_PROFILE samples=[1-9][0-9]* gcCount=[0-9]+ gcMs=[0-9]+ heapUsedMB=.*"), "profile line: " + out);
        check(out.contains("ALI265_FRAME Server thread") && out.contains("Boot264Test.spin"), "busy frame named: " + out);
        check(!out.contains("sampler stopped"), "sampler kept running");
        System.out.println("BOOT264_TEST PASSED checks=" + checks);
    }
}
