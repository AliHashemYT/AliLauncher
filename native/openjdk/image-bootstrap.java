/* Separate Java 17 probe bytecode. JNI caller chooses each stage explicitly. */
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.lang.ref.Reference;
import java.lang.ref.ReferenceQueue;
import java.lang.ref.WeakReference;
import java.util.Arrays;
import java.util.zip.Adler32;
import java.util.zip.CRC32;
import java.util.zip.DataFormatException;
import java.util.zip.Deflater;
import java.util.zip.Inflater;

class Ps4JavaBootstrapProbe {
    private static volatile int threadResult;
    private static native long nativeRoundTrip(int seed, long value, byte[] payload);
    private static native long nativeStressRoundTrip(int worker, int iteration, long value, byte[] payload);
    private static final int STRESS_WORKERS = 4;
    private static final int STRESS_ROUNDS = 64;
    private static final long STRESS_TIMEOUT_MILLIS = 8000;
    private static final long GC_TIMEOUT_MILLIS = 6000;

    public static int runArithmetic() {
        long accumulator = 17;
        for (int i = 0; i < 4096; i++) accumulator = (accumulator * 31 + i) & 0x7fffffffL;
        String value = "PS4 Java " + 17;
        if (!value.equals("PS4 Java 17") || !Arrays.equals(new int[] {1, 2, 3}, new int[] {1, 2, 3}))
            throw new AssertionError("Core class operations failed");
        return (int)accumulator;
    }

    public static int runThreadAndGc() throws InterruptedException {
        threadResult = 0;
        Thread worker = new Thread(() -> threadResult = runArithmetic(), "ps4-java-bootstrap");
        worker.setDaemon(true);
        worker.start();
        worker.join(2000);
        if (worker.isAlive()) throw new AssertionError("Worker did not join within 2000ms");
        if (threadResult != runArithmetic()) throw new AssertionError("Thread result mismatch");
        byte[][] allocations = new byte[128][];
        int bytes = 0;
        for (int i = 0; i < allocations.length; i++) {
            allocations[i] = new byte[4096];
            allocations[i][0] = (byte)i;
            bytes += allocations[i].length;
        }
        for (int i = 0; i < allocations.length; i++) {
            if (allocations[i][0] != (byte)i) throw new AssertionError("Allocation contents changed");
        }
        allocations = null;
        System.gc(); // Request only: caller must not label this proof of collection.
        return bytes;
    }

    public static int runFileRoundTrip(String directory) throws Exception {
        File target = new File(directory, "java-bootstrap-roundtrip.tmp");
        byte[] payload = {0, 1, 17, 31, 64, 127, (byte)128, (byte)255};
        try {
            try (FileOutputStream output = new FileOutputStream(target)) {
                output.write(payload);
            }
            byte[] read = new byte[payload.length];
            try (FileInputStream input = new FileInputStream(target)) {
                int total = 0;
                while (total < read.length) {
                    int count = input.read(read, total, read.length - total);
                    if (count < 0) throw new AssertionError("Unexpected end of file");
                    total += count;
                }
                if (input.read() != -1) throw new AssertionError("Extra file data");
            }
            if (!Arrays.equals(payload, read)) throw new AssertionError("File bytes mismatch");
            return read.length;
        } finally {
            if (target.exists() && !target.delete()) throw new AssertionError("Probe file cleanup failed");
        }
    }

    public static long runNativeRoundTrip() {
        byte[] payload = {11, 22, 33, 44};
        long value = 0x123456789abcdefL;
        long actual = nativeRoundTrip(17, value, payload);
        long expected = (value ^ 17L) + 11L + 22L + 33L + 44L;
        if (actual != expected || !Arrays.equals(payload, new byte[] {11, 22, 33, 44}))
            throw new AssertionError("JNI callback or array bytes mismatch");
        return actual;
    }

