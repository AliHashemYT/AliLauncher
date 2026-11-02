/* Build-time structural verification only; candidate bytecode is never loaded. */
import java.nio.file.*;
import java.util.*;
import java.util.zip.ZipFile;
import java.security.MessageDigest;
import jdk.internal.jimage.ImageReader;
import jdk.internal.jimage.ImageLocation;
import jdk.internal.module.ModuleInfo;

class SystemModuleImageVerifier {
    static final String MAP = "/java.base/jdk/internal/module/SystemModulesMap.class";
    static final String ALL = "/java.base/jdk/internal/module/SystemModules$all.class";
    static byte[] resource(ImageReader image, String name) throws Exception {
        ImageLocation location = image.findLocation(name);
        if (location == null) throw new AssertionError("Missing resource: " + name);
        return image.getResource(location);
    }
    static int major(byte[] bytes) {
        if (bytes.length < 8 || bytes[0] != (byte)0xca || bytes[1] != (byte)0xfe ||
            bytes[2] != (byte)0xba || bytes[3] != (byte)0xbe)
            throw new AssertionError("Invalid class magic");
        return ((bytes[6] & 255) << 8) | (bytes[7] & 255);
    }
    static Set<String> entries(ImageReader image) {
        Set<String> names = new TreeSet<>();
        for (String name : image.getEntryNames()) {
            if (name.startsWith("/java.base/")) names.add(name);
            else if (!name.equals("/packages") && !name.equals("/modules") &&
                     !name.startsWith("/packages/") && !name.startsWith("/modules/"))
                throw new AssertionError("Unexpected module/resource: " + name);
        }
        return names;
    }
    public static void main(String[] args) throws Exception {
        Path classes = Path.of(args[2]);
        Path output = Path.of(args[5]);
        Files.createDirectories(output);
        int unchangedResources = 0, checkedClasses = 0;
        try (ImageReader image = ImageReader.open(Path.of(args[0]));
             ImageReader baseline = ImageReader.open(Path.of(args[1]));
             ImageReader host = ImageReader.open(Path.of(args[4]));
             ZipFile jmod = new ZipFile(args[3])) {
            Set<String> names = entries(image), originalNames = entries(baseline);
            Set<String> added = new TreeSet<>(names); added.removeAll(originalNames);
            Set<String> removed = new TreeSet<>(originalNames); removed.removeAll(names);
            if (!added.equals(Set.of(ALL)) || !removed.isEmpty())
                throw new AssertionError("Unexpected added/removed image resources");
            for (String name : originalNames) {
                byte[] actual = resource(image, name), original = resource(baseline, name);
                if (name.equals(MAP)) {
                    if (Arrays.equals(actual, original)) throw new AssertionError("Map was not generated");
                } else {
                    if (!Arrays.equals(actual, original)) throw new AssertionError("Changed baseline resource: " + name);
                    unchangedResources++;
                }
            }
            try (var files = Files.walk(classes)) {
                for (Path file : files.filter(p -> p.toString().endsWith(".class")).sorted().toList()) {
                    String local = classes.relativize(file).toString().replace('\\', '/');
                    if (local.equals("jdk/internal/module/SystemModulesMap.class")) continue;
                    byte[] actual = resource(image, "/java.base/" + local);
                    byte[] expected = Files.readAllBytes(file);
                    if (local.equals("module-info.class"))
                        expected = jmod.getInputStream(jmod.getEntry("classes/module-info.class")).readAllBytes();
                    if (!Arrays.equals(actual, expected)) throw new AssertionError("Changed source class: " + local);
                    if (major(actual) != 61) throw new AssertionError("Unexpected source class version: " + local);
                    checkedClasses++;
                }
            }
            if (checkedClasses != 6422) throw new AssertionError("Incomplete pinned-source class audit");
            byte[] descriptor = resource(image, "/java.base/module-info.class");
            byte[] inputDescriptor = jmod.getInputStream(jmod.getEntry("classes/module-info.class")).readAllBytes();
            if (!Arrays.equals(descriptor, inputDescriptor)) throw new AssertionError("Jmod descriptor changed");
            var attrs = ModuleInfo.read(new java.io.ByteArrayInputStream(descriptor), null);
            if (!attrs.descriptor().name().equals("java.base") || attrs.target() == null ||
                !attrs.target().targetPlatform().equals("freebsd-amd64"))
                throw new AssertionError("BSD module descriptor/target missing");
            for (String name : List.of(MAP, ALL)) {
                byte[] actual = resource(image, name);
                if (major(actual) != 52) throw new AssertionError("Generated metadata expected Java 8 class version");
                if (Arrays.equals(actual, resource(host, name)))
                    throw new AssertionError("Generated metadata equals borrowed host class: " + name);
                Path file = output.resolve(name.substring("/java.base/".length()));
                Files.createDirectories(file.getParent()); Files.write(file, actual);
            }
            String[] required = {"java/lang/Object.class", "java/lang/Class.class", "java/lang/String.class",
                "java/lang/System.class", "java/lang/Thread.class", "java/lang/ClassLoader.class",
                "jdk/internal/module/ModuleBootstrap.class", "java/io/UnixFileSystem.class",
                "sun/nio/fs/BsdFileSystemProvider.class", "sun/nio/ch/KQueueSelectorProvider.class"};
            for (String name : required) resource(image, "/java.base/" + name);
            for (String name : List.of("java/io/WinNTFileSystem.class", "sun/nio/fs/WindowsFileSystemProvider.class"))
                if (image.findLocation("java.base", name) != null) throw new AssertionError("Windows class present");
            System.out.printf("{\"status\":\"passed\",\"imageSourceClassByteComparisons\":%d," +
                "\"unchangedBaselineResources\":%d,\"addedMetadataClasses\":1,\"replacedMetadataClasses\":1," +
                "\"generatedMetadataClassMajor\":52,\"sourceClassMajor\":61," +
                "\"descriptorBytesPreserved\":true,\"moduleTarget\":\"freebsd-amd64\"," +
                "\"generatedMetadataDiffersFromHost\":true,\"candidateClassesExecuted\":false}%n",
                checkedClasses, unchangedResources);
        }
    }
}
