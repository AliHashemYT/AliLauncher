import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;
import java.util.zip.Deflater;
import java.util.zip.Inflater;

/** Java 17 compatibility gate. No Minecraft classes or account credentials required. */
public final class RuntimeProbe {
    private static native long nativeRoundTrip(ByteBuffer data, long seed);
    private static native long nativeClock();
    private static final Map<String, String> results = new LinkedHashMap<>();
    @FunctionalInterface private interface Check { void run() throws Exception; }
    private static void check(String name, Check check) {
        try { check.run(); results.put(name, "passed"); }
        catch (Throwable failure) { results.put(name, "failed:" + failure.getClass().getSimpleName()); }
    }
    private static void require(boolean value) { if (!value) throw new AssertionError(); }
    private static String quote(String value) {
        return "\"" + value.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n").replace("\r", "\\r") + "\"";
    }
    public static void main(String[] args) throws Exception {
        String library = args.length == 2 && args[0].equals("--jni") ? args[1] : null;
        if (args.length != 0 && library == null) throw new IllegalArgumentException("Usage: RuntimeProbe [--jni absolute-library-path]");
        check("java17-language", () -> {
            record Sample(int value) {}
            require(new Sample(17).value() == 17 && Runtime.version().feature() >= 17);
        });
        check("threads-synchronization", () -> {
            AtomicLong counter = new AtomicLong();
            CountDownLatch done = new CountDownLatch(4);
            List<Thread> threads = new ArrayList<>();
            for (int i = 0; i < 4; ++i) {
                Thread t = new Thread(() -> { try { for (int n = 0; n < 10000; ++n) counter.incrementAndGet(); } finally { done.countDown(); } });
                t.setDaemon(true); threads.add(t); t.start();
            }
            require(done.await(10, TimeUnit.SECONDS));
            for (Thread t : threads) t.join(1000);
            require(counter.get() == 40000);
        });
        check("heap-gc", () -> {
            List<byte[]> allocations = new ArrayList<>();
            for (int i = 0; i < 32; ++i) { byte[] block = new byte[1024 * 1024]; block[0] = (byte)i; allocations.add(block); }
            for (int i = 0; i < 32; ++i) require(allocations.get(i)[0] == (byte)i);
            allocations.clear(); System.gc();
            require(new byte[1024 * 1024].length == 1024 * 1024);
        });
        check("monotonic-clock", () -> { long before = System.nanoTime(); Thread.sleep(20); require(System.nanoTime() > before); });
        check("filesystem", () -> {
            Path directory = Files.createTempDirectory("ps4java-probe-");
            Path file = directory.resolve("roundtrip.bin");
            try { byte[] bytes = {0, 17, 127, -1}; Files.write(file, bytes); require(java.util.Arrays.equals(bytes, Files.readAllBytes(file))); }
            finally { Files.deleteIfExists(file); Files.deleteIfExists(directory); }
        });
        check("loopback-sockets", () -> {
            try (ServerSocket server = new ServerSocket(0, 1, InetAddress.getLoopbackAddress())) {
                server.setSoTimeout(3000);
                Thread echo = new Thread(() -> {
                    try (Socket peer = server.accept()) { peer.setSoTimeout(3000); int value = peer.getInputStream().read(); peer.getOutputStream().write(value); }
                    catch (IOException ignored) { }
                });
                echo.setDaemon(true); echo.start();
                try (Socket client = new Socket()) {
                    client.connect(server.getLocalSocketAddress(), 3000); client.setSoTimeout(3000);
                    client.getOutputStream().write(0x5a); require(client.getInputStream().read() == 0x5a);
                }
                echo.join(4000); require(!echo.isAlive());
            }
        });
        check("zip-native", () -> {
            byte[] source = "PS4 Java compatibility probe".getBytes(java.nio.charset.StandardCharsets.UTF_8);
            Deflater deflater = new Deflater(); Inflater inflater = new Inflater();
            try {
                byte[] packed = new byte[256], unpacked = new byte[256];
                deflater.setInput(source); deflater.finish(); int packedLength = deflater.deflate(packed);
                inflater.setInput(packed, 0, packedLength); int length = inflater.inflate(unpacked);
                require(length == source.length && inflater.finished());
                require(java.util.Arrays.equals(source, java.util.Arrays.copyOf(unpacked, length)));
            } finally { deflater.end(); inflater.end(); }
        });
        check("exceptions", () -> { try { throw new IllegalStateException(); } catch (IllegalStateException expected) { require(expected.getStackTrace().length > 0); } });
        if (library != null) check("jni-direct-buffer", () -> {
            System.load(library);
            ByteBuffer direct = ByteBuffer.allocateDirect(256);
            long expected = 17;
            for (int i = 0; i < direct.capacity(); ++i) { direct.put(i, (byte)i); expected += i; }
            require(nativeRoundTrip(direct, 17) == expected);
            require((direct.get(0) & 255) == 255);
            long before = nativeClock(); Thread.sleep(20); require(nativeClock() > before);
        }); else results.put("jni-direct-buffer", "unavailable:no-library-supplied");
        StringBuilder json = new StringBuilder("{\"schema\":1,\"target\":\"" + System.getProperty("os.name").replace("\"", "") + "\",\"java\":" + quote(System.getProperty("java.version")) + ",\"probes\":{");
        boolean first = true;
        for (var entry : results.entrySet()) { if (!first) json.append(','); first = false; json.append(quote(entry.getKey())).append(':').append(quote(entry.getValue())); }
        System.out.println(json.append("}}"));
        if (results.values().stream().anyMatch(v -> v.startsWith("failed:"))) System.exit(1);
    }
}
