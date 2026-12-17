package org.ps4java.services;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.stream.*;
import org.ps4java.auth.AccountSession;

/** AliLauncher, created and maintained by AliHashemYT. 2.83 on the PC: the sign-in of a new PS4 downloads nothing, and the real
 * files of 1.20.1 and 26.3 come from Mojang when they are asked for. usage: folder, package files, versions.
 * 26.3 is not in the usual list: Mojang changed its description in December 2026 and the launcher refuses one it does not know. */
public final class Needed283 {
    static int checks; static Path root;
    static void check(boolean ok, String what) { checks++; if (!ok) throw new AssertionError(what); }
    static final class Screen implements AccountSession.Ui {
        final List<String> said = new ArrayList<>();
        public void display(String a, String b, String c) {}
        public boolean pollCancel() { return false; }
        public void stage(String s) { said.add(s); }
    }
    interface Step { void go(AccountSession.Ui ui) throws Exception; }
    static Map<String, Step> steps() {
        Map<String, Step> all = new LinkedHashMap<>(); String r = root.toString();
        all.put("1.20.1", ui -> OfficialGameInstall.ensure(r, ui)); all.put("26.3", ui -> Official263Install.ensure(r, ui)); all.put("26.4", ui -> Official25Install.ensure(r, ui)); return all;
    }
    static String outcome(Step s) { Screen ui = new Screen(); try { s.go(ui); return "nothing" + ui.said; } catch (Throwable e) { return String.valueOf(e); } }
    static long files() throws IOException { try (Stream<Path> s = Files.walk(root.getParent())) { return s.filter(Files::isRegularFile).count(); } }
    static void game(String id, String mc) throws IOException { Path p = Files.createDirectories(root.resolve("instances/" + id)); Files.writeString(p.resolve("instance.ini"), "schema=2\nid=" + id + "\nminecraft=" + mc + "\nloader=vanilla\n"); }
    static Object job(String action, String version) throws Exception {
        Path job = Files.createDirectories(root.resolve("jobs/n" + System.nanoTime())); LauncherServicesWorker w = new LauncherServicesWorker(root, job, AddContent283::load); List<Long> seen = new ArrayList<>(); long[] total = {0};
        w.observer = (phase, at, all) -> { if (phase.equals("download")) { check(seen.isEmpty() || at >= seen.get(seen.size() - 1) - 2000000 || all != total[0], "the number goes back " + at); seen.add(at); total[0] = all; } };
        long began = System.nanoTime(); Object o = w.dispatch(Json.map("schema", 1, "action", action, "version", version));
        System.out.println(version + ": " + seen.size() + " steps, " + (seen.isEmpty() ? 0 : seen.get(seen.size() - 1) / 1048576) + " of " + total[0] / 1048576 + " MB, " + (System.nanoTime() - began) / 1000000000L + " s");
        if (!seen.isEmpty()) check(seen.get(seen.size() - 1) >= total[0] * 97 / 100, "it ends at the end"); return o;
    }
    public static void main(String[] a) throws Exception {
        root = Path.of(a[0]).toAbsolutePath().resolve("launcher/v1"); Files.createDirectories(root); Places.APP = Path.of(a[1]); Places.PORT25 = root.resolveSibling("port25/content"); Places.ASSETS25 = root.resolveSibling("port263/content/assets");
        for (Map.Entry<String, Step> s : steps().entrySet()) check(outcome(s.getValue()).equals("nothing[]"), s.getKey() + " new PS4: " + outcome(s.getValue()));
        Files.createDirectories(root.resolve("instances")); game("i-other", "1.8.9"); Files.createDirectories(root.resolve("instances/i-broken"));
        for (Map.Entry<String, Step> s : steps().entrySet()) check(outcome(s.getValue()).equals("nothing[]"), s.getKey() + " other games"); check(files() == 1, "nothing was written");
        // A game of it: the sign-in goes for it, which needs the account.
        for (Map.Entry<String, Step> s : steps().entrySet()) { game("i-x", s.getKey()); String said = outcome(s.getValue()); check(!said.startsWith("nothing"), s.getKey() + " has a game: " + said); for (Map.Entry<String, Step> t : steps().entrySet()) if (t != s && !t.getKey().equals(s.getKey())) check(outcome(t.getValue()).equals("nothing[]"), "only that one"); }
        VersionCatalog.owned = () -> false; for (String v : new String[]{"1.20.1", "26.3", "26.4"}) try { job("game.install", v); throw new AssertionError("no account"); } catch (IOException e) { check(e.getMessage().startsWith("Sign in"), e.getMessage()); }
        VersionCatalog.owned = () -> true;
        List<String> wanted = Arrays.asList(a[2].split(",")); for (String v : wanted) { job("game.install", v); long n = files(); job("game.install", v); check(files() <= n + 4, "again: nothing new"); }
        if (wanted.contains("26.4")) check(Files.isRegularFile(Places.PORT25.resolve("versions/26.4/game25-receipt.ini")) && Official25Install.installed("26.4", true), "26.4");
        if (wanted.contains("26.3")) check(Files.isRegularFile(Places.ASSETS25.resolveSibling("installed.json")), "26.3");
        if (!wanted.contains("1.20.1")) { System.out.println("NEEDED283_PASSED " + checks); return; }
        check(Files.size(root.resolve("shared/1.20.1/launch.properties")) > 1000 && Files.size(root.resolve("shared/1.20.1/minecraft-1.20.1-orbis-official.jar")) > 20000000, "1.20.1"); OfficialGameInstall.verify(root);
        // A damaged file is repaired by the same button.
        Path jar; try (Stream<Path> s = Files.walk(root.resolve("shared/libraries"))) { jar = s.filter(p -> p.toString().endsWith(".jar")).findFirst().get(); } byte[] good = Files.readAllBytes(jar); Files.write(jar, new byte[]{1}); job("game.install", "1.20.1"); check(Arrays.equals(good, Files.readAllBytes(jar)), "repaired");
        System.out.println("NEEDED283_PASSED " + checks);
    }
}
