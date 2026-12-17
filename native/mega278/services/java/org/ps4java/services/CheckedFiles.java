/* AliLauncher — created and maintained by AliHashemYT.
 * 2.75: the launcher checks the files of Minecraft 1.20.1 at every start: both game jars, the libraries and all 3575 assets. Reading
 * and hashing them took 39 seconds on the PS4. A file that passed is now remembered with its size and time, and read again when
 * one of the two changes. This works only in the check at the start: the first job ends it, so installing, Repair and downloads
 * read every byte as before. */
package org.ps4java.services;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

final class CheckedFiles {
    private static boolean active = true, changed;
    private static Path shared; private static Map<String, String> known; private static long saved = System.nanoTime();
    private CheckedFiles() {}

    /** The "shared" folder that a file of the 1.20.1 installation lies in, or null. */
    private static Path folder(Path file) {
        for (Path d = file.getParent(); d != null; d = d.getParent()) {
            Path name = d.getFileName(); if (name == null || !name.toString().equals("shared")) continue;
            String first = d.relativize(file).getName(0).toString(); return first.equals("1.20.1") || first.equals("libraries") || first.equals("assets") ? d : null;
        }
        return null;
    }
    private static String state(Path file) throws IOException { return Files.size(file) + " " + Files.getLastModifiedTime(file, LinkOption.NOFOLLOW_LINKS).toMillis(); }

    static synchronized String hash(Path path, String algorithm) throws Exception {
        Path file = path.toAbsolutePath().normalize(), in = active ? folder(file) : null;
        if (in == null || !Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS)) return LauncherServicesWorker.hashFile(path, algorithm);
        if (!in.equals(shared)) { save(); shared = in; known = read(); }
        String name = algorithm + " " + in.relativize(file).toString().replace('\\', '/'), before = state(file), had = known.get(name);
        if (had != null && had.startsWith(before + " ")) return had.substring(before.length() + 1);
        String made = LauncherServicesWorker.hashFile(path, algorithm);
        if (before.equals(state(file))) { known.put(name, before + " " + made); changed = true; }
        if (System.nanoTime() - saved > 5000000000L) save(); // a start that is cut off goes on from here the next time
        return made;
    }

    /** A job begins. */
    static synchronized void end() { if (!active) return; save(); active = false; known = null; shared = null; }

    private static void save() {
        if (changed && shared != null) {
            StringBuilder b = new StringBuilder(); for (Map.Entry<String, String> e : known.entrySet()) b.append(e.getValue()).append(' ').append(e.getKey()).append('\n');
            try { LauncherServicesWorker.atomic(shared.resolve("checked-files.ini"), b.toString()); } catch (Exception full) { } // the next start reads the files again
        }
        changed = false; saved = System.nanoTime();
    }
    /** Lines of: size, time, hash, algorithm, name. Anything else is ignored. */
    private static Map<String, String> read() {
        Map<String, String> all = new LinkedHashMap<>(); Path list = shared.resolve("checked-files.ini");
        try {
            if (Files.isRegularFile(list, LinkOption.NOFOLLOW_LINKS) && Files.size(list) < 4 << 20)
                for (String l : new String(Files.readAllBytes(list), StandardCharsets.UTF_8).split("\n")) { String[] p = l.split(" ", 5); if (p.length == 5 && p[2].matches("[0-9a-f]{40,128}")) all.put(p[3] + " " + p[4], p[0] + " " + p[1] + " " + p[2]); }
        } catch (IOException unreadable) { all.clear(); }
        return all;
    }
    static synchronized void restart() { if (active) save(); active = true; known = null; shared = null; } // for the test: as after a new start
}
