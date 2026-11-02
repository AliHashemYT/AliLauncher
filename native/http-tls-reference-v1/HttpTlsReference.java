import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.nio.channels.*;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.Arrays;
import javax.net.ssl.*;

/** Host-only actual TLS exchange; reuses only the deliberately public test identity setup. */
public final class HttpTlsReference {
    private static int checks, mask;
    private static void check(boolean value) { if (!value) throw new AssertionError("HTTP TLS reference"); ++checks; }
    private static final byte[] BODY = "PS4 JAVA TLS".getBytes(StandardCharsets.US_ASCII);
    private static SSLContext context(boolean server) throws Exception {
        // Host test harness only: fixture setup stays unchanged and is not a launcher API.
        Class<?> type = Class.forName("TlsLoopbackProbe$Fixtures");
        Constructor<?> constructor = type.getDeclaredConstructor(); constructor.setAccessible(true);
        Object fixture = constructor.newInstance();
        Method context = type.getDeclaredMethod("context", boolean.class, boolean.class, boolean.class, SecureRandom.class);
        context.setAccessible(true);
        return (SSLContext)context.invoke(fixture, server, false, false, SecureRandom.getInstance("DRBG", "SUN"));
    }
    private static final class Peer implements Runnable {
        final ServerSocketChannel listener;
        final SSLContext context;
        final int mode;
        volatile Throwable failure;
        volatile boolean clean, closed;
        Peer(ServerSocketChannel listener, SSLContext context, int mode) { this.listener = listener; this.context = context; this.mode = mode; }
        public void run() {
            try (SocketChannel socket = listener.accept(); Ps4TlsChannel tls = Ps4TlsChannel.server(context, socket, 10000)) {
                tls.handshake(); ByteBuffer request = ByteBuffer.allocate(1);
                if (tls.read(request) != 1 || request.array()[0] != 42) throw new IOException("Test request");
                String prefix = "HTTP/1.1 200 OK\r\n";
                String wire = mode == 1 ? prefix + "Transfer-Encoding: chunked\r\n\r\n4;test=ignored\r\nPS4 \r\n8\r\nJAVA TLS\r\n0\r\nX-Test: ignored\r\n\r\n" :
                    mode == 2 || mode == 4 ? prefix + "\r\nPS4 JAVA TLS" :
                    mode == 3 ? prefix + "Content-Length: 20\r\n\r\nPS4 JAVA TLS" :
                    prefix + "Content-Length: 12\r\n\r\nPS4 JAVA TLS";
                tls.write(ByteBuffer.wrap(wire.getBytes(StandardCharsets.US_ASCII)));
                if (mode == 4) return; // Deliberately truncate TLS closure.
                tls.closeOutbound();
                if (tls.read(ByteBuffer.allocate(1)) != -1) throw new IOException("Test request suffix");
                clean = tls.peerClosedCleanly();
            } catch (Throwable problem) { failure = problem; }
            finally { try { listener.close(); } catch (IOException problem) { if (failure == null) failure = problem; } closed = !listener.isOpen(); }
        }
    }
    private static void scenario(int mode) throws Exception {
        SSLContext serverContext = context(true), clientContext = context(false);
        ServerSocketChannel listener = ServerSocketChannel.open();
        listener.bind(new InetSocketAddress(InetAddress.getByAddress(new byte[] {127, 0, 0, 1}), 0));
        Peer peer = new Peer(listener, serverContext, mode);
        Thread worker = new Thread(peer, "http-tls-reference"); worker.start();
        SocketChannel socket = null;
        Ps4TlsChannel tls = null;
        Ps4TlsInputStream input = null;
        ByteArrayOutputStream staging = new ByteArrayOutputStream();
        Throwable problem = null; Ps4HttpResponse response = null;
        boolean clean = false;
        try {
            socket = SocketChannel.open((InetSocketAddress)listener.getLocalAddress());
            tls = Ps4TlsChannel.client(clientContext, "ps4java-tls.test", socket, 10000);
            tls.handshake(); tls.write(ByteBuffer.wrap(new byte[] {42}));
            input = new Ps4TlsInputStream(tls);
            try { response = Ps4HttpResponse.read(input, staging, mode == 5 ? 4 : 4096); }
            catch (IOException failure) { problem = failure; }
            if (mode != 4) {
                tls.closeOutbound();
                ByteBuffer drain = ByteBuffer.allocate(256); int discarded = 0;
                while (tls.read(drain) != -1) { discarded += drain.position(); drain.clear(); if (discarded > 4096) throw new IOException("Cleanup bound"); }
                clean = tls.peerClosedCleanly();
            }
        } finally {
            if (input != null) input.close(); else if (tls != null) tls.close(); else if (socket != null) socket.close();
            worker.join(2500);
            if (worker.isAlive()) { listener.close(); worker.interrupt(); worker.join(2500); }
        }
        check(!worker.isAlive() && peer.closed && socket != null && !socket.isOpen());
        check(peer.failure == null);
        check(mode == 4 || clean && peer.clean);
        if (mode <= 2) {
            check(problem == null && response != null && response.status == 200 && response.bodyBytes == 12);
            check(Arrays.equals(staging.toByteArray(), BODY));
        } else if (mode == 3) check(problem instanceof EOFException && !(problem instanceof Ps4TlsChannel.TruncatedTlsException));
        else if (mode == 4) check(problem instanceof Ps4TlsChannel.TruncatedTlsException);
        else check(problem instanceof IOException && response == null && staging.size() <= 4);
        try { input.read(); throw new AssertionError("Closed input accepted"); } catch (IOException expected) { ++checks; }
        mask |= 1 << mode;
    }
    public static void main(String[] ignored) throws Exception {
        for (int mode = 0; mode < 6; ++mode) scenario(mode);
        check(mask == 63);
        System.out.println("HTTP_TLS_MASK " + mask + " CHECKS " + checks);
    }
}
