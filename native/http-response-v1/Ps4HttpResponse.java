import java.io.*;
import java.util.*;

/** Streaming HTTP/1.1 response framing for one GET/POST on an owned connection. */
public final class Ps4HttpResponse {
    public final int status;
    public final Map<String, List<String>> headers;
    public final long bodyBytes;
    private Ps4HttpResponse(int status, Map<String, List<String>> headers, long bodyBytes) {
        this.status = status;
        Map<String, List<String>> copy = new LinkedHashMap<>();
        for (Map.Entry<String, List<String>> entry : headers.entrySet())
            copy.put(entry.getKey(), Collections.unmodifiableList(new ArrayList<>(entry.getValue())));
        this.headers = Collections.unmodifiableMap(copy);
        this.bodyBytes = bodyBytes;
    }
    public static Ps4HttpResponse read(InputStream source, OutputStream staging, long maximumBodyBytes) throws IOException {
        if (source == null || staging == null || maximumBodyBytes < 0)
            throw new IllegalArgumentException("HTTP input/output/bound");
        return new Reader(source, staging, maximumBodyBytes).read();
    }
    private static boolean token(char c) {
        return c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' || c >= '0' && c <= '9' || "!#$%&'*+-.^_`|~".indexOf(c) >= 0;
    }
    private static String trim(String text) {
        int begin = 0, end = text.length();
        while (begin < end && (text.charAt(begin) == ' ' || text.charAt(begin) == '\t')) ++begin;
        while (end > begin && (text.charAt(end - 1) == ' ' || text.charAt(end - 1) == '\t')) --end;
        return text.substring(begin, end);
    }
    private static final class Reader {
        final InputStream source;
        final OutputStream staging;
        final long maximum;
        final byte[] buffer = new byte[8192];
        int metadataBytes, fields;
        long written;
        Reader(InputStream source, OutputStream staging, long maximum) {
            this.source = source; this.staging = staging; this.maximum = maximum;
        }
        IOException invalid() { return new IOException("Invalid or unsupported HTTP response"); }
        String line() throws IOException {
            StringBuilder text = new StringBuilder();
            for (;;) {
                int c = source.read();
                if (c < 0) throw new EOFException("Incomplete HTTP metadata");
                if (++metadataBytes > 32768 || text.length() > 8192) throw invalid();
                if (c == '\r') {
                    if (source.read() != '\n' || ++metadataBytes > 32768) throw invalid();
                    return text.toString();
                }
                if (c != '\t' && (c < 32 || c > 126)) throw invalid();
                text.append((char)c);
            }
        }
        String[] field(String line) throws IOException {
            if (++fields > 128) throw invalid();
            int colon = line.indexOf(':');
            if (colon < 1) throw invalid();
            for (int i = 0; i < colon; ++i) if (!token(line.charAt(i))) throw invalid();
            return new String[] {line.substring(0, colon).toLowerCase(Locale.ROOT), trim(line.substring(colon + 1))};
        }
        Map<String, List<String>> headers() throws IOException {
            Map<String, List<String>> result = new LinkedHashMap<>();
            for (;;) {
                String line = line();
                if (line.isEmpty()) return result;
                String[] field = field(line);
                result.computeIfAbsent(field[0], ignored -> new ArrayList<>()).add(field[1]);
            }
        }
        String single(Map<String, List<String>> headers, String key) throws IOException {
            List<String> values = headers.get(key);
            if (values == null) return null;
            if (values.size() != 1 || values.get(0).isEmpty()) throw invalid();
            return values.get(0);
        }
        long number(String value, int radix) throws IOException {
            if (value.isEmpty()) throw invalid();
            long result = 0;
            for (int i = 0; i < value.length(); ++i) {
                char c = value.charAt(i);
                int n = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
                if (n < 0 || n >= radix || result > (Long.MAX_VALUE - n) / radix) throw invalid();
                result = result * radix + n;
            }
            return result;
        }
        void extensions(String suffix) throws IOException {
            int i = 0;
            while (i < suffix.length()) {
                while (i < suffix.length() && (suffix.charAt(i) == ' ' || suffix.charAt(i) == '\t')) ++i;
                if (i == suffix.length() || suffix.charAt(i++) != ';') throw invalid();
                while (i < suffix.length() && (suffix.charAt(i) == ' ' || suffix.charAt(i) == '\t')) ++i;
                int start = i;
                while (i < suffix.length() && token(suffix.charAt(i))) ++i;
                if (i == start) throw invalid();
                while (i < suffix.length() && (suffix.charAt(i) == ' ' || suffix.charAt(i) == '\t')) ++i;
                if (i == suffix.length() || suffix.charAt(i) == ';') continue;
                if (suffix.charAt(i++) != '=') throw invalid();
                while (i < suffix.length() && (suffix.charAt(i) == ' ' || suffix.charAt(i) == '\t')) ++i;
                if (i == suffix.length()) throw invalid();
                if (suffix.charAt(i) == '"') {
                    ++i; boolean ended = false;
                    while (i < suffix.length()) {
                        char c = suffix.charAt(i++);
                        if (c == '"') { ended = true; break; }
                        if (c == '\\' && i++ == suffix.length()) throw invalid();
                    }
                    if (!ended) throw invalid();
                } else {
                    start = i;
                    while (i < suffix.length() && token(suffix.charAt(i))) ++i;
                    if (start == i) throw invalid();
                }
            }
        }
        void copy(long count) throws IOException {
            if (count > maximum - written) throw new IOException("HTTP body bound");
            while (count > 0) {
                int n = source.read(buffer, 0, (int)Math.min(buffer.length, count));
                if (n < 0) throw new EOFException("Incomplete HTTP body");
                if (n == 0) throw new IOException("HTTP source made no progress");
                staging.write(buffer, 0, n); written += n; count -= n;
            }
        }
        void chunks() throws IOException {
            for (int chunk = 0; chunk < 4096; ++chunk) {
                String line = line();
                int stop = 0;
                while (stop < line.length() && Character.digit(line.charAt(stop), 16) >= 0) ++stop;
                long count = number(line.substring(0, stop), 16);
                extensions(line.substring(stop));
                if (count == 0) {
                    for (;;) {
                        String trailer = line();
                        if (trailer.isEmpty()) return;
                        String name = field(trailer)[0];
                        if (Arrays.asList("content-length", "transfer-encoding", "host", "connection", "trailer", "content-encoding").contains(name)) throw invalid();
                        // Trailers are intentionally discarded, never merged with trusted headers.
                    }
                }
                copy(count);
                if (source.read() != '\r' || source.read() != '\n') throw invalid();
            }
            throw new IOException("HTTP chunk count bound");
        }
        Ps4HttpResponse read() throws IOException {
            for (int interim = 0; interim <= 8; ++interim) {
                String statusLine = line();
                if (statusLine.length() < 13 || !statusLine.startsWith("HTTP/1.1 ") || statusLine.charAt(12) != ' ') throw invalid();
                int status = (int)number(statusLine.substring(9, 12), 10);
                if (status < 100 || status > 599 || status == 101) throw invalid();
                Map<String, List<String>> headers = headers();
                String length = single(headers, "content-length"), transfer = single(headers, "transfer-encoding");
                if (length != null && transfer != null) throw invalid();
                if (status < 200 || status == 204) {
                    if (length != null || transfer != null) throw invalid();
                    if (status < 200) continue;
                    return new Ps4HttpResponse(status, headers, 0);
                }
                if (status == 304) return new Ps4HttpResponse(status, headers, 0);
                String encoding = single(headers, "content-encoding");
                if (encoding != null && !encoding.equalsIgnoreCase("identity")) throw invalid();
                if (transfer != null) {
                    if (!transfer.equalsIgnoreCase("chunked")) throw invalid();
                    chunks();
                } else if (length != null) copy(number(length, 10));
                else {
                    for (;;) {
                        int n = source.read(buffer);
                        if (n < 0) break; // TLS adapter must propagate a missing close_notify as an error.
                        if (n == 0) throw new IOException("HTTP source made no progress");
                        if (n > maximum - written) throw new IOException("HTTP body bound");
                        staging.write(buffer, 0, n); written += n;
                    }
                }
                return new Ps4HttpResponse(status, headers, written);
            }
            throw new IOException("HTTP interim response bound");
        }
    }
}
