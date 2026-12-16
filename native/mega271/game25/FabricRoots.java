/* AliLauncher — created and maintained by AliHashemYT.
 * 2.68: Fabric mod archives as folders.
 *
 * Upstream Fabric keeps one ZipFileSystem (an open file) per mod archive for resources. On the PS4
 * the 1.20.1 route ran out of file descriptors that way (docs/native-launcher-1.94.md); Fabric API
 * for 26.4 alone has 45 nested jars. The AliLauncher loader calls root(path) at the start of
 * ModContainerImpl.obtainRootPath: a jar is extracted once into
 * <game>/.fabric/alilauncher-roots/<key>/ (key = path, size and modification time) and the folder is
 * used instead; Fabric already supports folder mods. Any failure returns the jar (upstream behaviour). */
package org.alilauncher.port263;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.Enumeration;
import java.util.HexFormat;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

public final class FabricRoots {
    static final String PROPERTY = "alilauncher.fabric.extract", COMPLETE = ".alilauncher-complete";
    static final long MAX_BYTES = 512L << 20;
    private static int made;
    private static final java.util.Set<String> used = new java.util.HashSet<>();
    private FabricRoots() {}

    /** Folders of mods that are gone (an update leaves about 50 of them). One that is needed after all is made again. */
    static synchronized void forgetUnused() {
        String base = System.getProperty(PROPERTY);
        if (base == null || used.isEmpty()) return;
        int gone = 0;
        try (var list = Files.newDirectoryStream(Path.of(base))) {
            for (Path dir : list) if (dir.getFileName().toString().matches("[0-9a-f]{24}(\\.tmp)?") && !used.contains(dir.getFileName().toString())) {
                Files.deleteIfExists(dir.resolve(COMPLETE));
                deleteTree(dir);
                gone++;
            }
        } catch (Exception failure) { System.out.println("ALI271 fabric roots: old folders stay (" + failure + ")"); }
        if (gone > 0) System.out.println("ALI271 fabric roots: " + gone + " old mod folders removed");
    }

    public static synchronized Path root(Path archive) {
        try {
            String base = System.getProperty(PROPERTY);
            if (base == null || archive == null || !Files.isRegularFile(archive)) return archive;
            Path abs = archive.toAbsolutePath().normalize();
            String id = abs + "|" + Files.size(abs) + "|" + Files.getLastModifiedTime(abs).toMillis();
            String key = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(id.getBytes(StandardCharsets.UTF_8)), 0, 12);
            Path dir = Path.of(base).resolve(key);
            used.add(key);
            if (Files.isRegularFile(dir.resolve(COMPLETE))) return dir;
            StartProgress.show(StartProgress.MODS, ++made, 0);
            Path tmp = Path.of(base).resolve(key + ".tmp");
            deleteTree(tmp);
            deleteTree(dir);
            Files.createDirectories(tmp);
            extract(abs, tmp);
            Files.writeString(tmp.resolve(COMPLETE), id + "\n");
            Files.move(tmp, dir, StandardCopyOption.ATOMIC_MOVE);
            return dir;
        } catch (Throwable failure) {
            System.out.println("ALI268 fabric roots: " + archive + " stays an archive (" + failure + ")");
            return archive;
        }
    }

    static void extract(Path archive, Path into) throws IOException {
        long total = 0;
        Path root = into.toAbsolutePath().normalize();
        try (ZipFile zip = new ZipFile(archive.toFile())) {
            for (Enumeration<? extends ZipEntry> e = zip.entries(); e.hasMoreElements(); ) {
                ZipEntry entry = e.nextElement();
                Path target = root.resolve(entry.getName()).normalize();
                if (!target.startsWith(root) || target.equals(root)) {
                    if (entry.isDirectory() && target.equals(root)) continue;
                    throw new IOException("unsafe entry " + entry.getName());
                }
                if (entry.isDirectory()) { Files.createDirectories(target); continue; }
                Files.createDirectories(target.getParent());
                try (InputStream in = zip.getInputStream(entry)) { total += Files.copy(in, target, StandardCopyOption.REPLACE_EXISTING); }
                if (total > MAX_BYTES) throw new IOException("archive larger than " + MAX_BYTES + " bytes");
            }
        }
    }

    static void deleteTree(Path p) throws IOException {
        if (!Files.exists(p, LinkOption.NOFOLLOW_LINKS)) return;
        try (var walk = Files.walk(p)) {
            for (Path x : walk.sorted(java.util.Comparator.reverseOrder()).toList()) Files.delete(x);
        }
    }
}
