/* OrbisCraft read-only archive descriptor pool. SPDX-License-Identifier: MIT */
package java.util.zip;

import java.io.*;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.*;

/** Keeps ZipFile's indexes, signatures, streams and ownership intact; only idle
 * read descriptors are evicted. One lock covers borrow, seek and read, so an
 * eviction cannot close a descriptor in use. OPEN_DELETE stays upstream. */
final class OrbisZipArchive implements Closeable {
    private static final int LIMIT = 8;
    private static final LinkedHashMap<OrbisZipArchive, RandomAccessFile> POOL =
        new LinkedHashMap<>(16, 0.75f, true);
    private static IOException poisoned;
    private static int peak;
    private final Path path;
    private final BasicFileAttributes identity;
    private boolean closed;

    OrbisZipArchive(File file) throws IOException {
        path = file.toPath().toRealPath();
        identity = attributes();
        if (!identity.isRegularFile()) throw new IOException("Archive is not a regular file");
        synchronized (POOL) { borrow(); }
    }

    private BasicFileAttributes attributes() throws IOException {
        return Files.readAttributes(path, BasicFileAttributes.class, LinkOption.NOFOLLOW_LINKS);
    }

    private void verifyIdentity() throws IOException {
        BasicFileAttributes now = attributes();
        if (!now.isRegularFile() || now.size() != identity.size() ||
            !now.lastModifiedTime().equals(identity.lastModifiedTime()) ||
            !Objects.equals(now.fileKey(), identity.fileKey()))
            throw new IOException("Read-only archive changed during the game session");
    }

    // Caller holds POOL throughout the entire I/O operation.
    private RandomAccessFile borrow() throws IOException {
        if (closed) throw new IOException("Archive is closed");
        if (poisoned != null) throw new IOException("Archive pool stopped after a close failure", poisoned);
        RandomAccessFile file = POOL.get(this);
        if (file != null) return file;
        if (POOL.size() >= LIMIT) {
            var iterator = POOL.entrySet().iterator();
            var oldest = iterator.next();
            // Retain ownership and fail closed if the OS did not confirm close.
            try { oldest.getValue().close(); }
            catch (IOException failure) { poisoned = failure; throw failure; }
            iterator.remove();
        }
        verifyIdentity();
        file = new RandomAccessFile(path.toFile(), "r");
        try {
            verifyIdentity();
            if (file.length() != identity.size()) throw new IOException("Archive size changed while opening");
        } catch (IOException failure) {
            try { file.close(); } catch (IOException close) { poisoned = close; failure.addSuppressed(close); }
            throw failure;
        }
        POOL.put(this, file);
        peak = Math.max(peak, POOL.size());
        return file;
    }

    long length() throws IOException {
        synchronized (POOL) { return borrow().length(); }
    }

    int readAt(byte[] buffer, int offset, int length, long position, boolean fully) throws IOException {
        Objects.checkFromIndexSize(offset, length, buffer.length);
        if (position < 0) throw new IOException("Negative archive position");
        synchronized (POOL) {
            RandomAccessFile file = borrow();
            file.seek(position);
            if (!fully) return file.read(buffer, offset, length);
            file.readFully(buffer, offset, length);
            return length;
        }
    }

    public void close() throws IOException {
        synchronized (POOL) {
            if (closed) return;
            closed = true;
            RandomAccessFile file = POOL.get(this);
            if (file != null) {
                try { file.close(); }
                catch (IOException failure) { poisoned = failure; throw failure; }
                POOL.remove(this);
            }
        }
    }

    // Read-only diagnostic counters, no names, paths or account information.
    static int[] census() {
        synchronized (POOL) { return new int[]{POOL.size(), peak, LIMIT, poisoned == null ? 0 : 1}; }
    }
}