    private static void zipRoundTrip(byte[] payload, boolean raw, byte[] dictionary) throws DataFormatException {
        Deflater encoder = new Deflater(6, raw);
        Inflater decoder = null;
        try {
            decoder = new Inflater(raw);
            for (int repetition = 0; repetition < 2; repetition++) {
                if (repetition != 0) { encoder.reset(); decoder.reset(); }
                if (dictionary != null) encoder.setDictionary(dictionary);
                encoder.setInput(payload);
                encoder.finish();
                byte[] compressed = new byte[8192];
                int encoded = 0;
                for (int step = 0; step < 16 && !encoder.finished(); step++) {
                    int count = encoder.deflate(compressed, encoded, compressed.length - encoded);
                    if (count <= 0) throw new AssertionError("Deflater made no progress");
                    encoded += count;
                }
                if (!encoder.finished() || encoded == 0 || encoder.getBytesRead() != payload.length || encoder.getBytesWritten() != encoded)
                    throw new AssertionError("Deflater did not complete bounded input");
                decoder.setInput(compressed, 0, encoded);
                byte[] restored = new byte[payload.length + 1];
                int decoded = 0;
                for (int step = 0; step < 16 && !decoder.finished(); step++) {
                    int count = decoder.inflate(restored, decoded, restored.length - decoded);
                    decoded += count;
                    if (decoder.needsDictionary()) {
                        if (dictionary == null) throw new AssertionError("Unexpected dictionary request");
                        decoder.setDictionary(dictionary);
                    } else if (count == 0 && !decoder.finished()) throw new AssertionError("Inflater made no progress");
                }
                if (!decoder.finished() || decoded != payload.length || decoder.getRemaining() != 0 || decoder.getBytesWritten() != payload.length)
                    throw new AssertionError("Inflater did not complete bounded input");
                for (int i = 0; i < payload.length; i++)
                    if (restored[i] != payload[i]) throw new AssertionError("Inflated bytes mismatch");
                if (!raw && (encoder.getAdler() != 730658922 || decoder.getAdler() != 730658922))
                    throw new AssertionError("Native Adler stream result mismatch");
            }
        } finally {
            try { if (decoder != null) decoder.end(); }
            finally { encoder.end(); }
        }
    }

    public static int runZipRoundTrip() throws DataFormatException {
        byte[] payload = new byte[4096];
        for (int i = 0; i < payload.length; i++) payload[i] = (byte)(i * 17 + 13);
        CRC32 crc = new CRC32(); crc.update(payload);
        if (crc.getValue() != 2168770884L) throw new AssertionError("Native CRC32 mismatch");
        crc.reset(); for (byte value : payload) crc.update(value & 255);
        if (crc.getValue() != 2168770884L) throw new AssertionError("CRC32 reset/byte path mismatch");
        Adler32 adler = new Adler32(); adler.update(payload);
        if (adler.getValue() != 730658922L) throw new AssertionError("Native Adler32 mismatch");
        adler.reset(); for (byte value : payload) adler.update(value & 255);
        if (adler.getValue() != 730658922L) throw new AssertionError("Adler32 reset/byte path mismatch");
        zipRoundTrip(payload, false, null);
        zipRoundTrip(payload, true, null);
        zipRoundTrip(payload, false, Arrays.copyOf(payload, 128));
        Inflater malformed = new Inflater();
        boolean rejected = false;
        try {
            malformed.setInput(new byte[] {0, 0, 0, 0});
            try { malformed.inflate(new byte[64]); }
            catch (DataFormatException expected) { rejected = true; }
        } finally { malformed.end(); }
        if (!rejected) throw new AssertionError("Malformed compressed bytes accepted");
        return 127;
    }

    private static WeakReference<byte[]> createWeakTarget(ReferenceQueue<byte[]> queue) {
        // The target is allocated only in this helper. Its strong local is no
        // longer on the caller's stack when the collection attempts begin.
        byte[] target = new byte[65536];
        target[0] = 91;
        return new WeakReference<>(target, queue);
    }

    public static int runGcProof() throws InterruptedException {
        ReferenceQueue<byte[]> queue = new ReferenceQueue<>();
        byte[] sentinel = new byte[4096];
        for (int i = 0; i < sentinel.length; i++) sentinel[i] = (byte)(i * 17 + 13);
        WeakReference<byte[]> retained = new WeakReference<>(sentinel, queue);
        WeakReference<byte[]> target = createWeakTarget(queue);
        long deadline = System.nanoTime() + GC_TIMEOUT_MILLIS * 1000000L;
        for (int attempt = 0; attempt < 12 && System.nanoTime() < deadline; attempt++) {
            byte[][] pressure = new byte[16][];
            for (int i = 0; i < pressure.length; i++) {
                pressure[i] = new byte[65536];
                pressure[i][0] = (byte)i;
            }
            System.gc();
            Reference<? extends byte[]> dequeued = queue.remove(25);
            if (retained.get() != sentinel) throw new AssertionError("Strong sentinel was collected");
            for (int i = 0; i < sentinel.length; i++)
                if (sentinel[i] != (byte)(i * 17 + 13)) throw new AssertionError("Strong sentinel changed");
            Reference.reachabilityFence(sentinel);
            Reference.reachabilityFence(pressure);
            if (dequeued != null) {
                if (dequeued != target || target.get() != null)
                    throw new AssertionError("Collection queue did not prove target reclamation");
                return 7; // same reference dequeued + referent null + strong sentinel intact
            }
        }
        Reference.reachabilityFence(sentinel);
        throw new AssertionError("Collection was not observed within the bounded probe");
    }

