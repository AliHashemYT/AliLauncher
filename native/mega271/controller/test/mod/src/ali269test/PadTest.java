/* AliLauncher - created and maintained by AliHashemYT. PC test driver, never shipped: a client mod that runs
 * real Minecraft 26.4 + Controlify through the controller link with a virtual DualShock 4. */
package ali269test;

import dev.isxander.controlify.api.ControlifyApi;
import dev.isxander.controlify.api.InputMode;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.components.AbstractWidget;
import net.minecraft.client.gui.components.events.*;
import net.minecraft.client.gui.screens.*;
import org.lwjgl.sdl.*;

import java.util.concurrent.Callable;

public final class PadTest implements net.fabricmc.api.ClientModInitializer {
    static int checks, failed;
    static final VirtualPad pad = new VirtualPad();
    static void ok(boolean c, String what) { checks++; if (!c) failed++; System.out.println("PADTEST " + (c ? "ok " : "FAIL ") + what); }
    static void say(String s) { System.out.println("PADTEST " + s); }

    @Override public void onInitializeClient() {
        Thread t = new Thread(() -> {
            try { run(); } catch (Throwable e) { failed++; say("FAIL exception " + e); e.printStackTrace(); }
            say("RESULT " + (failed == 0 ? "ok" : "FAILED") + " checks=" + checks + " failed=" + failed);
            Minecraft.getInstance().execute(() -> Minecraft.getInstance().stop());
        }, "pad test");
        t.setDaemon(true);
        t.start();
    }

    static Minecraft mc() { return Minecraft.getInstance(); }
    static <T> T on(Callable<T> c) throws Exception {
        return mc().submit(() -> { try { return c.call(); } catch (Exception e) { throw new RuntimeException(e); } }).get();
    }
    static void act(Runnable r) throws Exception { on(() -> { r.run(); return null; }); }
    static boolean until(int seconds, Callable<Boolean> c) throws Exception {
        for (long end = System.currentTimeMillis() + seconds * 1000L; System.currentTimeMillis() < end; Thread.sleep(100)) if (on(c)) return true;
        return false;
    }
    static String screen() throws Exception { return on(() -> mc().gui.screen() == null ? "none" : mc().gui.screen().getClass().getSimpleName()); }
    static String focus() throws Exception {
        return on(() -> {
            GuiEventListener f = mc().gui.screen();
            while (f instanceof ContainerEventHandler c && c.getFocused() != null) f = c.getFocused();
            return f == mc().gui.screen() ? "nothing" : f instanceof AbstractWidget w ? w.getMessage().getString() : String.valueOf(f);
        });
    }
    /** SDL reads the pad's state once per frame, so the button stays down until a frame has seen it, however slow. */
    static void press(int button) throws Exception {
        act(() -> pad.button(button, true));
        until(10, () -> SDLGamepad.SDL_GetGamepadButton(SDLGamepad.SDL_GetGamepadFromID(pad.id), button));
        Thread.sleep(120); act(() -> pad.button(button, false));
        until(10, () -> !SDLGamepad.SDL_GetGamepadButton(SDLGamepad.SDL_GetGamepadFromID(pad.id), button)); Thread.sleep(350);
    }
    static void shot(String name) throws Exception { act(() -> Screenshot.grab(mc().gameDirectory, name, mc().gameRenderer.mainRenderTarget(), 1, m -> say("picture " + m.getString()))); Thread.sleep(400); }
    static String hint(String n) throws Exception { return on(() -> String.valueOf(SDLHints.SDL_GetHint(n))); }
    static void key(int scancode, int key, boolean down) {
        try (SDL_Event e = SDL_Event.calloc()) {
            e.key().type(down ? SDLEvents.SDL_EVENT_KEY_DOWN : SDLEvents.SDL_EVENT_KEY_UP).timestamp(SDLTimer.SDL_GetTicksNS())
                .windowID(SDLVideo.SDL_GetWindowID(mc().getWindow().handle())).which(1).scancode(scancode).key(key).down(down);
            SDLEvents.SDL_PushEvent(e);
        }
    }
    static void mouse(float x, float y) {
        try (SDL_Event e = SDL_Event.calloc()) {
            e.motion().type(SDLEvents.SDL_EVENT_MOUSE_MOTION).timestamp(SDLTimer.SDL_GetTicksNS())
                .windowID(SDLVideo.SDL_GetWindowID(mc().getWindow().handle())).which(1).x(x).y(y).xrel(5).yrel(5);
            SDLEvents.SDL_PushEvent(e);
        }
    }

