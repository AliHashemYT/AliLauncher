package org.lwjgl.system;

import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicReference;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import org.lwjgl.Version;
import static org.lwjgl.system.MemoryUtil.*;
import static org.lwjgl.system.libc.LibCString.*;
import static org.lwjgl.system.jni.JNINativeInterface.*;

/** Reference test of the actual 3.3.1 Java classes and newly built desktop C
 * wrappers. Desktop JNI evidence never establishes an Orbis JVM. */
public final class CoreReferenceProbe {
    private static int cases;
    private static void require(boolean value) {
        if (!value) throw new AssertionError("LWJGL reference case " + (cases + 1));
    }
    public static void main(String[] args) throws Exception {
        require(Version.VERSION_MAJOR == 3 && Version.VERSION_MINOR == 3 && Version.VERSION_REVISION == 1);
        require(MemoryAccessJNI.getPointerSize() == 8);
        cases++;
        ByteBuffer allocated = memCalloc(64);
        try {
            for (int i = 0; i < 64; i++) require(allocated.get(i) == 0);
            for (int i = 0; i < 64; i++) allocated.put(i, (byte) (i ^ 0x65));
            allocated = memRealloc(allocated, 4096);
            for (int i = 0; i < 64; i++) require(allocated.get(i) == (byte) (i ^ 0x65));
            cases++;
            long p = memAddress(allocated);
            MemoryAccessJNI.nputByte(p, (byte) -91);
            require(MemoryAccessJNI.ngetByte(p) == -91);
            MemoryAccessJNI.nputShort(p + 8, (short) -19311);
            require(MemoryAccessJNI.ngetShort(p + 8) == -19311);
            MemoryAccessJNI.nputInt(p + 16, -123456789);
            require(MemoryAccessJNI.ngetInt(p + 16) == -123456789);
            MemoryAccessJNI.nputLong(p + 24, -7123456789012345678L);
            require(MemoryAccessJNI.ngetLong(p + 24) == -7123456789012345678L);
            MemoryAccessJNI.nputFloat(p + 32, -13.25f);
            require(MemoryAccessJNI.ngetFloat(p + 32) == -13.25f);
            MemoryAccessJNI.nputDouble(p + 40, 123456.125);
            require(MemoryAccessJNI.ngetDouble(p + 40) == 123456.125);
            MemoryAccessJNI.nputAddress(p + 48, p);
            require(MemoryAccessJNI.ngetAddress(p + 48) == p);
            cases++;
            for (int i = 0; i < 16; i++) allocated.put(i, (byte) i);
            nmemmove(p + 4, p, 16);
            for (int i = 0; i < 16; i++) require(allocated.get(i + 4) == i);
            byte[] source = new byte[] {31, -11, 99, 127, -128, 0};
            byte[] copy = new byte[source.length];
            nmemcpy(copy, source, source.length);
            require(Arrays.equals(source, copy));
            nmemset(copy, 0x49, copy.length);
            for (byte value : copy) require(value == 0x49);
            cases++;
            long invoked = JNI.invokePP(137, MemoryAccessJNI.malloc);
            require(invoked != 0);
            try { MemoryAccessJNI.nputInt(invoked, 78123); require(MemoryAccessJNI.ngetInt(invoked) == 78123); }
            finally { JNI.invokePV(invoked, MemoryAccessJNI.free); }
            cases++;
        } finally { memFree(allocated); }
        long aligned = nmemAlignedAlloc(64, 137);
        try { require(aligned != 0 && (aligned & 63) == 0); }
        finally { nmemAlignedFree(aligned); }
        cases++;
        Object original = new Object();
        long reference = NewGlobalRef(original);
        try { require(reference != 0 && memGlobalRefToObject(reference) == original); }
        finally { DeleteGlobalRef(reference); }
        cases++;
        AtomicReference<Throwable> failure = new AtomicReference<>();
        Thread[] threads = new Thread[4];
        long[] environments = new long[threads.length];
        CountDownLatch ready = new CountDownLatch(threads.length);
        CountDownLatch release = new CountDownLatch(1);
        for (int i = 0; i < threads.length; i++) {
            final int index = i;
            threads[i] = new Thread(() -> {
                try {
                    environments[index] = ThreadLocalUtil.setupEnvData();
                    if (environments[index] == 0) throw new AssertionError("TLS native state");
                    ready.countDown();
                    if (!release.await(10, TimeUnit.SECONDS)) throw new AssertionError("TLS barrier timeout");
                    for (int j = 0; j < 100; j++) {
                        ByteBuffer buffer = memAlloc(24);
                        try { buffer.putLong(0, 7123456789012345678L); if (buffer.getLong(0) != 7123456789012345678L) throw new AssertionError("TLS allocation"); }
                        finally { memFree(buffer); }
                    }
                } catch (Throwable error) { failure.compareAndSet(null, error); ready.countDown(); }
            });
            threads[i].start();
        }
        boolean reached = ready.await(10, TimeUnit.SECONDS);
        // Keep every native environment alive while comparing thread isolation.
        boolean isolated = reached;
        for (int i = 0; i < environments.length; i++) {
            isolated &= environments[i] != 0;
            for (int j = 0; j < i; j++) isolated &= environments[i] != environments[j];
        }
        release.countDown();
        for (Thread thread : threads) { thread.join(10000); require(!thread.isAlive()); }
        if (failure.get() != null) throw new AssertionError("LWJGL native TLS reference failed", failure.get());
        require(isolated);
        cases++;
        require(cases == 8);
        System.out.println("{\"schema\":1,\"evidence\":\"desktop-reference\",\"sourceVersion\":\"3.3.1\",\"completedCases\":8,\"status\":\"passed\",\"ps4Verified\":false}");
    }
}