    private static void boundedMonitorWait(Object monitor, long deadline) throws InterruptedException {
        long remaining = deadline - System.nanoTime();
        if (remaining <= 0) throw new AssertionError("Synchronization deadline elapsed");
        monitor.wait(Math.max(1, Math.min(100, remaining / 1000000L)));
    }

    public static long runSynchronizationStress() throws InterruptedException {
        final Object monitor = new Object();
        final boolean[] state = new boolean[2]; // started, cancelled
        final int[] progress = new int[2]; // next turn, completed workers
        final long[] total = new long[1];
        final Throwable[] failure = new Throwable[1];
        final long deadline = System.nanoTime() + STRESS_TIMEOUT_MILLIS * 1000000L;
        Thread[] workers = new Thread[STRESS_WORKERS];
        try {
            for (int worker = 0; worker < STRESS_WORKERS; worker++) {
                final int id = worker;
                workers[worker] = new Thread(() -> {
                    try {
                        for (int iteration = 0; iteration < STRESS_ROUNDS; iteration++) {
                            synchronized (monitor) {
                                while (!state[1] && (!state[0] || progress[0] != iteration * STRESS_WORKERS + id))
                                    boundedMonitorWait(monitor, deadline);
                                if (state[1]) return;
                                if (System.nanoTime() >= deadline) throw new AssertionError("Stress callback deadline elapsed");
                            }
                            // Keep the same turn until this callback returns, but
                            // release the monitor so timeout cleanup can cancel
                            // and interrupt a worker blocked inside JNI.
                            byte[] payload = {(byte)id, (byte)iteration, 85, (byte)170};
                            long value = 0x102030400L + iteration;
                            long expected = (value ^ ((long)(id + 1) << 20) ^ iteration) + id + iteration + 255;
                            long actual = nativeStressRoundTrip(id, iteration, value, payload);
                            if (actual != expected || !Arrays.equals(payload,
                                    new byte[] {(byte)id, (byte)iteration, 85, (byte)170}))
                                throw new AssertionError("Stress JNI callback mismatch");
                            synchronized (monitor) {
                                if (state[1]) return;
                                total[0] += actual;
                                ++progress[0];
                                monitor.notifyAll();
                            }
                        }
                    } catch (Throwable error) {
                        synchronized (monitor) {
                            if (!state[1] && failure[0] == null) failure[0] = error;
                            state[1] = true;
                            monitor.notifyAll();
                        }
                    } finally {
                        synchronized (monitor) { ++progress[1]; monitor.notifyAll(); }
                    }
                }, "ps4-java-stress-" + worker);
                // Failure cleanup has bounded joins; daemon workers can never
                // keep DestroyJavaVM waiting for a failed Java test forever.
                workers[worker].setDaemon(true);
                workers[worker].start();
            }
            synchronized (monitor) {
                state[0] = true;
                monitor.notifyAll();
                while (progress[1] != STRESS_WORKERS && failure[0] == null)
                    boundedMonitorWait(monitor, deadline);
                if (failure[0] != null) throw new AssertionError("Stress worker failed", failure[0]);
                if (progress[0] != STRESS_WORKERS * STRESS_ROUNDS || total[0] != 1108823318528L)
                    throw new AssertionError("Synchronization result mismatch");
                return total[0];
            }
        } finally {
            synchronized (monitor) { state[1] = true; monitor.notifyAll(); }
            for (Thread worker : workers) if (worker != null && worker.isAlive()) worker.interrupt();
            long cleanupDeadline = System.nanoTime() + 1000000000L;
            boolean survivor = false;
            for (Thread worker : workers) {
                if (worker == null) continue;
                long remaining = cleanupDeadline - System.nanoTime();
                if (remaining > 0) worker.join(Math.max(1, remaining / 1000000L));
                if (worker.isAlive()) survivor = true;
            }
            if (survivor) throw new AssertionError("Stress worker cleanup exceeded its deadline");
        }
    }
}
