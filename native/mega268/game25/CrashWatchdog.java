/* AliLauncher — created and maintained by AliHashemYT.
 * 2.66: if Minecraft has written a crash report and is still running 90 seconds later, end the game
 * process so the PS4 returns to the launcher.
 *
 * A 2.65 run ran out of native threads, wrote its crash report, then hung for two hours in
 * "Saving worlds" (its saving needs new IO threads that could not start). Normal exits never write
 * a crash report, so this only acts after a crash. Worlds are not touched; the crash report stays. */
package org.alilauncher.port263;

import java.io.File;

public final class CrashWatchdog implements Runnable {
    static final long POLL_MS = 5_000, GRACE_MS = 90_000;
    private final File reports;
    private final long started = System.currentTimeMillis();
    private CrashWatchdog(File reports) { this.reports = reports; }

    public static void start(java.nio.file.Path game) {
        try {
            Thread t = new Thread(new CrashWatchdog(game.resolve("crash-reports").toFile()), "AliLauncher crash watchdog");
            t.setDaemon(true);
            t.start();
        } catch (Throwable failure) {
            System.out.println("ALI266 crash watchdog not started: " + failure);
        }
    }

    /* A crash report written after this game started, or null. */
    File newReport() {
        File[] list = reports.listFiles((dir, name) -> name.startsWith("crash-") && name.endsWith(".txt"));
        if (list == null) return null;
        for (File f : list) if (f.lastModified() >= started - 2_000) return f;
        return null;
    }

    @Override public void run() {
        try {
            File report;
            while ((report = newReport()) == null) Thread.sleep(POLL_MS);
            System.out.println("ALI266 crash watchdog: " + report.getName() + " written; ending the game in " + GRACE_MS / 1000 + " s if it is still running");
            System.out.flush();
            Thread.sleep(GRACE_MS);
            System.out.println("ALI266 crash watchdog: game did not exit after its crash; returning to the launcher");
            System.out.flush();
            Runtime.getRuntime().halt(70);
        } catch (Throwable failure) {
            System.out.println("ALI266 crash watchdog stopped: " + failure);
        }
    }
}
