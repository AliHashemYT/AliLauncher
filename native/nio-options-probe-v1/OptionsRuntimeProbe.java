import java.net.StandardProtocolFamily;
import java.net.StandardSocketOptions;
import java.nio.channels.ClosedChannelException;
import java.nio.channels.ServerSocketChannel;
import java.nio.channels.SocketChannel;
import java.nio.channels.spi.SelectorProvider;
import java.util.Set;
import java.net.SocketOption;

/** Unconnected IPv4 sockets only; no external connection, DNS or physical input. */
public final class OptionsRuntimeProbe {
    private static int checks;
    private static void check(boolean condition) {
        if (!condition) throw new IllegalStateException("options check " + checks);
        checks++;
    }
    public static int run() throws Exception {
        checks = 0;
        boolean target = Boolean.parseBoolean(System.getProperty("ps4java.options.requireKqueue", "true"));
        check(!target || SelectorProvider.provider().getClass().getName().equals("sun.nio.ch.KQueueSelectorProvider"));
        for (int cycle = 0; cycle < 2; cycle++) {
            SocketChannel client = SocketChannel.open(StandardProtocolFamily.INET);
            ServerSocketChannel server = null;
            try (SocketChannel ownedClient = client) {
                server = ServerSocketChannel.open(StandardProtocolFamily.INET);
                try (ServerSocketChannel ownedServer = server) {
                    Set<SocketOption<?>> supported = client.supportedOptions();
                    check(supported.containsAll(Set.of(StandardSocketOptions.TCP_NODELAY,
                        StandardSocketOptions.SO_KEEPALIVE, StandardSocketOptions.SO_REUSEADDR,
                        StandardSocketOptions.SO_SNDBUF, StandardSocketOptions.SO_RCVBUF,
                        StandardSocketOptions.SO_LINGER)));
                    client.setOption(StandardSocketOptions.TCP_NODELAY, true);
                    check(client.getOption(StandardSocketOptions.TCP_NODELAY));
                    client.setOption(StandardSocketOptions.TCP_NODELAY, false);
                    check(!client.getOption(StandardSocketOptions.TCP_NODELAY));
                    client.setOption(StandardSocketOptions.SO_KEEPALIVE, true);
                    check(client.getOption(StandardSocketOptions.SO_KEEPALIVE));
                    client.setOption(StandardSocketOptions.SO_KEEPALIVE, false);
                    check(!client.getOption(StandardSocketOptions.SO_KEEPALIVE));
                    client.setOption(StandardSocketOptions.SO_REUSEADDR, true);
                    check(client.getOption(StandardSocketOptions.SO_REUSEADDR));
                    client.setOption(StandardSocketOptions.SO_SNDBUF, 16384);
                    int send = client.getOption(StandardSocketOptions.SO_SNDBUF);
                    check(send > 0 && send <= 65536);
                    client.setOption(StandardSocketOptions.SO_RCVBUF, 16384);
                    int receive = client.getOption(StandardSocketOptions.SO_RCVBUF);
                    check(receive >= 1024 && receive <= 65536);
                    client.setOption(StandardSocketOptions.SO_LINGER, 0);
                    check(client.getOption(StandardSocketOptions.SO_LINGER) == 0);
                    client.setOption(StandardSocketOptions.SO_LINGER, 2);
                    check(client.getOption(StandardSocketOptions.SO_LINGER) == 2);
                    client.setOption(StandardSocketOptions.SO_LINGER, -1);
                    check(client.getOption(StandardSocketOptions.SO_LINGER) == -1);
                    boolean rejected = false;
                    try { client.setOption(StandardSocketOptions.SO_SNDBUF, -1); }
                    catch (IllegalArgumentException expected) { rejected = true; }
                    check(rejected);
                    rejected = false;
                    try { client.getOption(null); }
                    catch (NullPointerException expected) { rejected = true; }
                    check(rejected);
                    rejected = false;
                    try { client.getOption(StandardSocketOptions.SO_BROADCAST); }
                    catch (UnsupportedOperationException expected) { rejected = true; }
                    check(rejected);
                    server.setOption(StandardSocketOptions.SO_REUSEADDR, true);
                    check(server.getOption(StandardSocketOptions.SO_REUSEADDR));
                    server.setOption(StandardSocketOptions.SO_RCVBUF, 16384);
                    receive = server.getOption(StandardSocketOptions.SO_RCVBUF);
                    check(receive >= 1024 && receive <= 65536);
                    check(client.isOpen() && !client.isConnected() && server.isOpen()
                          && server.getLocalAddress() == null);
                }
            } finally {
                if (server != null) server.close();
            }
            check(!client.isOpen());
            check(server != null && !server.isOpen());
            boolean rejected = false;
            try { client.getOption(StandardSocketOptions.TCP_NODELAY); }
            catch (ClosedChannelException expected) { rejected = true; }
            check(rejected);
        }
        return checks;
    }
    public static void main(String[] args) throws Exception {
        int result = run();
        if (result != 41) throw new IllegalStateException("wrong check count " + result);
        System.out.println("OPTIONS_JAVA_PASS checks=" + result);
    }
}
