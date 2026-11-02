import java.nio.file.Files;
import java.nio.file.Path;

/** Calls the actual pinned upstream inference verifier, not a simulated verdict. */
public final class VerifierReference {
    private static native int verify(Class<?> type, int major);
    private static final class Loader extends ClassLoader {
        Class<?> load(byte[] bytes) { return defineClass(null, bytes, 0, bytes.length); }
    }
    public static void main(String[] args) throws Exception {
        System.load(Path.of(args[0]).toAbsolutePath().toString());
        if (args[1].equals("valid")) {
            int count = 0;
            for (String name : new String[]{"org.joml.Matrix4f", "org.joml.Vector3f",
                    "org.joml.Math", "org.joml.MemUtil"}) {
                Class<?> type = Class.forName(name, false, VerifierReference.class.getClassLoader());
                if (verify(type, 46) != 1) throw new AssertionError(name);
                count++;
            }
            System.out.println("actual-upstream-valid-classes=" + count);
        } else {
            Class<?> type = new Loader().load(Files.readAllBytes(Path.of(args[2])));
            int result = verify(type, 46);
            int expected = args[1].equals("valid-fixture") ? 1 : 0;
            if (result != expected) throw new AssertionError("verifier result=" + result);
            System.out.println("actual-upstream-" + args[1] + "=" + result);
        }
    }
}
