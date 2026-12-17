package org.ps4java.services;

import java.io.IOException;
import java.nio.file.*;

/** AliLauncher, created and maintained by AliHashemYT. 2.83: which Minecraft versions the games on this PS4 need. A version without a
 * game is not downloaded at sign-in any more; the launcher gets it when somebody makes a game of it or presses PLAY. */
final class Needed {
    private Needed() {}
    static boolean there(Path p) { return Files.isRegularFile(p, LinkOption.NOFOLLOW_LINKS); }
    static boolean game(Path root, String version) {
        try (DirectoryStream<Path> all = Files.newDirectoryStream(root.resolve("instances"))) {
            for (Path p : all) {
                Path about = p.resolve("instance.ini");
                try { if (there(about) && version.equals(LauncherServicesWorker.properties(about).getProperty("minecraft"))) return true; }
                catch (Exception unreadable) { System.err.println("NEEDED_GAME_UNREADABLE"); }
            }
        } catch (IOException none) { return false; }
        return false;
    }
}
