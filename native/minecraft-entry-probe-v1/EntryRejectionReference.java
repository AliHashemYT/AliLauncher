import java.util.List;
import joptsimple.OptionParser;
import joptsimple.OptionException;

/** Exercise actual jopt-simple exceptions; never invoke Minecraft here. */
public final class EntryRejectionReference {
    public static void main(String[] ignored) throws Exception {
        int checks = 0;
        if (MinecraftEntryProbe.requiredOptions(null)) throw new AssertionError(); ++checks;
        if (MinecraftEntryProbe.requiredOptions(new IllegalStateException("accessToken version")))
            throw new AssertionError(); ++checks;
        for (int mode = 0; mode < 4; ++mode) {
            OptionParser parser = new OptionParser();
            parser.accepts("accessToken").withRequiredArg().required();
            parser.accepts("version").withRequiredArg().required();
            if (mode == 3) parser.accepts("extra").withRequiredArg().required();
            String[] arguments = mode == 1 ? new String[] { "--version", "1.20.1" }
                : mode == 2 ? new String[] { "--accessToken", "reference-only" }
                : new String[0];
            try { parser.parse(arguments); throw new AssertionError(); }
            catch (OptionException failure) {
                if (MinecraftEntryProbe.requiredOptions(failure) != (mode == 0))
                    throw new AssertionError();
                ++checks;
            }
        }
        System.out.println("ENTRY_REJECTION_RESULT " + checks);
    }
}
