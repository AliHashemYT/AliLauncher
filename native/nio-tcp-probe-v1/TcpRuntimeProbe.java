import java.io.IOException;
import java.net.ConnectException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.StandardProtocolFamily;
import java.nio.ByteBuffer;
import java.nio.channels.ClosedChannelException;
import java.nio.channels.SelectionKey;
import java.nio.channels.Selector;
import java.nio.channels.ServerSocketChannel;
import java.nio.channels.SocketChannel;
import java.nio.channels.spi.SelectorProvider;
import java.util.Arrays;

/** Local IPv4 only. No DNS, external connection, account or physical input. */
public final class TcpRuntimeProbe {
    private static int checks;
    private static void check(boolean ok) {
        if (!ok) throw new IllegalStateException("tcp check " + checks);
        checks++;
    }
    private static long deadline() { return System.nanoTime() + 3_000_000_000L; }
    private static void bounded(long limit) throws IOException {
        if (System.nanoTime() - limit >= 0) throw new IOException("local TCP deadline");
    }
    private static void transfer(SocketChannel from, SocketChannel to, Selector selector, byte[] bytes, boolean vector) throws IOException {
        ByteBuffer write = ByteBuffer.wrap(bytes);
        ByteBuffer read = ByteBuffer.allocate(bytes.length);
        long limit = deadline();
        while (write.hasRemaining() || read.hasRemaining()) {
            bounded(limit);
            if (write.hasRemaining()) from.write(write);
            if (read.hasRemaining() && to.read(read) < 0) throw new IOException("early EOF");
            if (read.hasRemaining()) { selector.select(10); selector.selectedKeys().clear(); }
        }
        check(Arrays.equals(bytes, read.array()));
        if (vector) {
            ByteBuffer[] output = {ByteBuffer.wrap(new byte[]{1, 2, 3}), ByteBuffer.wrap(bytes)};
            ByteBuffer[] input = {ByteBuffer.allocate(2), ByteBuffer.allocate(bytes.length + 1)};
            limit = deadline();
            while (output[1].hasRemaining() || input[1].hasRemaining()) {
                bounded(limit);
                if (output[1].hasRemaining()) from.write(output);
                if (input[1].hasRemaining() && to.read(input) < 0) throw new IOException("early vector EOF");
                if (input[1].hasRemaining()) { selector.select(10); selector.selectedKeys().clear(); }
            }
            byte[] joined = new byte[bytes.length + 3];
            System.arraycopy(input[0].array(), 0, joined, 0, 2);
            System.arraycopy(input[1].array(), 0, joined, 2, bytes.length + 1);
            check(joined[0] == 1 && joined[1] == 2 && joined[2] == 3
                  && Arrays.equals(bytes, Arrays.copyOfRange(joined, 3, joined.length)));
        }
    }
    public static int run() throws Exception {
        checks = 0;
        boolean target = Boolean.parseBoolean(System.getProperty("ps4java.tcp.requireKqueue", "true"));
        check(!target || SelectorProvider.provider().getClass().getName().equals("sun.nio.ch.KQueueSelectorProvider"));
        InetAddress loopback = InetAddress.getByAddress(new byte[]{127, 0, 0, 1});
        check(loopback.getHostAddress().equals("127.0.0.1"));
        byte[] bytes = new byte[4099];
        for (int i = 0; i < bytes.length; i++) bytes[i] = (byte)(i * 31 + 7);
        for (int cycle = 0; cycle < 2; cycle++) {
            SocketChannel accepted = null;
            try (Selector selector = Selector.open();
                 ServerSocketChannel server = ServerSocketChannel.open(StandardProtocolFamily.INET);
                 SocketChannel client = SocketChannel.open(StandardProtocolFamily.INET)) {
                server.configureBlocking(false);
                client.configureBlocking(false);
                check(!server.isBlocking() && !client.isBlocking());
                server.bind(new InetSocketAddress(loopback, 0), 4);
                InetSocketAddress address = (InetSocketAddress)server.getLocalAddress();
                check(address.getAddress().equals(loopback) && address.getPort() > 0);
                SelectionKey serverKey = server.register(selector, SelectionKey.OP_ACCEPT);
                boolean connected = client.connect(address);
                SelectionKey clientKey = client.register(selector, connected ? SelectionKey.OP_READ : SelectionKey.OP_CONNECT);
                long limit = deadline();
                while (!connected || accepted == null) {
                    bounded(limit);
                    if (!connected) connected = client.finishConnect();
                    if (accepted == null) accepted = server.accept();
                    if (!connected || accepted == null) { selector.select(10); selector.selectedKeys().clear(); }
                }
                check(client.isConnected() && !client.isConnectionPending() && accepted.isConnected());
                accepted.configureBlocking(false);
                SelectionKey acceptedKey = accepted.register(selector, SelectionKey.OP_READ);
                clientKey.interestOps(SelectionKey.OP_READ);
                check(((InetSocketAddress)client.getRemoteAddress()).equals(address));
                check(((InetSocketAddress)accepted.getLocalAddress()).equals(address));
                check(((InetSocketAddress)accepted.getRemoteAddress()).equals(client.getLocalAddress()));
                transfer(client, accepted, selector, bytes, true);
                transfer(accepted, client, selector, bytes, false);
                check(accepted.read(ByteBuffer.allocate(1)) == 0);
                client.shutdownOutput();
                check(!client.isOpen() || client.isConnected());
                ByteBuffer eof = ByteBuffer.allocate(1);
                int result;
                limit = deadline();
                do {
                    bounded(limit);
                    result = accepted.read(eof);
                    if (result == 0) { selector.select(10); selector.selectedKeys().clear(); }
                } while (result == 0);
                check(result == -1);
                clientKey.cancel();
                acceptedKey.cancel();
                serverKey.cancel();
                selector.selectNow();
                check(selector.keys().isEmpty());
                accepted.close();
                check(!accepted.isOpen());
                boolean closed = false;
                try { accepted.read(ByteBuffer.allocate(1)); }
                catch (ClosedChannelException expected) { closed = true; }
                check(closed);
            } finally {
                if (accepted != null) accepted.close();
            }
        }
        return checks;
    }
    public static void main(String[] args) throws Exception {
        int result = run();
        if (result != 32) throw new IllegalStateException("wrong check count " + result);
        System.out.println("TCP_JAVA_PASS checks=" + result);
    }
}

