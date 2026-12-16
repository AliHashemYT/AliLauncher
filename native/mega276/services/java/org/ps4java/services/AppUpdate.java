/* AliLauncher — created and maintained by AliHashemYT.
 * 2.74: looks whether the GitHub page of the project has a newer release. It only tells the player; packages are still
 * installed by hand. */
package org.ps4java.services;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;

final class AppUpdate {
    static final String VERSION = "2.76", LATEST = "https://api.github.com/repos/AliHashemYT/AliLauncher/releases/latest",
            PAGE = "https://github.com/AliHashemYT/AliLauncher/releases/";
    private AppUpdate() {}

    static Object check(LauncherServicesWorker w, Map<String, Object> q) throws Exception {
        boolean quiet = Json.flag(q, "quiet", false); Map<String, Object> release;
        try { release = Json.object(w.get(LATEST)); }
        catch (LauncherServicesWorker.NetworkProblem p) {
            if (p.status == 404) return none("No public release on GitHub yet. You have version " + VERSION + ".");
            if (quiet) return none(""); throw p;
        }
        String tag = Json.text(release, "tag_name", ""), page = Json.text(release, "html_url", ""), version = version(tag);
        if (version.isEmpty() || !newer(version, VERSION)) return none("You have the newest version (" + VERSION + ").");
        if (!page.startsWith(PAGE) || page.length() > 300) page = PAGE + "latest";
        Path stamp = w.rootDirectory().resolve("update-seen.ini");
        if (quiet) {
            if (Files.isRegularFile(stamp, LinkOption.NOFOLLOW_LINKS) && Files.readString(stamp).trim().equals(version)) return none("");
            LauncherServicesWorker.atomic(stamp, version + "\n");
        }
        return Json.map("rows", CrashReport.rows(page, "AliLauncher " + version + " is out",
                "You have version " + VERSION + ". Scan the code to get the new package from GitHub, then install it like this one. Your games and worlds stay."), "message", "A new version is out");
    }
    static Object none(String message) { return Json.map("rows", new ArrayList<Object>(), "message", message); }
    static String version(String tag) { Matcher m = Pattern.compile("(?:^|[^0-9.])([0-9]{1,4}(?:\\.[0-9]{1,4}){1,3})(?![0-9.])").matcher(tag); return m.find() ? m.group(1) : ""; }
    static boolean newer(String a, String b) {
        String[] x = a.split("\\."), y = b.split("\\.");
        for (int i = 0; i < Math.max(x.length, y.length); i++) {
            int n = i < x.length ? Integer.parseInt(x[i]) : 0, m = i < y.length ? Integer.parseInt(y[i]) : 0; if (n != m) return n > m;
        }
        return false;
    }
}
