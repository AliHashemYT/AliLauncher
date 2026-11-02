package sun.nio.fs;

import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.net.URI;
import java.util.*;

/** Desktop-only: execute the pinned BSD provider against registered production
 * JNI and an injected Windows kernel. Does not replace the default filesystem. */
public final class ProviderReference extends BsdFileSystemProvider {
    @Override BsdFileSystem newFileSystem(String ignored) {
        return new BsdFileSystem(this, "/fixture");
    }
    static int checks;
    static void require(boolean condition) {
        checks++;
        if (!condition) throw new AssertionError("BSD provider reference " + checks);
    }
    public static int run() throws Exception {
        FileSystem fs = new ProviderReference().getFileSystem(URI.create("file:///"));
        Path root = fs.getPath("/fixture");
        require(fs.provider() instanceof BsdFileSystemProvider);
        require(Files.exists(root));
        require(Files.isDirectory(root));
        require(Files.isReadable(root));
        require(!Files.exists(root.resolve("missing")));
        require(!Files.isRegularFile(root));
        Set<String> names = new HashSet<>();
        DirectoryStream<Path> stream = Files.newDirectoryStream(root);
        try (stream) {
            for (Path path : stream) require(names.add(path.getFileName().toString()));
        }
        require(names.equals(Set.of("default_local.policy", "default_US_export.policy")));
        try { stream.iterator(); require(false); }
        catch (IllegalStateException expected) { require(true); }
        Path policy = root.resolve("default_local.policy");
        require(Files.isRegularFile(policy));
        require(Files.size(policy) == 193);
        BasicFileAttributes attributes = Files.readAttributes(policy, BasicFileAttributes.class);
        require(attributes.isRegularFile() && attributes.size() == 193 && attributes.fileKey() != null);
        try { Files.newDirectoryStream(root.resolve("missing")); require(false); }
        catch (NoSuchFileException expected) { require(true); }
        try { fs.provider().checkAccess(root.resolve("missing")); require(false); }
        catch (NoSuchFileException expected) { require(true); }
        return checks;
    }
}
