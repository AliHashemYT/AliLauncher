/* AliLauncher — created and maintained by AliHashemYT.
 * 2.67: fixed-size IO pools for Minecraft 26.x on the PS4.
 *
 * Util.makeIoExecutor builds IO_POOL ("IO-Worker-") and DOWNLOAD_POOL ("Download-") with
 * Executors.newCachedThreadPool: no thread limit, and idle threads die after 60 s and are started
 * again on the next burst. On the PS4 every thread start draws on a small per-process pool, and
 * 2.65/2.66 crashed with "unable to create native thread" while these pools (and the threads they
 * start, such as HTTPS handshake notifiers) were growing. This rewrites that one call so each pool
 * gets at most POOL_THREADS threads (idle ones still end after 60 s), and further work waits in a queue.
 *
 * The rewrite changes exactly one instruction of Util.makeIoExecutor(String,boolean):
 *   invokestatic Executors.newCachedThreadPool(ThreadFactory) -> invokestatic IoPoolCap.pool(ThreadFactory)
 * Shape-checked: anything unexpected installs nothing and the game runs unchanged. */
package org.alilauncher.port263;

import java.io.IOException;
import java.lang.classfile.*;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.constant.ClassDesc;
import java.lang.constant.MethodTypeDesc;
import java.lang.invoke.MethodHandles;
import java.util.concurrent.*;

public final class IoPoolCap {
    static final int POOL_THREADS = 4;
    static final String TARGET = "net.minecraft.util.Util", ANCHOR = "net.minecraft.util.Mth";
    static final String METHOD = "makeIoExecutor", METHOD_TYPE = "(Ljava/lang/String;Z)Lnet/minecraft/TracingExecutor;";
    static final String OWNER = "java/util/concurrent/Executors", CALL = "newCachedThreadPool";
    static final String CALL_TYPE = "(Ljava/util/concurrent/ThreadFactory;)Ljava/util/concurrent/ExecutorService;";
    private IoPoolCap() {}

    /** The replacement for Executors.newCachedThreadPool(factory) in Util.makeIoExecutor. */
    public static ExecutorService pool(ThreadFactory factory) {
        // Idle threads still end after 60 s, as in Minecraft's own pool, so nothing keeps the JVM alive at exit.
        ThreadPoolExecutor pool = new ThreadPoolExecutor(POOL_THREADS, POOL_THREADS, 60L, TimeUnit.SECONDS, new LinkedBlockingQueue<>(), factory);
        pool.allowCoreThreadTimeOut(true);
        return pool;
    }

    /** Never throws: on any problem the game keeps Minecraft's own pools. */
    public static void install() {
        try { System.out.println("ALI267 io pools: " + installOrExplain()); }
        catch (Throwable failure) { System.out.println("ALI267 io pools: not installed (" + failure + ")"); }
    }

    static String installOrExplain() throws Exception {
        ClassLoader loader = IoPoolCap.class.getClassLoader();
        byte[] original;
        try (var in = loader.getResourceAsStream(TARGET.replace('.', '/') + ".class")) {
            if (in == null) return "no Util class, not installed";
            original = in.readAllBytes();
        }
        byte[] bytes = transform(original);
        if (bytes == null) return "makeIoExecutor has an unknown shape, not installed";
        Class<?> anchor = Class.forName(ANCHOR, false, loader);
        var lookup = MethodHandles.privateLookupIn(anchor, MethodHandles.lookup());
        // Throws LinkageError if Util is already loaded: then nothing changed.
        if (!lookup.defineClass(bytes).getName().equals(TARGET)) throw new IOException("defined an unexpected class");
        return POOL_THREADS + " threads each for IO-Worker and Download";
    }

    /** The rewritten Util, or null unless there is exactly one matching call, inside makeIoExecutor. */
    static byte[] transform(byte[] original) {
        var cf = ClassFile.of();
        ClassModel model = cf.parse(original);
        if (!model.thisClass().asInternalName().equals(TARGET.replace('.', '/'))) return null;
        int inside = 0, total = 0;
        for (MethodModel m : model.methods()) {
            boolean target = m.methodName().equalsString(METHOD) && m.methodType().equalsString(METHOD_TYPE);
            if (m.code().isEmpty()) continue;
            for (CodeElement e : m.code().get()) if (matches(e)) { total++; if (target) inside++; }
        }
        if (inside != 1 || total != 1) return null;
        ClassDesc self = ClassDesc.of(IoPoolCap.class.getName());
        MethodTypeDesc type = MethodTypeDesc.ofDescriptor(CALL_TYPE);
        CodeTransform swap = (b, e) -> { if (matches(e)) b.invokestatic(self, "pool", type); else b.with(e); };
        return cf.transformClass(model, ClassTransform.transformingMethodBodies(
            m -> m.methodName().equalsString(METHOD) && m.methodType().equalsString(METHOD_TYPE), swap));
    }

    static boolean matches(CodeElement e) {
        return e instanceof InvokeInstruction i && i.opcode() == Opcode.INVOKESTATIC && !i.isInterface()
            && i.owner().asInternalName().equals(OWNER) && i.name().equalsString(CALL) && i.type().equalsString(CALL_TYPE);
    }
}
