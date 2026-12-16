/* AliLauncher — created and maintained by AliHashemYT.
 * 2.67: options.txt limits applied at every 26.x launch (after GameDistances).
 *  - realmsNotifications:false. On the title screen Realms polls every 10 s over HTTPS, and every new
 *    HTTPS connection starts a short-lived JDK thread (HandshakeCompletedNotify-Thread).
 *  - renderDistance at most 12 and simulationDistance at most 8. The 2.66 crash came 15 s after render
 *    distance went from 8 to 18. Lower values the player chose are kept.
 *  - 2.74: inactivityFpsLimit:"minimized". With "afk" Minecraft drops to 30 FPS after a minute without input and to 10 later,
 *    which looks like a slow console; a PS4 game is never minimized.
 * Only these lines change; the file is replaced whole (temporary file, one rename). Never stops the game. */
package org.alilauncher.port263;

import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.ArrayList;
import java.util.List;

public final class OptionsGuard {
    static final int MAX_RENDER = 12, MAX_SIMULATION = 8;
    private OptionsGuard() {}

    public static void apply(Path game) {
        try { System.out.println("ALI267 options: " + change(game.resolve("options.txt"))); }
        catch (Exception failure) { System.out.println("ALI267 options: unchanged (" + failure + ")"); }
    }

    static String change(Path options) throws Exception {
        if (!Files.isRegularFile(options, LinkOption.NOFOLLOW_LINKS) || Files.size(options) > (1 << 20)) return "no plain options.txt";
        List<String> lines = new ArrayList<>(Files.readAllLines(options, StandardCharsets.UTF_8));
        List<String> done = new ArrayList<>();
        boolean realms = false;
        for (int i = 0; i < lines.size(); i++) {
            String l = lines.get(i);
            if (l.startsWith("realmsNotifications:")) {
                realms = true;
                if (!l.equals("realmsNotifications:false")) { lines.set(i, "realmsNotifications:false"); done.add("realms off"); }
            } else if (l.equals("inactivityFpsLimit:\"afk\"")) { lines.set(i, "inactivityFpsLimit:\"minimized\""); done.add("no AFK limit"); }
            else if (l.startsWith("renderDistance:")) clamp(lines, i, "renderDistance:", MAX_RENDER, done);
            else if (l.startsWith("simulationDistance:")) clamp(lines, i, "simulationDistance:", MAX_SIMULATION, done);
        }
        if (!realms) { lines.add("realmsNotifications:false"); done.add("realms off"); }
        if (done.isEmpty()) return "within limits";
        Path temporary = options.resolveSibling("options.txt.ali-tmp");
        Files.deleteIfExists(temporary);
        Files.writeString(temporary, String.join("\n", lines) + "\n", StandardCharsets.UTF_8, StandardOpenOption.CREATE_NEW);
        Files.move(temporary, options, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        return String.join(", ", done);
    }

    private static void clamp(List<String> lines, int i, String key, int max, List<String> done) {
        try {
            int value = Integer.parseInt(lines.get(i).substring(key.length()).trim());
            if (value > max) { lines.set(i, key + max); done.add(key + value + "->" + max); }
        } catch (NumberFormatException ignored) {}
    }
}
