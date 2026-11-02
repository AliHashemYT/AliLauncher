/* PC build-time validation. This does not execute candidate Java classes. */
import java.nio.file.*;
import java.util.*;
import java.util.zip.ZipFile;
import jdk.internal.jimage.ImageReader;
import jdk.internal.jimage.ImageLocation;

class ImageVerifier {
    public static void main(String[] args) throws Exception {
        Path modules = Path.of(args[0]);
        Path classes = Path.of(args[1]);
        int checked = 0;
        int moduleDescriptors = 0;
        try (ImageReader reader = ImageReader.open(modules); ZipFile jmod = new ZipFile(args[2])) {
            try (var files = Files.walk(classes)) {
                for (Path file : files.filter(p -> p.toString().endsWith(".class")).sorted().toList()) {
                    String name = classes.relativize(file).toString().replace('\\', '/');
                    ImageLocation location = reader.findLocation("java.base", name);
                    if (location == null) throw new AssertionError("Missing generated class: " + name);
                    byte[] actual = reader.getResource(location);
                    byte[] expected = Files.readAllBytes(file);
                    if (name.equals("module-info.class")) {
                        // jmod adds the declared module version and BSD target
                        // attributes to the source-compiled module descriptor.
                        expected = jmod.getInputStream(jmod.getEntry("classes/module-info.class")).readAllBytes();
                        moduleDescriptors++;
                    }
                    if (!Arrays.equals(actual, expected)) throw new AssertionError("Image bytes differ: " + name);
                    if (actual.length < 8 || actual[0] != (byte)0xca || actual[1] != (byte)0xfe ||
                        actual[2] != (byte)0xba || actual[3] != (byte)0xbe ||
                        actual[6] != 0 || actual[7] != 69) throw new AssertionError("Invalid Java 25 class header: " + name);
                    checked++;
                }
            }
            String[] required = {
                "java/lang/Object.class", "java/lang/Class.class", "java/lang/String.class", "java/lang/System.class",
                "java/lang/Thread.class", "java/lang/ClassLoader.class", "java/lang/Throwable.class",
                "java/lang/invoke/MethodHandle.class", "java/lang/invoke/VarHandle.class",
                "jdk/internal/misc/Unsafe.class", "jdk/internal/misc/VM.class", "jdk/internal/util/SystemProps.class", "jdk/internal/loader/BootLoader.class",
                "jdk/internal/module/ModuleBootstrap.class", "java/lang/VersionProps.class", "java/lang/CharacterData00.class",
                "java/nio/ByteBuffer.class", "java/nio/DirectByteBuffer.class", "java/io/UnixFileSystem.class",
                "sun/nio/fs/BsdFileSystemProvider.class", "sun/nio/ch/KQueueSelectorProvider.class", "module-info.class"
            };
            for (String name : required) {
                if (reader.findLocation("java.base", name) == null) throw new AssertionError("Missing bootstrap/BSD class: " + name);
            }
            String[] forbidden = {"java/io/WinNTFileSystem.class", "sun/nio/fs/WindowsFileSystemProvider.class", "sun/nio/ch/WindowsSelectorProvider.class"};
            for (String name : forbidden) {
                if (reader.findLocation("java.base", name) != null) throw new AssertionError("Unexpected Windows class: " + name);
            }
            System.out.printf("{\"status\":\"passed\",\"imageClassByteComparisons\":%d,\"java25Headers\":%d,\"jmodAugmentedModuleDescriptors\":%d,\"requiredBootstrapAndBsdClasses\":%d,\"windowsClassesAbsent\":%d,\"candidateClassesExecuted\":false}%n",
                              checked, checked, moduleDescriptors, required.length, forbidden.length);
        }
    }
}