    static void run() throws Exception {
        while (mc() == null || !mc().isRunning()) Thread.sleep(200);
        ok(until(120, () -> mc().gui.screen() != null && mc().gui.overlay() == null), "the game reached a screen");
        say("screen " + screen());
        if (Boolean.getBoolean("alilauncher.padlink.needHandover")) {
            Thread.sleep(3000);
            ok(on(() -> (SDLInit.SDL_WasInit(0) & 0x2200) == 0 && SDLHints.SDL_GetHint("ALILAUNCHER_PAD_OWNER") == null), "old game25.bin: Minecraft's SDL is left as it was, the game runs");
            return;
        }
        ok(until(20, () -> (SDLInit.SDL_WasInit(0x2200) & 0x2200) == 0x2200), "Controlify started SDL's joystick and gamepad parts");
        int subsystems = on(() -> SDLInit.SDL_WasInit(0));
        ok((subsystems & 0x20) != 0 && (subsystems & 0x10) == 0, "video still runs, SDL audio was not started (0x" + Integer.toHexString(subsystems) + ")");
        int before = on(() -> ControlifyApi.get().getConnectedControllers().size());
        act(pad::attach);
        ok(until(10, () -> ControlifyApi.get().getConnectedControllers().size() == before + 1), "the pad plugged in later is discovered");
        Thread.sleep(2000);
        ok(until(10, () -> ControlifyApi.get().getCurrentController().isPresent()), "Controlify uses it");
        var c = on(() -> ControlifyApi.get().getCurrentController().orElseThrow());
        say("controller name=\"" + c.name() + "\" driverName=\"" + c.driverReportedName() + "\" type=" + c.typeId() + " uid=" + c.uid());
        ok(c.typeId().toString().equals("controlify:dualshock4"), "identified as a DualShock 4 (its glyphs)");
        ok(on(() -> SDLGamepad.SDL_GetGamepadTypeForID(pad.id)) == SDLGamepad.SDL_GAMEPAD_TYPE_PS4, "SDL type is PS4");
        ok(hint("ALILAUNCHER_PAD_OWNER").equals("1"), "the console is told that Controlify has the pad");
        say("screen after connecting " + screen());
        if (screen().equals("AccessibilityOnboardingScreen")) {  // a new instance: leave the welcome screen with the pad only
            shot("pad-0-welcome.png");
            for (int i = 0; i < 12 && !focus().equals("Continue"); i++) press(VirtualPad.DOWN);
            say("welcome screen focus: " + focus());
            press(VirtualPad.SOUTH);
        }
        ok(until(10, () -> mc().gui.screen() instanceof TitleScreen), "title screen, reached with the pad");
        Thread.sleep(1500);
        shot("pad-1-title.png");

        String f0 = focus(); press(VirtualPad.DOWN); String f1 = focus(); press(VirtualPad.DOWN); String f2 = focus();
        say("focus: " + f0 + " -> " + f1 + " -> " + f2);
        ok(!f1.equals("nothing") && !f2.equals(f1), "D-pad down moves the focus");
        ok(on(() -> ControlifyApi.get().currentInputMode()) == InputMode.CONTROLLER, "input mode is CONTROLLER");
        shot("pad-2-focus.png");
        press(VirtualPad.UP); say("focus after D-pad up: " + focus());
        press(VirtualPad.SOUTH); Thread.sleep(1500);
        String opened = screen();
        ok(!opened.equals("TitleScreen") && !opened.equals("none"), "Cross activates the focused button: " + opened);
        shot("pad-3-opened.png");
        press(VirtualPad.EAST); Thread.sleep(800);
        ok(screen().equals("TitleScreen"), "Circle goes back");

        act(() -> mouse(123, 77)); Thread.sleep(300);
        ok(on(() -> Math.abs(mc().mouseHandler.getScaledXPos(mc().getWindow()) - net.minecraft.client.MouseHandler.getScaledXPos(mc().getWindow(), 123)) < 1
            && Math.abs(mc().mouseHandler.getScaledYPos(mc().getWindow()) - net.minecraft.client.MouseHandler.getScaledYPos(mc().getWindow(), 77)) < 1), "a mouse event still reaches Minecraft");
        Thread.sleep(600);
        String k0 = focus(); act(() -> { key(43, 9, true); key(43, 9, false); }); Thread.sleep(400);
        String k1 = focus(); ok(!k1.equals(k0), "a keyboard event (Tab) still reaches Minecraft: " + k0 + " -> " + k1);
        ok(on(() -> ControlifyApi.get().currentInputMode()) == InputMode.KEYBOARD_MOUSE, "input mode follows the keyboard");
        Thread.sleep(600);
        press(VirtualPad.DOWN);
        ok(on(() -> ControlifyApi.get().currentInputMode()) == InputMode.CONTROLLER, "and goes back to the controller");

        world();

        act(pad::detach);
        ok(until(10, () -> ControlifyApi.get().getConnectedControllers().size() == before), "unplugging removes the controller");
        Thread.sleep(300);
        ok(before > 0 || hint("ALILAUNCHER_PAD_OWNER").equals("0"), "the pad is handed back to AliLauncher's own controls");
        say("screen after unplugging " + screen());
        act(pad::attach);
        ok(until(10, () -> ControlifyApi.get().getCurrentController().isPresent()), "plugging it in again works");
        Thread.sleep(300);
        ok(hint("ALILAUNCHER_PAD_OWNER").equals("1"), "and Controlify has it again");
        ok(on(() -> SDLInit.SDL_WasInit(0x20)) != 0, "SDL was never shut down");
    }

