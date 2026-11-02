import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.spi.FileSystemProvider;
import java.util.*;

/** Bounded provider/create/write/reopen/close test; no Minecraft or network. */
public final class ZipfsRuntimeProbe {
    static int checks;
    static void check(boolean condition) { if (!condition) throw new AssertionError("ZIP FS check " + (checks + 1)); checks++; }
    public static int run() throws Exception {
        checks=0;
        FileSystemProvider provider=FileSystemProvider.installedProviders().stream().filter(p -> p.getScheme().equals("jar")).findFirst().orElseThrow();
        check(provider.getScheme().equals("jar"));
        check(provider.getClass().getModule().getName().equals("jdk.zipfs"));
        check(provider.getClass().getClassLoader()==ClassLoader.getPlatformClassLoader());
        Path root=Files.createTempDirectory("ps4java-zipfs-");
        try {
            for (int cycle=0;cycle<2;cycle++) {
                Path archive=root.resolve("round "+cycle+".zip");
                URI uri=URI.create("jar:"+archive.toUri());
                byte[] payload=("PS4 archive "+cycle).getBytes(StandardCharsets.UTF_8);
                FileSystem fs=FileSystems.newFileSystem(uri,Map.of("create","true"));
                try {
                    check(fs.isOpen());
                    check(fs.provider().getScheme().equals("jar"));
                    check(fs.getSeparator().equals("/"));
                    check(!fs.isReadOnly());
                    Path directory=fs.getPath("/nested");Files.createDirectory(directory);check(Files.isDirectory(directory));
                    Path file=directory.resolve("sample.txt");Files.write(file,payload);
                    check(Arrays.equals(Files.readAllBytes(file),payload));
                    check(Files.size(file)==payload.length);
                    check(Files.readString(file,StandardCharsets.UTF_8).equals("PS4 archive "+cycle));
                    check(directory.resolve("unused/../sample.txt").normalize().equals(file));
                    Path unicode=directory.resolve("caf\u00e9.txt");Files.writeString(unicode,"Unicode \u03bb",StandardCharsets.UTF_8);
                    try (var children=Files.list(directory)) { check(children.count()==2); }
                    check(Files.readString(unicode,StandardCharsets.UTF_8).equals("Unicode \u03bb"));
                } finally { fs.close(); }
                check(!fs.isOpen());
                FileSystem reopened=FileSystems.newFileSystem(uri,Map.of());
                try { check(Arrays.equals(Files.readAllBytes(reopened.getPath("/nested/sample.txt")),payload)); }
                finally { reopened.close(); }
                check(!reopened.isOpen());
                Files.delete(archive);
            }
        } finally {
            try (var paths=Files.walk(root)) { for (Path path:paths.sorted(Comparator.reverseOrder()).toList()) Files.deleteIfExists(path); }
        }
        check(!Files.exists(root));
        return checks;
    }
    public static void main(String[] args) throws Exception {
        int result=run();if(result!=32)throw new AssertionError("Unexpected count "+result);
        System.out.println("ZIPFS_RESULT "+result);
    }
}
