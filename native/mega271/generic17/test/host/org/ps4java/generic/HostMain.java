/* AliLauncher, created and maintained by AliHashemYT. PC tests only: the production GenericGame with a PC in place of
 * the console's native parts. Arguments: root, packaged generic17 folder, round (play, sigterm, title). */
package org.ps4java.generic;

import java.io.*;
import java.nio.file.*;
import org.lwjgl.glfw.GLFW;
import org.ps4java.auth.*;

public final class HostMain {
    public static void main(String[] a) throws Throwable {
        Path root = Path.of(a[0]), packaged = Path.of(a[1]);
        // The console binds its native code before the game starts; here the official Windows libraries are loaded.
        org.lwjgl.system.Platform.get();
        org.lwjgl.opengl.GL.create();
        GLFW.glfwGetVersionString();
        System.setProperty("os.name", "Orbis");
        round(a[2]);
        GenericGame.Platform pc = new GenericGame.Platform() {
            public Path root() { return root; }
            public Path packaged() { return packaged; }
            public LaunchIdentity identity() { return HostIdentity.create(); }
            public OutputStream log(String name, Path game) throws IOException { return new FileOutputStream(name); }
            public void checkpoint(int phase) { System.out.println("HOST checkpoint " + phase); }
            public boolean terminated() { return HostInput.sigterm; }
            public AutoCloseable graphics() { return () -> {}; }
            public AutoCloseable audio() { return () -> {}; }
            public GenericPad pad() { return new GenericPad(HostInput.source()); }
        };
        int code = GenericGame.run(pc, a[3]);
        System.out.println("HOST run returned " + code);
        System.exit(code);
    }

    /** Places are for 1280x720 with the automatic interface size (3); they are the same in all these versions unless noted. */
    private static void round(String name) {
        int minor = Integer.getInteger("host.minor"), patch = Integer.getInteger("host.patch");
        HostInput.title(240_000);
        HostInput.waitFor(1500);
        HostInput.shot("1-title");
        if (name.equals("title")) { HostInput.run("quit", () -> HostInput.sigterm = true); return; }
        HostInput.click(640, 354);          // Singleplayer
        HostInput.waitFor(1500);
        HostInput.shot("2-worlds");
        HostInput.click(876, 594);          // Create New World; newer versions are there already
        HostInput.waitFor(1500);
        HostInput.shot("3-create");
        HostInput.click(399, 666);          // Create New World
        HostInput.playing(240_000);
        HostInput.waitFor(5000);
        HostInput.shot("4-world");
        HostInput.walk(6000, 0.25f);
        HostInput.hold(GLFW.GLFW_GAMEPAD_BUTTON_A, GLFW.GLFW_KEY_SPACE, 700);
        HostInput.hit(4000);
        HostInput.walk(6000, -0.3f);
        HostInput.shot("5-walked");
        HostInput.hold(GLFW.GLFW_GAMEPAD_BUTTON_Y, GLFW.GLFW_KEY_E, 120);
        HostInput.waitFor(1500);
        HostInput.shot("6-inventory");
        HostInput.hold(GLFW.GLFW_GAMEPAD_BUTTON_Y, GLFW.GLFW_KEY_E, 120);
        HostInput.walk(8000, 0.15f);
        HostInput.waitFor(14000);
        HostInput.shot("7-after-45s");
        if (name.equals("sigterm")) { HostInput.run("SIGTERM", () -> HostInput.sigterm = true); return; }
        HostInput.hold(GLFW.GLFW_GAMEPAD_BUTTON_START, GLFW.GLFW_KEY_ESCAPE, 120);
        HostInput.waitFor(1000);
        HostInput.shot("8-menu");
        HostInput.click(640, Integer.getInteger("host.quit.y", 522));  // Save and Quit to Title
        HostInput.title(60_000);
        HostInput.shot("9-title-again");
        for (int n = 0; n < 6; n++) { HostInput.click(792, 606); HostInput.waitFor(10_000); } // Quit Game; the world may still be saved
        HostInput.run("the Quit button did nothing", () -> { throw new IllegalStateException(); });
    }
}
