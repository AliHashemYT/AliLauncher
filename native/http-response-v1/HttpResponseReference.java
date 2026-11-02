import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public final class HttpResponseReference {
    private static int checks;
    private static byte[] bytes(String text) { return text.getBytes(StandardCharsets.US_ASCII); }
    private static void check(boolean value) { if (!value) throw new AssertionError("HTTP reference"); ++checks; }
    private static InputStream fragmented(String text, int width) {
        return new ByteArrayInputStream(bytes(text)) {
            public synchronized int read(byte[] b, int off, int len) { return super.read(b, off, Math.min(width, len)); }
        };
    }
    private static void accept(String wire, int status, String body, long limit) throws Exception {
        for (int width : new int[] {1, 2, 7, 8192}) {
            ByteArrayOutputStream stage = new ByteArrayOutputStream();
            Ps4HttpResponse result = Ps4HttpResponse.read(fragmented(wire, width), stage, limit);
            check(result.status == status && result.bodyBytes == bytes(body).length && Arrays.equals(stage.toByteArray(), bytes(body)));
            try { result.headers.clear(); throw new AssertionError("Mutable headers"); } catch (UnsupportedOperationException expected) { ++checks; }
        }
    }
    private static void reject(String wire, long limit) throws Exception {
        for (int width : new int[] {1, 7, 8192}) {
            ByteArrayOutputStream stage = new ByteArrayOutputStream();
            try { Ps4HttpResponse.read(fragmented(wire, width), stage, limit); throw new AssertionError("Accepted malformed HTTP case " + checks); }
            catch (IOException expected) { check(stage.size() <= limit); }
        }
    }
    public static void main(String[] ignored) throws Exception {
        String ok = "HTTP/1.1 200 OK\r\n";
        accept(ok + "Content-Length: 5\r\nX-Foo: one\r\nX-Foo: two\r\n\r\nhello", 200, "hello", 5);
        accept(ok + "Content-Length: 0\r\n\r\n", 200, "", 0);
        accept(ok + "\r\nhello", 200, "hello", 5);
        accept(ok + "Transfer-Encoding: CHUNKED\r\n\r\n2\r\nhe\r\n3;foo=bar;quoted=\"a\\\"b\"\r\nllo\r\n0\r\nX-Checksum: ignored\r\n\r\n", 200, "hello", 5);
        accept("HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 103 Early Hints\r\nLink: </asset>\r\n\r\n" + ok + "Content-Length: 2\r\n\r\nok", 200, "ok", 2);
        accept("HTTP/1.1 204 No Content\r\n\r\n", 204, "", 0);
        accept("HTTP/1.1 304 Not Modified\r\nContent-Length: 999\r\n\r\n", 304, "", 0);
        accept("HTTP/1.1 302 Found\r\nLocation: https://example.test/\r\nContent-Length: 0\r\n\r\n", 302, "", 0);
        accept("HTTP/1.1 401 Unauthorized\r\nContent-Length: 3\r\n\r\nerr", 401, "err", 3);
        for (String header : new String[] {
            "Content-Length: 5\r\nContent-Length: 5", "Content-Length: 5, 5", "Content-Length: +5", "Content-Length: -1", "Content-Length: 1x",
            "Content-Length: 9223372036854775808", "Content-Length:", "Content-Length: 0\r\nTransfer-Encoding: chunked",
            "Transfer-Encoding: gzip, chunked", "Transfer-Encoding: identity", "Transfer-Encoding: chunked;bad=yes",
            "Transfer-Encoding: chunked\r\nTransfer-Encoding: chunked", "Content-Encoding: gzip", "Content-Encoding: identity\r\nContent-Encoding: identity",
            "Content-Length : 5", " Content-Length: 5", "X: yes\r\n folded", "X@: value", "NoColon", "X: bad\u0000value"})
            reject(ok + header + "\r\n\r\nhello", 1024);
        for (String wire : new String[] {
            "HTTP/1.0 200 OK\r\n\r\n", "HTTP/1.1 200\r\n\r\n", "HTTP/1.1 abc OK\r\n\r\n", "HTTP/1.1 000 OK\r\n\r\n",
            "HTTP/1.1 600 OK\r\n\r\n", "HTTP/1.1 101 Switching Protocols\r\n\r\n", "HTTP/1.1 200 OK\n\n",
            ok + "X: yes\rno", ok + "X: yes\r\n", ok + "Content-Length: 8\r\n\r\nhello",
            "HTTP/1.1 204 No Content\r\nContent-Length: 0\r\n\r\n",
            "HTTP/1.1 100 Continue\r\nContent-Length: 0\r\n\r\n"}) reject(wire, 1024);
        String chunked = ok + "Transfer-Encoding: chunked\r\n\r\n";
        for (String body : new String[] {"", "1\r\na\r\n", "1\r\na\r\n0\r\n", "z\r\n", "-1\r\n", "8000000000000000\r\n", "1\r\naXX0\r\n\r\n",
            "0\r\nContent-Length: 9\r\n\r\n", "0\r\nTransfer-Encoding: chunked\r\n\r\n", "0\r\n broken\r\n\r\n", "0;=bad\r\n\r\n", "0;x=\"bad\r\n\r\n", "0;x=\r\n\r\n", "0;\r\n\r\n"}) reject(chunked + body, 1024);
        reject(ok + "Content-Length: 6\r\n\r\n123456", 5);
        reject(ok + "\r\n123456", 5);
        reject(chunked + "6\r\n123456\r\n0\r\n\r\n", 5);
        reject("HTTP/1.1 100 Continue\r\n\r\n".repeat(9) + ok + "\r\n", 0);
        reject(ok + "X: " + "x".repeat(8193) + "\r\n\r\n", 0);
        reject(ok + "X: yes\r\n".repeat(129) + "\r\n", 0);
        reject(chunked + "1\r\na\r\n".repeat(4096) + "0\r\n\r\n", 5000);
        byte[] large = new byte[40000]; Arrays.fill(large, (byte)'x');
        String largeBody = new String(large, StandardCharsets.US_ASCII);
        accept(ok + "Content-Length: 40000\r\n\r\n" + largeBody, 200, largeBody, 40000);
        InputStream transportFailure = new InputStream() {
            private final ByteArrayInputStream input = new ByteArrayInputStream(bytes(ok + "\r\npartial"));
            public int read() throws IOException { int n = input.read(); if (n < 0) throw new EOFException("TLS truncated"); return n; }
        };
        try { Ps4HttpResponse.read(transportFailure, new ByteArrayOutputStream(), 100); throw new AssertionError("TLS failure swallowed"); }
        catch (EOFException expected) { ++checks; }
        OutputStream failingDisk = new OutputStream() { public void write(int b) throws IOException { throw new IOException("Staging failed"); } };
        try { Ps4HttpResponse.read(new ByteArrayInputStream(bytes(ok + "Content-Length: 5\r\n\r\nhello")), failingDisk, 5); throw new AssertionError("Disk failure swallowed"); }
        catch (IOException expected) { ++checks; }
        System.out.println("HTTP_RESPONSE_CHECKS " + checks);
    }
}
