/* AliLauncher — created and maintained by AliHashemYT.
 * 2.65: a light sampler that says where 26.4 spends its time on the console while a world is open.
 *
 * Every 2 seconds, while the integrated server runs, it takes every thread's stack (one short safepoint)
 * and counts, per thread group (Server thread, Render thread, Worker-Main, IO-Worker, ...), the thread
 * state and the frame it is in: the top frame and the first Minecraft frame under it. Every 30 seconds it
 * prints one compact block to the game log (java.log): GC count and time in the window (from the
 * collector beans), heap in use, and the top entries per group. Nothing is written elsewhere and any
 * failure only ends the sampler. */
package org.alilauncher.port263;

import java.lang.management.GarbageCollectorMXBean;
import java.lang.management.ManagementFactory;
import java.util.*;

public final class GameSampler implements Runnable {
    static final long SAMPLE_MS = Long.getLong("alilauncher.sampler.sampleMs", 2000), REPORT_MS = Long.getLong("alilauncher.sampler.reportMs", 30_000);  // overrides: host test only
    static final int TOP = 6;
    private final Map<String, Map<String, Integer>> frames = new TreeMap<>();
    private final Map<String, Map<String, Integer>> states = new TreeMap<>();
    private int samples;
    private long gcCount = -1, gcMillis;
    private GameSampler() {}

    public static void start() {
        try {
            Thread t = new Thread(new GameSampler(), "AliLauncher sampler");
            t.setDaemon(true);
            t.setPriority(Thread.MIN_PRIORITY);
            t.start();
            System.out.println("ALI265 sampler started");
        } catch (Throwable failure) {
            System.out.println("ALI265 sampler not started: " + failure);
        }
    }

    static String group(String name) {
        if (name == null) return "?";
        String g = name.replaceAll("[-#\\s]*[0-9]+$", "");
        return g.isEmpty() ? name : g;
    }

    static boolean idleFrame(StackTraceElement e) {
        String c = e.getClassName();
        return c.startsWith("jdk.internal.misc.Unsafe") || c.startsWith("java.util.concurrent.locks.LockSupport")
            || c.equals("java.lang.Thread") || c.startsWith("java.lang.Object");
    }

    static String describe(StackTraceElement[] stack) {
        if (stack.length == 0) return "(no frames)";
        StackTraceElement top = stack[0];
        int i = 0;
        while (i < stack.length - 1 && idleFrame(stack[i])) i++;
        String first = null;
        for (StackTraceElement e : stack) {
            String c = e.getClassName();
            if (c.startsWith("net.minecraft.") || c.startsWith("com.mojang.")) { first = e.getClassName() + "." + e.getMethodName(); break; }
        }
        String here = stack[i].getClassName() + "." + stack[i].getMethodName() + (top.isNativeMethod() ? "[native]" : "");
        return first == null || first.equals(stack[i].getClassName() + "." + stack[i].getMethodName()) ? here : here + " <- " + first;
    }

    private static void add(Map<String, Map<String, Integer>> to, String group, String key) {
        to.computeIfAbsent(group, k -> new HashMap<>()).merge(key, 1, Integer::sum);
    }

    @Override public void run() {
        long nextReport = 0;
        try {
            while (true) {
                Thread.sleep(SAMPLE_MS);
                Map<Thread, StackTraceElement[]> all = Thread.getAllStackTraces();
                boolean world = false;
                for (Thread t : all.keySet()) if ("Server thread".equals(t.getName())) world = true;
                if (!world) { if (samples > 0) report(); nextReport = 0; continue; }
                if (nextReport == 0) { nextReport = System.currentTimeMillis() + REPORT_MS; gcWindow(); }
                samples++;
                for (var e : all.entrySet()) {
                    Thread t = e.getKey();
                    if (t == Thread.currentThread()) continue;
                    String g = group(t.getName());
                    if (!(g.equals("Server thread") || g.equals("Render thread") || g.startsWith("Worker-Main") || g.startsWith("IO-Worker")
                          || g.startsWith("Chunk") || g.startsWith("Light") || g.contains("Download"))) continue;
                    Thread.State s = t.getState();
                    add(states, g, s.name());
                    if (s == Thread.State.RUNNABLE || s == Thread.State.BLOCKED) add(frames, g, describe(e.getValue()));
                }
                if (System.currentTimeMillis() >= nextReport) { report(); nextReport = System.currentTimeMillis() + REPORT_MS; }
            }
        } catch (Throwable failure) {
            System.out.println("ALI265 sampler stopped: " + failure);
        }
    }

    /* GC count and milliseconds since the last call, or -1 when the beans are unavailable. */
    private long[] gcWindow() {
        try {
            long count = 0, millis = 0;
            for (GarbageCollectorMXBean b : ManagementFactory.getGarbageCollectorMXBeans()) { count += Math.max(0, b.getCollectionCount()); millis += Math.max(0, b.getCollectionTime()); }
            long[] d = gcCount < 0 ? new long[]{0, 0} : new long[]{count - gcCount, millis - gcMillis};
            gcCount = count; gcMillis = millis;
            return d;
        } catch (Throwable unavailable) { return new long[]{-1, -1}; }
    }

    private void report() {
        long[] gc = gcWindow();
        Runtime r = Runtime.getRuntime();
        StringBuilder b = new StringBuilder();
        b.append("ALI265_PROFILE samples=").append(samples).append(" gcCount=").append(gc[0]).append(" gcMs=").append(gc[1])
         .append(" heapUsedMB=").append((r.totalMemory() - r.freeMemory()) >> 20).append(" heapTotalMB=").append(r.totalMemory() >> 20).append('\n');
        for (String g : states.keySet()) {
            b.append("ALI265_GROUP ").append(g).append(" states=").append(new TreeMap<>(states.get(g))).append('\n');
            Map<String, Integer> f = frames.getOrDefault(g, Map.of());
            f.entrySet().stream().sorted(Map.Entry.<String, Integer>comparingByValue().reversed()).limit(TOP)
             .forEach(x -> b.append("ALI265_FRAME ").append(g).append(' ').append(x.getValue()).append(' ').append(x.getKey()).append('\n'));
        }
        System.out.print(b);
        System.out.flush();
        frames.clear(); states.clear(); samples = 0;
    }
}
