import java.nio.ByteBuffer;
import java.nio.channels.Pipe;
import java.nio.channels.SelectionKey;
import java.nio.channels.Selector;
import java.nio.channels.spi.SelectorProvider;
import java.util.Arrays;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/** Bounded local selector/pipe integration; no network or physical input. */
public final class SelectorRuntimeProbe {
    private static int checks;
    private static void check(boolean value) {
        if (!value) throw new IllegalStateException("selector check " + checks);
        checks++;
    }
    public static int run() throws Exception {
        checks = 0;
        boolean target = Boolean.parseBoolean(System.getProperty("ps4java.selector.requireKqueue", "true"));
        check(!target || SelectorProvider.provider().getClass().getName().equals("sun.nio.ch.KQueueSelectorProvider"));
        for (int cycle = 0; cycle < 3; cycle++) {
            Selector selector = Selector.open();
            Pipe pipe = null;
            try {
                pipe = Pipe.open();
                try (Pipe.SourceChannel source = pipe.source(); Pipe.SinkChannel sink = pipe.sink()) {
                    check(selector.isOpen() && source.isOpen() && sink.isOpen());
                    source.configureBlocking(false);
                    sink.configureBlocking(false);
                    check(!source.isBlocking() && !sink.isBlocking());
                    check(selector.selectNow() == 0);
                    SelectionKey key = source.register(selector, SelectionKey.OP_READ, "pipe");
                    check(key.isValid() && key.attachment().equals("pipe"));
                    byte[] bytes = new byte[] {0, 1, 2, 3, 127, -128, -1, 37, (byte)cycle};
                    check(sink.write(ByteBuffer.wrap(bytes)) == bytes.length);
                    check(selector.select(1000) > 0);
                    check(selector.selectedKeys().contains(key) && key.isReadable());
                    ByteBuffer read = ByteBuffer.allocate(bytes.length);
                    for (int attempts = 0; read.hasRemaining() && attempts < 16; attempts++) {
                        if (source.read(read) < 0) break;
                    }
                    check(!read.hasRemaining() && Arrays.equals(bytes, read.array()));
                    selector.selectedKeys().clear();
                    check(selector.selectNow() == 0);
                    selector.wakeup();
                    long wakeStarted = System.nanoTime();
                    check(selector.select(3000) == 0 && System.nanoTime() - wakeStarted < 1_000_000_000L);
                    key.cancel();
                    selector.selectNow();
                    check(!key.isValid() && selector.keys().isEmpty());
                }
            } finally {
                if (pipe != null) {
                    pipe.source().close();
                    pipe.sink().close();
                }
                selector.close();
            }
            check(!selector.isOpen() && pipe != null && !pipe.source().isOpen() && !pipe.sink().isOpen());
            selector.close();
        }
        Selector selector = Selector.open();
        AtomicReference<Throwable> error = new AtomicReference<>();
        CountDownLatch entering = new CountDownLatch(1);
        Thread worker = new Thread(() -> {
            try {
                entering.countDown();
                if (selector.select(3000) != 0) throw new IllegalStateException("unexpected wakeup event");
            } catch (Throwable failure) { error.set(failure); }
        }, "ps4-selector-wakeup");
        worker.setDaemon(true);
        try {
            worker.start();
            check(entering.await(1, TimeUnit.SECONDS));
            selector.wakeup();
            selector.wakeup();
            worker.join(1000);
            check(!worker.isAlive() && error.get() == null);
        } finally {
            selector.wakeup();
            selector.close();
            worker.join(1500);
        }
        check(!selector.isOpen() && !worker.isAlive());
        return checks;
    }
    public static void main(String[] args) throws Exception {
        int result = run();
        if (result != 40) throw new IllegalStateException("wrong check count " + result);
        System.out.println("SELECTOR_JAVA_PASS checks=" + result);
    }
}
