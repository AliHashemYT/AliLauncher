/* AliLauncher by AliHashemYT. Host test of the 2.67 boot additions (IoPoolCap, OptionsGuard). */
package org.alilauncher.port263;

import java.lang.classfile.*;
import java.lang.classfile.instruction.InvokeInstruction;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.concurrent.*;

public final class Boot267Test {
    static int checks;
    static void check(boolean ok, String what) { if (!ok) throw new AssertionError(what); checks++; }

    public static void main(String[] a) throws Exception {
        // IoPoolCap against the real Util of this version.
        byte[] util;
        try (var in = Boot267Test.class.getClassLoader().getResourceAsStream("net/minecraft/util/Util.class")) { util = in.readAllBytes(); }
        byte[] out = IoPoolCap.transform(util);
        check(out != null, "Util transform found its call");
        int cached = 0, ours = 0;
        for (MethodModel m : ClassFile.of().parse(out).methods()) {
            if (m.code().isEmpty()) continue;
            for (CodeElement e : m.code().get()) if (e instanceof InvokeInstruction i) {
                if (i.name().equalsString("newCachedThreadPool")) cached++;
                if (i.owner().asInternalName().equals("org/alilauncher/port263/IoPoolCap") && i.name().equalsString("pool")) {
                    ours++; check(m.methodName().equalsString("makeIoExecutor"), "call is in makeIoExecutor");
                }
            }
        }
        check(cached == 0 && ours == 1, "exactly one call replaced");
        check(ClassFile.of().verify(out).isEmpty(), "rewritten Util verifies: " + ClassFile.of().verify(out));
        check(IoPoolCap.transform(out) == null, "second transform installs nothing");
        // The pool: never more than POOL_THREADS threads, queued work still runs.
        var started = new java.util.concurrent.atomic.AtomicInteger();
        ExecutorService pool = IoPoolCap.pool(r -> { started.incrementAndGet(); Thread t = new Thread(r); t.setDaemon(true); return t; });
        var latch = new CountDownLatch(40);
        for (int i = 0; i < 40; i++) pool.execute(() -> { try { Thread.sleep(5); } catch (InterruptedException e) {} latch.countDown(); });
        check(latch.await(20, TimeUnit.SECONDS), "queued work completes");
        check(started.get() == IoPoolCap.POOL_THREADS, "threads started: " + started.get());
        pool.shutdownNow();

        // OptionsGuard.
        Path dir = Files.createTempDirectory("og"), o = dir.resolve("options.txt");
        Files.writeString(o, "version:5136\nrealmsNotifications:true\nrenderDistance:18\nsimulationDistance:12\nfov:0.5\n");
        String r = OptionsGuard.change(o);
        check(Files.readString(o).equals("version:5136\nrealmsNotifications:false\nrenderDistance:12\nsimulationDistance:8\nfov:0.5\n"), "clamped: " + r + " / " + Files.readString(o));
        check(OptionsGuard.change(o).equals("within limits"), "second run changes nothing");
        Files.writeString(o, "renderDistance:6\nsimulationDistance:5\n");
        OptionsGuard.change(o);
        check(Files.readString(o).equals("renderDistance:6\nsimulationDistance:5\nrealmsNotifications:false\n"), "lower values kept, realms line added");
        check(OptionsGuard.change(dir.resolve("missing.txt")).equals("no plain options.txt"), "missing file");
        check(!Files.exists(dir.resolve("options.txt.ali-tmp")), "no temporary file left");
        System.out.println("BOOT267_TEST PASSED checks=" + checks);
    }
}
