import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.attribute.BasicFileAttributes;

class Ps4NioMetadataProbe {
    public static int runBasicShape(String first, String second, long firstBytes, long secondBytes) throws Exception {
        Path a = Paths.get(first), b = Paths.get(second);
        if (!a.isAbsolute() || !b.isAbsolute() || firstBytes <= 0 || secondBytes <= 0)
            throw new AssertionError("Absolute existing fixtures and exact sizes required");
        BasicFileAttributes one = Files.readAttributes(a, BasicFileAttributes.class);
        BasicFileAttributes repeated = Files.readAttributes(a, BasicFileAttributes.class);
        BasicFileAttributes other = Files.readAttributes(b, BasicFileAttributes.class);
        if (!one.isRegularFile() || !other.isRegularFile() || one.size() != firstBytes || other.size() != secondBytes)
            throw new AssertionError("Regular file type or size mismatch");
        if (one.size() != repeated.size() || !one.lastModifiedTime().equals(repeated.lastModifiedTime()))
            throw new AssertionError("Repeated attributes changed");
        return 7;
    }

    public static int runMetadata(String first, String second, long firstBytes, long secondBytes) throws Exception {
        if (!"true".equals(System.getProperty("sun.nio.fs.chdirAllowed")))
            throw new AssertionError("Explicit directory resolution policy required");
        Path a = Paths.get(first), b = Paths.get(second);
        if (!a.isAbsolute() || !b.isAbsolute() || firstBytes <= 0 || secondBytes <= 0)
            throw new AssertionError("Absolute existing fixtures and exact sizes required");
        BasicFileAttributes one = Files.readAttributes(a, BasicFileAttributes.class);
        BasicFileAttributes repeated = Files.readAttributes(a, BasicFileAttributes.class);
        BasicFileAttributes other = Files.readAttributes(b, BasicFileAttributes.class);
        if (!one.isRegularFile() || !other.isRegularFile() || one.size() != firstBytes || other.size() != secondBytes)
            throw new AssertionError("Regular file type or size mismatch");
        if (one.fileKey() == null || repeated.fileKey() == null || other.fileKey() == null ||
            !one.fileKey().equals(repeated.fileKey()) || one.fileKey().equals(other.fileKey()))
            throw new AssertionError("Stable, distinct filesystem identities required");
        if (one.size() != repeated.size() || !one.lastModifiedTime().equals(repeated.lastModifiedTime()) ||
            !one.creationTime().equals(repeated.creationTime()))
            throw new AssertionError("Repeated attributes changed");
        // For the console fixtures, user.dir must be their containing directory.
        BasicFileAttributes relative = Files.readAttributes(a.getFileName(), BasicFileAttributes.class);
        if (!one.fileKey().equals(relative.fileKey()) || relative.size() != firstBytes)
            throw new AssertionError("Relative path did not resolve against configured directory");
        try {
            Files.readAttributes(Paths.get(second + ".missing"), BasicFileAttributes.class);
            throw new AssertionError("Missing fixture accepted");
        } catch (NoSuchFileException expected) {
            // Required typed error mapping, not a fabricated empty attribute set.
        }
        return 63;
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 5 && "basic".equals(args[4])) {
            int basic = runBasicShape(args[0], args[1], Long.parseLong(args[2]), Long.parseLong(args[3]));
            if (basic != 7) throw new AssertionError("Wrong basic shape result");
            System.out.println("NIO_BASIC_SHAPE_PASS " + basic);
            return;
        }
        if (args.length != 4) throw new AssertionError("Four arguments required");
        int result = runMetadata(args[0], args[1], Long.parseLong(args[2]), Long.parseLong(args[3]));
        if (result != 63) throw new AssertionError("Wrong metadata result");
        System.out.println("NIO_METADATA_PASS " + result);
    }
}
