import java.io.File;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.Set;

/** Automatic bounded filesystem/crypto fixture. No user files or credentials. */
public final class NioFilesystemProbe {
    private static final int[] counts = new int[3];
    private static final String[] errors = {"", "", ""};
    private static int group;
    private static void check(boolean value) {
        if (!value) throw new AssertionError("nio-fixture");
        counts[group]++;
    }
    private static void directories(Path home) throws Exception {
        Path policies = home.resolve("conf/security/policy/unlimited");
        check(Files.isDirectory(policies));
        check(Files.isReadable(policies));
        Set<String> names = new HashSet<>();
        try (DirectoryStream<Path> stream = Files.newDirectoryStream(policies)) {
            for (Path entry : stream) check(names.add(entry.getFileName().toString()));
        }
        check(names.equals(Set.of("default_local.policy", "default_US_export.policy")));
        check(!Files.exists(policies.resolve("nio-probe-nonexistent")));
        boolean missing = false;
        try (DirectoryStream<Path> ignored = Files.newDirectoryStream(policies.resolve("nio-probe-nonexistent"))) {
            throw new AssertionError("missing-directory-opened");
        } catch (NoSuchFileException expected) { missing = true; }
        check(missing);
    }
    private static void streams(Path home, Path output) throws Exception {
        Path policies = home.resolve("conf/security/policy/unlimited");
        String[] names = {"default_local.policy", "default_US_export.policy"};
        String[] hashes = {"8d8a318e6d90dfd7e26612d2b6385aa704f686ca6134c551f8928418d92b851a",
                           "758b930a526fc670ab7537f8c26321527050a31f5f42149a2dda623c56a0a1a9"};
        int[] sizes = {193, 146};
        for (int i = 0; i < names.length; ++i) {
            byte[] bytes = Files.readAllBytes(policies.resolve(names[i]));
            check(bytes.length == sizes[i]);
            check(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)).equals(hashes[i]));
            try (InputStream input = Files.newInputStream(policies.resolve(names[i]))) {
                check(Arrays.equals(input.readAllBytes(), bytes));
            }
        }
        // Native caller supplies a fresh, project-owned pathname for this run.
        // CREATE_NEW prevents replacement of anything already at that path.
        check(!Files.exists(output));
        byte[] expected = new byte[8193];
        for (int i = 0; i < expected.length; ++i) expected[i] = (byte)(i * 31 + 7);
        boolean created = false;
        try {
            try (FileChannel channel = FileChannel.open(output, StandardOpenOption.CREATE_NEW,
                    StandardOpenOption.READ, StandardOpenOption.WRITE)) {
                created = true;
                ByteBuffer data = ByteBuffer.wrap(expected);
                for (int attempt = 0; data.hasRemaining() && attempt < expected.length; ++attempt)
                    if (channel.write(data) <= 0) throw new AssertionError("write-made-no-progress");
                check(!data.hasRemaining());
                check(channel.size() == expected.length);
                check(channel.position() == expected.length);
                channel.position(0);
                check(channel.position() == 0);
                ByteBuffer direct = ByteBuffer.allocateDirect(expected.length);
                for (int attempt = 0; direct.hasRemaining() && attempt < expected.length; ++attempt)
                    if (channel.read(direct) <= 0) throw new AssertionError("short-file");
                check(!direct.hasRemaining());
                check(channel.read(ByteBuffer.allocate(1)) == -1);
                direct.flip(); byte[] actual = new byte[expected.length]; direct.get(actual);
                check(Arrays.equals(actual, expected));
                ByteBuffer positioned = ByteBuffer.allocate(19);
                check(channel.read(positioned, 4093) == 19);
                check(Arrays.equals(positioned.array(), Arrays.copyOfRange(expected, 4093, 4112)));
                check(channel.position() == expected.length);
            }
            check(Arrays.equals(Files.readAllBytes(output), expected));
            boolean missing = false;
            try (InputStream ignored = Files.newInputStream(output.resolveSibling(output.getFileName() + ".missing"))) {
                throw new AssertionError("missing-file-opened");
            } catch (NoSuchFileException expectedMissing) { missing = true; }
            check(missing);
        } finally {
            // Reuse the separately validated java.io removal path. This stage
            // does not advertise an unimplemented UnixNativeDispatcher.unlink0.
            if (created) check(output.toFile().delete() && !Files.exists(output));
        }
    }
    private static void crypto() throws Exception {
        RuntimeDataProbe.checks = 0;
        try { RuntimeDataProbe.crypto(); RuntimeDataProbe.policy(); }
        finally { counts[group] = RuntimeDataProbe.checks; }
    }
    public static int run(String home, String output) {
        Arrays.fill(counts, 0); Arrays.fill(errors, ""); int result = 0;
        for (group = 0; group < 3; ++group) {
            try {
                if (group == 0) directories(Path.of(home));
                else if (group == 1) streams(Path.of(home), Path.of(output));
                else crypto();
                result |= 1 << group;
            } catch (Throwable failure) {
                errors[group] = failure.getClass().getName();
            }
        }
        return result;
    }
    public static int count(int index) { return counts[index]; }
    public static String error(int index) { return errors[index]; }
    public static void main(String[] args) {
        int mask = run(args[0], args[1]);
        System.out.println("NIO_PROBE_RESULT {\"mask\":" + mask + ",\"directories\":" + counts[0]
            + ",\"streams\":" + counts[1] + ",\"crypto\":" + counts[2] + ",\"errors\":[\""
            + errors[0] + "\",\"" + errors[1] + "\",\"" + errors[2] + "\"]}");
    }
}
