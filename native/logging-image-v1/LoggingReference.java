import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.logging.*;

/** Bounded memory-only test of the source-built logging module. */
class LoggingReference {
    static int checks;
    static void check(boolean b) { checks++; if (!b) throw new AssertionError("logging reference"); }
    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.ROOT);
        check(Logger.class.getClassLoader() == null);
        check(Logger.class.getModule().getName().equals("java.logging"));
        check(Level.INFO.getLocalizedName().equals("INFO"));
        Locale.setDefault(Locale.FRENCH);
        check(Level.WARNING.getLocalizedName().equals("AVERTISSEMENT"));
        Locale.setDefault(Locale.ROOT);
        String config = "handlers=\n.level=ALL\njava.util.logging.SimpleFormatter.format=%5$s%6$s%n\n";
        LogManager.getLogManager().readConfiguration(new ByteArrayInputStream(config.getBytes(StandardCharsets.ISO_8859_1)));
        check(LogManager.getLogManager().getProperty(".level").equals("ALL"));
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        StreamHandler handler = new StreamHandler(bytes, new SimpleFormatter());
        handler.setLevel(Level.INFO);
        Logger logger = Logger.getLogger("ps4java.logging.reference");
        logger.setUseParentHandlers(false); logger.setLevel(Level.ALL); logger.addHandler(handler);
        check(LogManager.getLogManager().getLogger(logger.getName()) == logger);
        logger.log(Level.INFO, "PS4 Java {0}", 42); handler.flush();
        check(bytes.toString(StandardCharsets.UTF_8).strip().equals("PS4 Java 42"));
        int length = bytes.size(); logger.fine("filtered"); handler.flush(); check(bytes.size() == length);
        logger.setFilter(record -> false); logger.warning("filtered again"); handler.flush(); check(bytes.size() == length);
        handler.close(); logger.removeHandler(handler); check(logger.getHandlers().length == 0);
        check(System.getLogger("ps4java.system.logger") != null);
        LogManager.getLogManager().reset();
        System.out.println("{\"status\":\"passed\",\"checks\":" + checks + "}");
    }
}
