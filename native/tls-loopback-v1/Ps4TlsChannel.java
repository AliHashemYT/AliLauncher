import java.io.EOFException;
import java.io.IOException;
import java.net.SocketTimeoutException;
import java.nio.ByteBuffer;
import java.nio.channels.SelectionKey;
import java.nio.channels.Selector;
import java.nio.channels.SocketChannel;
import java.util.Collections;
import javax.net.ssl.*;

/** Bounded SSLEngine transport. Caller supplies an explicitly trusted SSLContext. */
public final class Ps4TlsChannel implements AutoCloseable {
    static final int BUFFER_LIMIT = 65536;
    private static final ByteBuffer EMPTY = ByteBuffer.allocate(0);
    private final SocketChannel socket;
    private final SSLEngine engine;
    private final Selector selector;
    private final SelectionKey key;
    private final long deadline;
    private final ByteBuffer incoming = ByteBuffer.allocate(BUFFER_LIMIT);
    private final ByteBuffer outgoing = ByteBuffer.allocate(BUFFER_LIMIT);
    private final ByteBuffer decoded = ByteBuffer.allocate(BUFFER_LIMIT);
    private boolean handshaken, peerClosed, closed;
    long encryptedRead, encryptedWritten;

    public static final class TruncatedTlsException extends EOFException {
        TruncatedTlsException() { super("TLS peer closed without close_notify"); }
    }
    public static Ps4TlsChannel client(SSLContext context, String peerName,
                                      SocketChannel socket, int timeoutMillis) throws IOException {
        SSLEngine engine = context.createSSLEngine(peerName, 443);
        engine.setUseClientMode(true);
        SSLParameters parameters = engine.getSSLParameters();
        parameters.setEndpointIdentificationAlgorithm("HTTPS");
        parameters.setServerNames(Collections.singletonList(new SNIHostName(peerName)));
        engine.setSSLParameters(parameters);
        return new Ps4TlsChannel(socket, engine, timeoutMillis);
    }
    static Ps4TlsChannel server(SSLContext context, SocketChannel socket,
                                int timeoutMillis) throws IOException {
        SSLEngine engine = context.createSSLEngine();
        engine.setUseClientMode(false);
        engine.setNeedClientAuth(false);
        return new Ps4TlsChannel(socket, engine, timeoutMillis);
    }
    private Ps4TlsChannel(SocketChannel socket, SSLEngine engine, int timeoutMillis) throws IOException {
        if (socket == null || !socket.isConnected() || timeoutMillis < 1 || timeoutMillis > 20000)
            throw new IllegalArgumentException("TLS socket/deadline");
        this.socket = socket;
        this.engine = engine;
        this.deadline = System.nanoTime() + timeoutMillis * 1000000L;
        engine.setEnabledProtocols(new String[] {"TLSv1.3"});
        engine.setEnabledCipherSuites(new String[] {"TLS_AES_128_GCM_SHA256"});
        if (engine.getSession().getPacketBufferSize() > BUFFER_LIMIT ||
            engine.getSession().getApplicationBufferSize() > BUFFER_LIMIT)
            throw new SSLException("TLS buffer bound");
        socket.configureBlocking(false);
        Selector opened = Selector.open();
        try { key = socket.register(opened, 0); }
        catch (IOException | RuntimeException failure) { opened.close(); throw failure; }
        selector = opened;
        incoming.flip(); decoded.flip();
    }
    private void checkDeadline() throws IOException {
        if (closed) throw new IOException("TLS channel closed");
        if (Thread.currentThread().isInterrupted()) throw new IOException("TLS interrupted");
        if (deadline - System.nanoTime() <= 0) throw new SocketTimeoutException("TLS deadline");
    }
    private void await(int operation) throws IOException {
        checkDeadline();
        key.interestOps(operation);
        long millis = Math.max(1L, (deadline - System.nanoTime() + 999999L) / 1000000L);
        selector.select(millis);
        selector.selectedKeys().clear();
        checkDeadline();
    }
    private void tasks() throws IOException {
        Runnable task;
        while ((task = engine.getDelegatedTask()) != null) {
            checkDeadline(); task.run(); checkDeadline();
        }
    }
    private void sendEncrypted() throws IOException {
        outgoing.flip();
        while (outgoing.hasRemaining()) {
            checkDeadline();
            int n = socket.write(outgoing);
            if (n == 0) await(SelectionKey.OP_WRITE); else encryptedWritten += n;
        }
    }
    private void receiveEncrypted() throws IOException {
        incoming.compact();
        if (!incoming.hasRemaining()) throw new SSLException("TLS record bound");
        int n;
        for (;;) {
            checkDeadline(); n = socket.read(incoming);
            if (n != 0) break;
            await(SelectionKey.OP_READ);
        }
        incoming.flip();
        if (n < 0) {
            if (!peerClosed) {
                try { engine.closeInbound(); } catch (SSLException expected) { /* classify consistently */ }
                throw new TruncatedTlsException();
            }
        } else encryptedRead += n;
    }
    private SSLEngineResult wrap(ByteBuffer plaintext) throws IOException {
        checkDeadline(); outgoing.clear();
        SSLEngineResult result = engine.wrap(plaintext, outgoing);
        if (result.getStatus() == SSLEngineResult.Status.BUFFER_OVERFLOW ||
            result.getStatus() == SSLEngineResult.Status.BUFFER_UNDERFLOW)
            throw new SSLException("TLS wrap buffer bound");
        sendEncrypted();
        return result;
    }
    private SSLEngineResult unwrap() throws IOException {
        checkDeadline(); decoded.compact();
        SSLEngineResult result = engine.unwrap(incoming, decoded);
        decoded.flip();
        if (result.getStatus() == SSLEngineResult.Status.BUFFER_OVERFLOW)
            throw new SSLException("TLS application buffer bound");
        if (result.getStatus() == SSLEngineResult.Status.CLOSED) peerClosed = true;
        return result;
    }
    public void handshake() throws IOException {
        if (handshaken) throw new IllegalStateException("TLS handshake repeated");
        engine.beginHandshake();
        for (int steps = 0; steps < 4096; ++steps) {
            checkDeadline();
            SSLEngineResult.HandshakeStatus status = engine.getHandshakeStatus();
            switch (status) {
                case NEED_TASK: tasks(); break;
                case NEED_WRAP:
                    if (wrap(EMPTY.duplicate()).getStatus() == SSLEngineResult.Status.CLOSED)
                        throw new SSLHandshakeException("TLS closed during handshake");
                    break;
                case NEED_UNWRAP:
                case NEED_UNWRAP_AGAIN:
                    SSLEngineResult result = unwrap();
                    if (result.getStatus() == SSLEngineResult.Status.CLOSED)
                        throw new SSLHandshakeException("TLS closed during handshake");
                    if (result.getStatus() == SSLEngineResult.Status.BUFFER_UNDERFLOW) receiveEncrypted();
                    break;
                case FINISHED:
                case NOT_HANDSHAKING:
                    if (!"TLSv1.3".equals(engine.getSession().getProtocol()) ||
                        !"TLS_AES_128_GCM_SHA256".equals(engine.getSession().getCipherSuite()))
                        throw new SSLHandshakeException("TLS negotiation policy");
                    handshaken = true; return;
                default: throw new SSLException("TLS handshake state");
            }
        }
        throw new SSLException("TLS handshake step bound");
    }
    public void write(ByteBuffer plaintext) throws IOException {
        if (!handshaken || engine.isOutboundDone()) throw new IOException("TLS write state");
        for (int steps = 0; plaintext.hasRemaining(); ++steps) {
            if (steps >= 4096) throw new SSLException("TLS write step bound");
            SSLEngineResult result = wrap(plaintext);
            if (result.getStatus() == SSLEngineResult.Status.CLOSED) throw new IOException("TLS write closed");
            if (result.getHandshakeStatus() == SSLEngineResult.HandshakeStatus.NEED_TASK) tasks();
            if (result.bytesConsumed() == 0 && result.bytesProduced() == 0)
                throw new SSLException("TLS write made no progress");
        }
    }
    public int read(ByteBuffer destination) throws IOException {
        if (!handshaken) throw new IOException("TLS read before handshake");
        if (!destination.hasRemaining()) return 0;
        for (int steps = 0; steps < 4096; ++steps) {
            checkDeadline();
            if (decoded.hasRemaining()) {
                int count = Math.min(decoded.remaining(), destination.remaining());
                int oldLimit = decoded.limit(); decoded.limit(decoded.position() + count);
                destination.put(decoded); decoded.limit(oldLimit); return count;
            }
            if (peerClosed) return -1;
            SSLEngineResult result = unwrap();
            if (result.getHandshakeStatus() == SSLEngineResult.HandshakeStatus.NEED_TASK) tasks();
            if (result.getHandshakeStatus() == SSLEngineResult.HandshakeStatus.NEED_WRAP) wrap(EMPTY.duplicate());
            if (result.getStatus() == SSLEngineResult.Status.BUFFER_UNDERFLOW) receiveEncrypted();
        }
        throw new SSLException("TLS read step bound");
    }
    public void closeOutbound() throws IOException {
        engine.closeOutbound();
        for (int steps = 0; !engine.isOutboundDone(); ++steps) {
            if (steps >= 32) throw new SSLException("TLS closure step bound");
            wrap(EMPTY.duplicate()); tasks();
        }
    }
    public SSLSession session() { return engine.getSession(); }
    public boolean peerClosedCleanly() { return peerClosed; }
    @Override public void close() throws IOException {
        if (closed) return;
        closed = true; key.cancel();
        try { socket.close(); } finally { selector.close(); }
    }
}
