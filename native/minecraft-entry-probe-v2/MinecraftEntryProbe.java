import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.net.URLClassLoader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Checks the unchanged official client up to rejection of absent required options.
 * No credentials, game arguments, user profile or authentication bypass is used.
 * The game JAR is a separately installed input, never part of this fixture JAR.
 */
public final class MinecraftEntryProbe {
    private static final long CLIENT_BYTES = 23028853L;
    private static final String CLIENT_SHA256 =
        "56b71336d2b4fdffd197f56595b0da93e32a946f78f382a299b8f4b92758bb0f";
    private static final String MAIN = "net.minecraft.client.main.Main";
    private static int checks;
    private static native boolean verifyClient(String filename);
    private static native void checkpoint(int phase);

    private static void check(boolean condition) {
        if (!condition) throw new AssertionError("Minecraft entry check " + (checks + 1));
        ++checks;
    }

    static boolean requiredOptions(Throwable problem) throws Exception {
        if (problem == null || !problem.getClass().getName().equals(
                "joptsimple.MissingRequiredOptionsException")) return false;
        Object value = problem.getClass().getMethod("options").invoke(problem);
        if (!(value instanceof List<?>)) return false;
        List<String> options = new ArrayList<>();
        for (Object option : (List<?>) value) {
            if (!(option instanceof String)) return false;
            options.add((String) option);
        }
        Collections.sort(options);
        return options.equals(List.of("accessToken", "version"));
    }

    public static int run(String filename) throws Exception {
        checks = 0;
        checkpoint(1);
        Path client = Path.of(filename).toRealPath();
        check(Files.isRegularFile(client) && Files.size(client) == CLIENT_BYTES);
        checkpoint(2);
        check(verifyClient(client.toString()));
        checkpoint(3);
        ClassLoader parent = MinecraftEntryProbe.class.getClassLoader();
        try {
            Class.forName(MAIN, false, parent);
            throw new AssertionError("Client class shadows isolated input");
        } catch (ClassNotFoundException expected) { ++checks; }
        checkpoint(4);
        try (URLClassLoader loader = new URLClassLoader(
                new java.net.URL[] { client.toUri().toURL() }, parent)) {
            Class<?> entry = Class.forName(MAIN, true, loader);
            check(entry.getClassLoader() == loader);
            check(Path.of(entry.getProtectionDomain().getCodeSource().getLocation().toURI())
                .toRealPath().equals(client));
            checkpoint(5);
            Method main = entry.getMethod("main", String[].class);
            check(main.getReturnType() == void.class
                && java.lang.reflect.Modifier.isStatic(main.getModifiers()));
            try {
                checkpoint(6);
                main.invoke(null, (Object) new String[] { "--help" });
                throw new AssertionError("Official Main unexpectedly returned");
            } catch (InvocationTargetException expected) {
                check(requiredOptions(expected.getCause()));
                checkpoint(7);
            }
        }
        ++checks; // The actual URL loader's close completed without exception.
        checkpoint(8);
        return checks;
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 1) throw new IllegalArgumentException("One client path required");
        System.out.println("MINECRAFT_ENTRY_RESULT " + run(args[0]));
    }
}
