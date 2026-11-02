/* Structural verification: candidate module classes are not executed here. */
import java.nio.file.*;
import java.nio.ByteBuffer;
import java.lang.module.ModuleDescriptor;
import java.util.*;
import jdk.internal.jimage.ImageReader;

class ManagementImageVerifier {
    static byte[] read(ImageReader reader, String name) throws Exception {
        var location = reader.findLocation(name);
        if (location == null) throw new AssertionError("Missing resource: " + name);
        return reader.getResource(location);
    }
    public static void main(String[] args) throws Exception {
        Path classes = Path.of(args[2]);
        Set<String> expected = new TreeSet<>(), actual = new TreeSet<>();
        Set<String> metadata = Set.of("/java.base/jdk/internal/module/SystemModulesMap.class",
            "/java.base/jdk/internal/module/SystemModules$all.class");
        int preserved = 0;
        try (var files = Files.walk(classes)) {
            for (Path file : files.filter(p -> p.toString().endsWith(".class")).toList())
                expected.add("/java.management/" + classes.relativize(file).toString().replace('\\', '/'));
        }
        try (ImageReader image = ImageReader.open(Path.of(args[0]));
             ImageReader baseline = ImageReader.open(Path.of(args[1]))) {
            for (String name : baseline.getEntryNames()) {
                if (name.startsWith("/packages") || name.startsWith("/modules")) continue;
                byte[] value = read(image, name);
                if (metadata.contains(name)) continue;
                if (!Arrays.equals(value, read(baseline, name)))
                    throw new AssertionError("Changed baseline resource: " + name);
                preserved++;
            }
            for (String name : image.getEntryNames()) {
                if (name.startsWith("/java.management/")) {
                    actual.add(name);
                    byte[] value = read(image, name);
                    if (name.equals("/java.management/module-info.class")) {
                        var descriptor = ModuleDescriptor.read(ByteBuffer.wrap(value));
                        if (!descriptor.name().equals("java.management") ||
                            !descriptor.requires().stream().map(r -> r.name()).collect(java.util.stream.Collectors.toSet()).equals(Set.of("java.base")))
                            throw new AssertionError("Unexpected module dependencies");
                    } else if (!Arrays.equals(value, Files.readAllBytes(classes.resolve(name.substring(17)))))
                        throw new AssertionError("Changed source class: " + name);
                    if (value.length < 8 || value[6] != 0 || value[7] != 61)
                        throw new AssertionError("Wrong class version: " + name);
                } else if (!name.startsWith("/packages") && !name.startsWith("/modules") && baseline.findLocation(name) == null)
                    throw new AssertionError("Unexpected image resource: " + name);
            }
        }
        if (!expected.equals(actual) || preserved < 6400)
            throw new AssertionError("Incomplete image");
        System.out.println("{\"status\":\"passed\",\"preservedResources\":" + preserved +
            ",\"managementClasses\":" + actual.size() + "}");
    }
}
