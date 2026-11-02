import java.io.*;
import java.nio.ByteBuffer;
import java.util.Objects;

/** Single-reader owning input view; transport supplies deadlines and verified EOF. */
public final class Ps4TlsInputStream extends InputStream {
    private final Ps4TlsChannel channel;
    private final byte[] one = new byte[1];
    private boolean closed;
    public Ps4TlsInputStream(Ps4TlsChannel channel) { this.channel = Objects.requireNonNull(channel); }
    @Override public int read() throws IOException {
        int count = read(one, 0, 1);
        return count < 0 ? -1 : one[0] & 255;
    }
    @Override public int read(byte[] bytes, int offset, int length) throws IOException {
        Objects.checkFromIndexSize(offset, length, bytes.length);
        if (closed) throw new IOException("TLS input closed");
        return length == 0 ? 0 : channel.read(ByteBuffer.wrap(bytes, offset, length));
    }
    @Override public void close() throws IOException {
        if (closed) return;
        closed = true; channel.close();
    }
}