    static boolean focusOn(String text) throws Exception {
        return on(() -> {
            for (GuiEventListener g : mc().gui.screen().children()) if (g instanceof AbstractWidget w && w.getMessage().getString().equals(text)) { mc().gui.screen().setFocused(g); return true; }
            return false;
        });
    }

    /** A new world, then walking, looking, the pause menu and jumping with the pad only. */
    static void world() throws Exception {
        act(() -> mc().gui.setScreen(new TitleScreen())); Thread.sleep(1000);
        ok(focusOn("Singleplayer"), "Singleplayer button"); press(VirtualPad.SOUTH);
        ok(until(20, () -> mc().gui.screen() != null && mc().gui.screen().getClass().getSimpleName().equals("CreateWorldScreen")), "create world screen: " + screen());
        Thread.sleep(1000);
        ok(focusOn("Create New World"), "Create New World button"); press(VirtualPad.SOUTH);
        shot("pad-3b-create.png"); say("after Cross: " + screen() + " focus " + focus());
        ok(until(60, () -> mc().player != null && mc().gui.screen() == null && mc().gui.overlay() == null), "in a world, screen " + screen());
        Thread.sleep(5000);
        ok(hint("ALILAUNCHER_PAD_OWNER").equals("1"), "Controlify has the pad in the world");
        float yaw = on(() -> mc().player.getYRot());
        act(() -> pad.axis(2, 24000)); Thread.sleep(700); act(() -> pad.axis(2, 0));
        float yaw2 = on(() -> mc().player.getYRot());
        ok(Math.abs(yaw2 - yaw) > 5, "right stick turns the view: " + yaw + " -> " + yaw2);
        var p = on(() -> mc().player.position());
        double far = 0;
        for (int turn = 0; turn < 4 && far < 0.8; turn++) {  // a tree or water may be in the way
            act(() -> pad.axis(1, -32768)); Thread.sleep(1500); act(() -> pad.axis(1, 0));
            far = on(() -> mc().player.position().subtract(p).horizontalDistance());
            if (far < 0.8) { act(() -> pad.axis(2, 32000)); Thread.sleep(600); act(() -> pad.axis(2, 0)); }
        }
        ok(far >= 0.8, "left stick walks: " + far + " blocks");
        shot("pad-4-world.png");
        press(VirtualPad.START);
        ok(screen().equals("PauseScreen"), "Options opens the pause menu: " + screen());
        shot("pad-5-pause.png");
        press(VirtualPad.EAST); Thread.sleep(300);
        ok(screen().equals("none"), "Circle returns to the game");
    }
}
