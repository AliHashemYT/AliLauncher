/* Separate java.base-only JAR/classpath probe; no JNI DefineClass of dependency. */
import java.io.File;
import java.io.InputStream;
import java.lang.reflect.Method;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

class Ps4JavaArchiveProbe {
    public static int runArchiveRead(String archive) throws Exception {
        int total = 0;
        try (ZipFile zip = new ZipFile(archive)) {
            if (zip.size() != 4) throw new AssertionError("Unexpected fixture entries");
            for (int mode = 0; mode < 2; mode++) {
                ZipEntry entry = zip.getEntry(mode == 0 ? "payload/stored.bin" : "payload/deflated.bin");
                if (entry == null || entry.getMethod() != (mode == 0 ? ZipEntry.STORED : ZipEntry.DEFLATED)
                        || entry.getSize() != 4096) throw new AssertionError("Fixture compression mismatch");
                CRC32 checksum = new CRC32();
                try (InputStream input = zip.getInputStream(entry)) {
                    for (int i = 0; i < 4096; i++) {
                        int value = input.read();
                        if (value != ((i * 17 + 13) & 255)) throw new AssertionError("Archive payload mismatch");
                        checksum.update(value);
                        ++total;
                    }
                    if (input.read() != -1) throw new AssertionError("Extra archive payload");
                }
                if (checksum.getValue() != entry.getCrc()) throw new AssertionError("Archive CRC mismatch");
            }
        }
        return total;
    }

    public static int runClasspathLoad(String archive) throws Exception {
        ClassLoader loader = ClassLoader.getSystemClassLoader();
        Class<?> dependency = Class.forName("Ps4ArchiveDependency", true, loader);
        if (dependency.getClassLoader() != loader) throw new AssertionError("Wrong dependency class loader");
        if (!dependency.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(archive).toURI()))
            throw new AssertionError("Dependency did not originate in fixture JAR");
        Method compute = dependency.getMethod("compute", int.class);
        // The dependency is package-private and loaded by a different loader.
        compute.setAccessible(true);
        Object result = compute.invoke(null, 117);
        if (!(result instanceof Integer) || ((Integer)result).intValue() != 900)
            throw new AssertionError("Dependency bytecode result mismatch");
        return ((Integer)result).intValue();
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 1) throw new IllegalArgumentException("Expected fixture JAR path");
        int bytes = runArchiveRead(args[0]);
        int value = runClasspathLoad(args[0]);
        System.out.println("ARCHIVE_PASS " + bytes + " " + value);
    }
}
