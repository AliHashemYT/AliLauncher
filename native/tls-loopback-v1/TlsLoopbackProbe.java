import java.io.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.nio.channels.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.security.cert.*;
import java.security.spec.PKCS8EncodedKeySpec;
import java.util.Arrays;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import javax.net.ssl.*;

/** Private loopback fixture: its deliberately public test identity is never a live trust policy. */
public final class TlsLoopbackProbe {
    private static final String HOST = "ps4java-tls.test";
    private static final byte[] REQUEST = "GET /probe HTTP/1.1\r\nHost: ps4java-tls.test\r\nConnection: close\r\n\r\n".getBytes(StandardCharsets.US_ASCII);
    private static final byte[] RESPONSE = "HTTP/1.1 200 OK\r\nContent-Length: 12\r\nConnection: close\r\n\r\nPS4 JAVA TLS".getBytes(StandardCharsets.US_ASCII);
    private static int checks, mask;
    private static native void checkpoint(int phase);
    private static void check(boolean value) {
        if (!value) throw new IllegalStateException("TLS fixture assertion");
        ++checks;
    }
    private static void mark(int phase, boolean emit) { if (emit) checkpoint(phase); }
    public static int checks() { return checks; }
    public static int mask() { return mask; }
    public static int run() throws Exception {
        return exercise(SecureRandom.getInstance("NativePRNGNonBlocking", "SUN"), true);
    }
    static int hostReference() throws Exception {
        return exercise(SecureRandom.getInstance("DRBG", "SUN"), false);
    }
    private static byte[] resource(String name) throws Exception {
        try (InputStream in = TlsLoopbackProbe.class.getResourceAsStream("/tls-test/" + name)) {
            if (in == null) throw new FileNotFoundException("TLS public test resource");
            byte[] bytes = in.readNBytes(8193);
            if (bytes.length == 0 || bytes.length > 8192 || in.read() != -1)
                throw new IOException("TLS fixture resource bound");
            return bytes;
        }
    }
    private static final class Fixtures {
        final X509Certificate root, unrelated, valid, expired;
        final PrivateKey key;
        Fixtures() throws Exception {
            CertificateFactory factory = CertificateFactory.getInstance("X.509");
            root = certificate(factory, "test-root.der");
            unrelated = certificate(factory, "unrelated-test-root.der");
            valid = certificate(factory, "test-server.der");
            expired = certificate(factory, "expired-test-server.der");
            byte[] encoded = resource("PUBLIC-TEST-SERVER-KEY.pk8");
            try { key = KeyFactory.getInstance("EC", "SunEC").generatePrivate(new PKCS8EncodedKeySpec(encoded)); }
            finally { Arrays.fill(encoded, (byte)0); }
        }
        private X509Certificate certificate(CertificateFactory factory, String name) throws Exception {
            return (X509Certificate)factory.generateCertificate(new ByteArrayInputStream(resource(name)));
        }
        SSLContext context(boolean server, boolean wrongTrust, boolean oldCertificate, SecureRandom random) throws Exception {
            KeyStore trust = KeyStore.getInstance("JKS", "SUN"); trust.load(null, null);
            trust.setCertificateEntry("public-test-root", wrongTrust ? unrelated : root);
            TrustManagerFactory tm = TrustManagerFactory.getInstance("PKIX", "SunJSSE"); tm.init(trust);
            KeyManager[] keys = null;
            if (server) {
                // Only selects the deliberately public server fixture. Trust
                // verification remains the standard PKIX TrustManager above.
                X509Certificate[] chain = new X509Certificate[] {oldCertificate ? expired : valid, root};
                keys = new KeyManager[] {new X509ExtendedKeyManager() {
                    private String alias(String type) { return "EC".equals(type) ? "public-test-server" : null; }
                    public String[] getClientAliases(String type, java.security.Principal[] issuers) { return null; }
                    public String chooseClientAlias(String[] types, java.security.Principal[] issuers, java.net.Socket socket) { return null; }
                    public String[] getServerAliases(String type, java.security.Principal[] issuers) { return alias(type) == null ? null : new String[] {alias(type)}; }
                    public String chooseServerAlias(String type, java.security.Principal[] issuers, java.net.Socket socket) { return alias(type); }
                    public String chooseEngineServerAlias(String type, java.security.Principal[] issuers, SSLEngine engine) { return alias(type); }
                    public X509Certificate[] getCertificateChain(String alias) { return "public-test-server".equals(alias) ? chain.clone() : null; }
                    public PrivateKey getPrivateKey(String alias) { return "public-test-server".equals(alias) ? key : null; }
                }};
            }
            SSLContext context = SSLContext.getInstance("TLSv1.3", "SunJSSE");
            context.init(keys, tm.getTrustManagers(), random); return context;
        }
    }
    private static SocketChannel connect(InetSocketAddress address) throws IOException {
        SocketChannel channel = SocketChannel.open(); boolean success = false;
        try (Selector selector = Selector.open()) {
            channel.configureBlocking(false); channel.connect(address);
            channel.register(selector, SelectionKey.OP_CONNECT);
            long deadline = System.nanoTime() + 3000000000L;
            while (!channel.finishConnect()) {
                if (System.nanoTime() >= deadline) throw new SocketTimeoutException("Loopback connect deadline");
                selector.select(100); selector.selectedKeys().clear();
            }
            success = true; return channel;
        } finally { if (!success) channel.close(); }
    }
    private static final class ResponseBoundException extends IOException {}
    private static byte[] readToClosure(Ps4TlsChannel channel, int limit) throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream(); ByteBuffer buffer = ByteBuffer.allocate(256);
        for (;;) {
            buffer.clear(); int count = channel.read(buffer);
            if (count < 0) return bytes.toByteArray();
            if (count == 0) throw new IOException("TLS read no progress");
            if (bytes.size() + count > limit) throw new ResponseBoundException();
            bytes.write(buffer.array(), 0, count);
        }
    }
    private static final class Peer implements Runnable {
        final ServerSocketChannel listener;
        final SSLContext context;
        final int mode;
        final CountDownLatch stop = new CountDownLatch(1);
        volatile Throwable failure;
        volatile boolean accepted, requestAccepted, closed, cleanPeerClosure;
        Peer(ServerSocketChannel listener, SSLContext context, int mode) { this.listener = listener; this.context = context; this.mode = mode; }
        public void run() {
            SocketChannel socket = null;
            try (Selector selector = Selector.open()) {
                listener.register(selector, SelectionKey.OP_ACCEPT);
                long deadline = System.nanoTime() + 10000000000L;
                while ((socket = listener.accept()) == null) {
                    if (System.nanoTime() >= deadline || Thread.currentThread().isInterrupted()) throw new SocketTimeoutException("TLS accept deadline");
                    selector.select(100); selector.selectedKeys().clear();
                }
                accepted = true;
                if (mode == 4) { if (!stop.await(10, TimeUnit.SECONDS)) throw new SocketTimeoutException("TLS stalled peer deadline"); return; }
                try (Ps4TlsChannel tls = Ps4TlsChannel.server(context, socket, 10000)) {
                    tls.handshake(); ByteBuffer request = ByteBuffer.allocate(REQUEST.length);
                    while (request.hasRemaining()) if (tls.read(request) < 1) throw new EOFException("TLS request incomplete");
                    if (!Arrays.equals(request.array(), REQUEST)) throw new IOException("TLS request differs");
                    requestAccepted = true;
                    tls.write(ByteBuffer.wrap(mode == 6 ? new byte[2048] : RESPONSE));
                    if (mode == 5) return; // Deliberate raw close without close_notify for truncation rejection.
                    tls.closeOutbound();
                    ByteBuffer extra = ByteBuffer.allocate(1);
                    if (tls.read(extra) != -1) throw new IOException("TLS unexpected request suffix");
                    cleanPeerClosure = tls.peerClosedCleanly();
                }
            } catch (Throwable problem) { failure = problem; }
            finally {
                try { if (socket != null) socket.close(); } catch (IOException close) { if (failure == null) failure = close; }
                try { listener.close(); } catch (IOException close) { if (failure == null) failure = close; }
                closed = !listener.isOpen() && (socket == null || !socket.isOpen());
            }
        }
    }
    private static boolean certificateFailure(Throwable problem) {
        if (!(problem instanceof SSLHandshakeException)) return false;
        for (int i = 0; problem != null && i < 16; ++i, problem = problem.getCause())
            if (problem instanceof CertificateException || problem instanceof CertPathValidatorException || problem instanceof CertPathBuilderException) return true;
        return false;
    }
    private static void scenario(int mode, Fixtures fixtures, SecureRandom random) throws Exception {
        SSLContext clientContext = fixtures.context(false, mode == 2, false, random);
        SSLContext serverContext = fixtures.context(true, false, mode == 3, random);
        check("SunJSSE".equals(clientContext.getProvider().getName()));
        check("SunJSSE".equals(serverContext.getProvider().getName()));
        ServerSocketChannel listener = ServerSocketChannel.open(); listener.configureBlocking(false);
        listener.bind(new InetSocketAddress(InetAddress.getByAddress(new byte[] {127,0,0,1}), 0));
        Peer peer = new Peer(listener, serverContext, mode); Thread worker = new Thread(peer, "ps4java-tls-loopback"); worker.start();
        Ps4TlsChannel tls = null; SocketChannel socket = null; Throwable clientFailure = null; byte[] response = null;
        boolean verified = false, clean = false; long encryptedRead = 0, encryptedWritten = 0;
        try {
            socket = connect((InetSocketAddress)listener.getLocalAddress());
            tls = Ps4TlsChannel.client(clientContext, mode == 1 ? "wrong.ps4java-tls.test" : HOST, socket, mode == 4 ? 300 : 10000);
            tls.handshake();
            check("TLSv1.3".equals(tls.session().getProtocol()));
            check("TLS_AES_128_GCM_SHA256".equals(tls.session().getCipherSuite()));
            java.security.cert.Certificate[] chain = tls.session().getPeerCertificates();
            check(chain.length == 2 && Arrays.equals(chain[0].getEncoded(), fixtures.valid.getEncoded()));
            verified = true; tls.write(ByteBuffer.wrap(REQUEST));
            response = readToClosure(tls, mode == 6 ? 128 : 4096);
            clean = tls.peerClosedCleanly(); tls.closeOutbound();
        } catch (Exception problem) { clientFailure = problem; }
        finally {
            peer.stop.countDown();
            if (tls != null) {
                encryptedRead = tls.encryptedRead; encryptedWritten = tls.encryptedWritten;
                try { tls.close(); } catch (IOException close) { if (clientFailure == null) clientFailure = close; }
            }
            if (socket != null) socket.close();
            worker.join(2500);
            if (worker.isAlive()) { worker.interrupt(); listener.close(); worker.join(2500); }
        }
        check(!worker.isAlive() && peer.accepted && peer.closed && !listener.isOpen() && socket != null && !socket.isOpen());
        if (mode == 0) {
            check(clientFailure == null && peer.failure == null);
            check(verified && peer.requestAccepted);
            check(Arrays.equals(response, RESPONSE));
            check(clean && peer.cleanPeerClosure);
            check(encryptedRead > RESPONSE.length && encryptedWritten > REQUEST.length);
        } else if (mode >= 1 && mode <= 3) {
            check(certificateFailure(clientFailure));
            check(!verified && !peer.requestAccepted);
            check(peer.failure == null || peer.failure instanceof IOException);
        } else if (mode == 4) {
            check(clientFailure instanceof SocketTimeoutException);
            check(!verified && !peer.requestAccepted && peer.failure == null);
        } else if (mode == 5) {
            check(clientFailure instanceof Ps4TlsChannel.TruncatedTlsException);
            check(verified && peer.requestAccepted && peer.failure == null);
        } else {
            check(clientFailure instanceof ResponseBoundException);
            check(verified && peer.requestAccepted);
            check(peer.failure == null || peer.failure instanceof IOException);
        }
    }
    private static int exercise(SecureRandom random, boolean emit) throws Exception {
        checks = 0; mask = 0;
        check("SUN".equals(random.getProvider().getName()));
        check((emit ? "NativePRNGNonBlocking" : "DRBG").equals(random.getAlgorithm()));
        mark(1, emit); Fixtures fixtures = new Fixtures();
        for (int mode = 0; mode < 7; ++mode) {
            mark(2 + mode * 2, emit);
            try { scenario(mode, fixtures, random); }
            catch (Exception failure) { throw new IllegalStateException("TLS fixture scenario " + mode, failure); }
            mask |= 1 << mode; mark(3 + mode * 2, emit);
        }
        return mask;
    }
}
