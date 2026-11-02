/* Verify actual source-built loader classes and every image resource. */
import java.lang.module.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.function.Function;
import jdk.internal.jimage.ImageReader;
import jdk.internal.module.Modules;

class ImageAndLoaderReference {
    static final String PREFIX = "jdk/internal/module/ModuleLoaderMap";
    static final Set<String> FAMILY = Set.of(PREFIX + ".class", PREFIX + "$Mapper.class", PREFIX + "$Modules.class");
    static final Set<String> METADATA = Set.of("/java.base/jdk/internal/module/SystemModulesMap.class",
        "/java.base/jdk/internal/module/SystemModules$all.class");
    static final Set<String> EXPECTED = Set.of("java.base", "java.management", "jdk.unsupported");
    static class ActualLoader extends ClassLoader {
        final Path directory;
        ActualLoader(Path directory) { super(ClassLoader.getSystemClassLoader()); this.directory = directory; }
        @Override protected Class<?> loadClass(String name, boolean resolve) throws ClassNotFoundException {
            if (!name.startsWith("jdk.internal.module.ModuleLoaderMap")) return super.loadClass(name, resolve);
            synchronized (getClassLoadingLock(name)) {
                Class<?> result = findLoadedClass(name);
                if (result == null) {
                    try {
                        byte[] bytes = Files.readAllBytes(directory.resolve(name.replace('.', '/') + ".class"));
                        result = defineClass(name, bytes, 0, bytes.length);
                    } catch (Exception e) { throw new ClassNotFoundException(name, e); }
                }
                if (resolve) resolveClass(result);
                return result;
            }
        }
    }
    static byte[] read(ImageReader reader, String name) throws Exception {
        var location = reader.findLocation(name);
        if (location == null) throw new AssertionError("Missing resource " + name);
        return reader.getResource(location);
    }
    static Set<String> entries(ImageReader reader) {
        Set<String> result = new TreeSet<>();
        for (String name : reader.getEntryNames())
            if (!name.startsWith("/packages") && !name.startsWith("/modules")) result.add(name);
        return result;
    }
    @SuppressWarnings("unchecked")
    static int verifyMapping(Path directory, boolean positive) throws Exception {
        Class<?> actual = Class.forName("jdk.internal.module.ModuleLoaderMap", true, new ActualLoader(directory));
        Set<String> boot = (Set<String>) actual.getMethod("bootModules").invoke(null);
        Set<String> platform = (Set<String>) actual.getMethod("platformModules").invoke(null);
        if (positive ? !boot.equals(EXPECTED) || !platform.isEmpty() : !boot.equals(Set.of("java.base")))
            throw new AssertionError("Wrong source-built module sets " + boot + "/" + platform);
        Configuration configuration = Configuration.empty().resolve(ModuleFinder.ofSystem(), ModuleFinder.of(), EXPECTED);
        Method factory = actual.getDeclaredMethod("mappingFunction", Configuration.class);
        factory.setAccessible(true);
        Function<String, ClassLoader> mapping = (Function<String, ClassLoader>) factory.invoke(null, configuration);
        int checks = 2;
        for (String module : EXPECTED) {
            ClassLoader expected = positive || module.equals("java.base") ? null : ClassLoader.getSystemClassLoader();
            if (mapping.apply(module) != expected) throw new AssertionError("Wrong actual mapping " + module);
            checks++;
        }
        if (!positive) {
            ModuleDescriptor descriptor = ModuleDescriptor.newModule("ps4java.mapping.rejection")
                .packages(Set.of("java.lang.management")).build();
            try {
                Modules.defineModule(new ClassLoader() {}, descriptor, null);
                throw new AssertionError("Native module definition accepted prohibited application package");
            } catch (IllegalArgumentException expected) {
                if (!expected.getMessage().contains("prohibited package name: java.lang.management")) throw expected;
                checks++;
            }
        }
        return checks;
    }
    public static void main(String[] args) throws Exception {
        Path classes = Path.of(args[2]);
        int preserved = 0, changed = 0, generated = 0, management = 0;
        try (ImageReader image = ImageReader.open(Path.of(args[0]));
             ImageReader baseline = ImageReader.open(Path.of(args[1]))) {
            Set<String> imageEntries = entries(image), baselineEntries = entries(baseline);
            if (!imageEntries.equals(baselineEntries)) throw new AssertionError("Added/removed image resources");
            if (!Set.of(image.getModuleNames()).equals(EXPECTED)) throw new AssertionError("Wrong module names");
            for (String name : baselineEntries) {
                byte[] actual = read(image, name), old = read(baseline, name);
                String local = name.startsWith("/java.base/") ? name.substring(11) : "";
                if (FAMILY.contains(local)) {
                    if (!Arrays.equals(actual, Files.readAllBytes(classes.resolve(local))))
                        throw new AssertionError("Image contains another loader class " + name);
                    if (!Arrays.equals(actual, old)) changed++;
                } else if (METADATA.contains(name)) {
                    if ((((actual[6] & 255) << 8) | (actual[7] & 255)) != 52)
                        throw new AssertionError("Unexpected jlink metadata class version");
                    generated++;
                } else {
                    if (!Arrays.equals(actual, old)) throw new AssertionError("Unexpected changed image resource " + name);
                    preserved++;
                }
                if (name.startsWith("/java.management/")) management++;
            }
        }
        if (changed == 0 || generated != 2 || management != 479 || preserved < 6900)
            throw new AssertionError("Incomplete image preservation audit");
        int mappingChecks = verifyMapping(classes, true) + verifyMapping(Path.of(args[3]), false);
        System.out.println("{\"status\":\"passed\",\"preservedResources\":" + preserved +
            ",\"changedLoaderClasses\":" + changed + ",\"jlinkMetadataClasses\":" + generated +
            ",\"managementClassesPreserved\":" + management + ",\"actualMappingChecks\":" + mappingChecks +
            ",\"bootModules\":[\"java.base\",\"java.management\",\"jdk.unsupported\"],\"platformModules\":[]}");
    }
}
