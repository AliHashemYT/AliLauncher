/* AliLauncher - created and maintained by AliHashemYT. Fast PC test of the controller link: no Minecraft, no window.
 * Plays Minecraft's part (owns SDL and its event loop) and Controlify's part (uses PadSdl) on Windows SDL3 3.4.14. */
package com.alihashemyt.padlink;

import ali269test.VirtualPad;
import dev.isxander.sdl.*;
import org.lwjgl.sdl.*;

import java.lang.reflect.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public final class PadSdlTest {
    static int checks;
    static void ok(boolean c, String what) { if (!c) throw new AssertionError(what + " [SDL: " + SDLError.SDL_GetError() + "]"); checks++; System.out.println("ok " + what); }
    static final List<SdlEvent> seen = new ArrayList<>();
    static final List<Integer> vanilla = new ArrayList<>();

    /** Minecraft's loop: it polls every event, as RenderSystem.pollEvents does. */
    static void frame() {
        try (SDL_Event e = SDL_Event.calloc()) { while (SDLEvents.SDL_PollEvent(e)) vanilla.add(e.type()); }
    }
    static void key(boolean down) {
        try (SDL_Event e = SDL_Event.calloc()) { e.key().type(down ? 0x300 : 0x301).scancode(4).key('a').down(down); SDLEvents.SDL_PushEvent(e); }
    }
    static Object argument(Class<?> t, long handle) throws Exception {
        if (t == boolean.class) return false;
        if (t == byte.class) return (byte) 0;
        if (t == short.class) return (short) 0;
        if (t == int.class) return 0;
        if (t == long.class) return 0L;
        if (t == float.class) return 0f;
        if (t == double.class) return 0d;
        if (t == SdlGamepadHandle.class) return new SdlGamepadHandle(handle);
        if (t == SdlJoystickHandle.class) return new SdlJoystickHandle(handle);
        if (t == SdlJoystickId.class) return new SdlJoystickId(12345);
        if (t == ByteBuffer.class) return ByteBuffer.allocate(4);
        if (t == SdlPropertiesId.class) return new SdlPropertiesId(0);
        return null;
    }
    static int callAll(Class<?> api, Object target, long handle) throws Exception {
        int n = 0;
        for (Method m : api.getMethods()) {
            if (Modifier.isStatic(m.getModifiers())) continue;
            Object[] a = new Object[m.getParameterCount()];
            for (int i = 0; i < a.length; i++) a[i] = argument(m.getParameterTypes()[i], handle);
            try { m.setAccessible(true); m.invoke(target, a); n++; }
            catch (InvocationTargetException e) { throw new AssertionError(m + " threw " + e.getCause(), e.getCause()); }
        }
        return n;
    }

    public static void main(String[] args) throws Throwable {
        SDLHints.SDL_SetHint("SDL_VIDEO_DRIVER", "dummy");
        SDLHints.SDL_SetHint("SDL_JOYSTICK_HIDAPI", "0"); // keep this PC's real controllers out of the way
        ok(SDLInit.SDL_Init(0x20), "Minecraft starts SDL with video only");

        System.setProperty("alilauncher.padlink.needHandover", "true");
        ok(PadLink.open() == null, "an old game25.bin (no handover) keeps its own controls");
        SDLHints.SDL_SetHint(PadLink.HANDOVER_HINT, "1");
        ok(PadLink.open() instanceof Sdl, "a 2.69 game25.bin shares SDL");

        boolean[] inUse = {true};
        Sdl sdl = new PadSdl(() -> inUse[0]);
        ok(sdl.joystick().SDL_GetJoysticks().length == 0 && sdl.init().SDL_WasInit(0) == 0x4000, "nothing but events before start");
        ok(sdl.version().SDL_GetJavaBindingsVersion().equals(SdlVersion.SdlVersionNumber.fromPacked(sdl.version().SDL_GetVersion())), "no version mismatch warning");
        ok(!sdl.hints().SDL_SetHint("SDL_VIDEO_DRIVER", "x") && "dummy".equals(SDLHints.SDL_GetHint("SDL_VIDEO_DRIVER")), "video hints are Minecraft's");
        ok(sdl.hints().SDL_SetHint("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1") && "1".equals(SDLHints.SDL_GetHint("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS")), "joystick hints are set");
        ok(sdl.init().SDL_Init(25088) && (SDLInit.SDL_WasInit(0x2200) & 0x2200) == 0x2200, "Controlify's SDL_Init(25088) adds joystick and gamepad");
        ok(!sdl.init().SDL_InitSubSystem(16) && sdl.init().SDL_WasInit(16) == 0 && SDLInit.SDL_WasInit(16) == 0, "audio is not started");
        sdl.init().SDL_Quit(); sdl.init().SDL_QuitSubSystem(0x20);
        ok(SDLInit.SDL_WasInit(0x2220) == 0x2220, "Controlify cannot shut Minecraft's SDL down");

        byte[] db = "# test\n030000004c050000c405000000000000,PS4 test,a:b0,b:b1,platform:Windows,\n".getBytes(StandardCharsets.UTF_8);
        for (ByteBuffer b : new ByteBuffer[]{ByteBuffer.wrap(db), ByteBuffer.allocateDirect(db.length).put(db).flip()}) {
            SdlIoStreamHandle io = sdl.ioStream().SDL_IOFromConstMem(b);
            ok(!io.isNull() && sdl.gamepad().SDL_AddGamepadMappingsFromIO(io, true) >= 0, "mapping file from a " + (b.isDirect() ? "direct" : "heap") + " buffer");
        }

        SdlCallbacks.EventFilter filter = (p, e) -> { seen.add(e); return true; };
        ok(sdl.events().SDL_AddEventWatch(filter, SdlPointer.NULL), "event watch");
        VirtualPad pad = new VirtualPad();
        pad.attach(); frame();
        SdlJoystickId id = new SdlJoystickId(pad.id);
        ok(seen.stream().anyMatch(e -> e.type() == 0x605 && e.data() instanceof SdlEvent.JoyDevice d && d.which().equals(id)), "JOYSTICK_ADDED reaches Controlify");
        ok(Arrays.asList(sdl.joystick().SDL_GetJoysticks()).contains(id) && sdl.gamepad().SDL_IsGamepad(id), "listed, and a gamepad");
        ok(sdl.gamepad().SDL_GetGamepadTypeForID(id) == SDLGamepad.SDL_GAMEPAD_TYPE_PS4, "type PS4");
        ok((sdl.joystick().SDL_GetJoystickVendorForID(id) & 0xffff) == 0x54c && (sdl.joystick().SDL_GetJoystickProductForID(id) & 0xffff) == 0x9cc, "Sony 054c:09cc");
        SdlGuid guid = sdl.gamepad().SDL_GetGamepadGUIDForID(id);
        byte[] real = new byte[16];
        try (var s = org.lwjgl.system.MemoryStack.stackPush()) { SDLJoystick.SDL_GetJoystickGUIDForID(pad.id, SDL_GUID.malloc(s)).data().get(real); }
        // SDL stores a name checksum in bytes 2..3 of the joystick GUID and leaves it out of some mapping texts.
        byte[] got = guid.data().clone(); got[2] = got[3] = real[2] = real[3] = 0;
        ok(Arrays.equals(got, real) && sdl.guid().SDL_GUIDToString(guid).matches("[0-9a-f]{32}"), "GUID " + sdl.guid().SDL_GUIDToString(guid));

        sdl.events().SDL_PumpEvents();
        ok(SDLHints.SDL_GetHint(PadSdl.OWNER_HINT) == null, "seeing a pad is not taking it over");
        SdlGamepadHandle h = sdl.gamepad().SDL_OpenGamepad(id);
        ok(h != null && sdl.gamepad().SDL_GetGamepadName(h).equals("DualShock 4 (native Orbis)"), "opens: " + sdl.gamepad().SDL_GetGamepadName(h));
        sdl.events().SDL_PumpEvents();
        ok("1".equals(SDLHints.SDL_GetHint(PadSdl.OWNER_HINT)), "opened and selected: Controlify has the pad");
        inUse[0] = false; sdl.events().SDL_PumpEvents();
        ok("0".equals(SDLHints.SDL_GetHint(PadSdl.OWNER_HINT)), "not selected in Controlify: handed back");
        inUse[0] = true; sdl.events().SDL_PumpEvents();
        int buttons = 0;
        for (int b = 0; b < 26; b++) if (sdl.gamepad().SDL_GamepadHasButton(h, b)) buttons |= 1 << b;
        ok(buttons == 0x107fcf, "has the DualShock buttons, no paddles: 0x" + Integer.toHexString(buttons));
        for (int a = 0; a < 6; a++) ok(sdl.gamepad().SDL_GamepadHasAxis(h, a), "axis " + a);
        ok(sdl.gamepad().SDL_GetNumGamepadTouchpads(h) == 0 && !sdl.gamepad().SDL_GamepadHasSensor(h, 1) && !sdl.gamepad().SDL_GamepadHasCapSense(h, 0), "no touchpad position, gyro or capsense");
        SdlPropertiesId props = sdl.gamepad().SDL_GetGamepadProperties(h);
        ok(sdl.properties().SDL_GetBooleanProperty(props, "SDL.joystick.cap.rumble", false) && !sdl.properties().SDL_GetBooleanProperty(props, "SDL.joystick.cap.rgb_led", false)
            && "none".equals(sdl.properties().SDL_GetStringProperty(props, "SDL.joystick.container_id", "none")), "rumble advertised, light bar not");
        SdlRefs.IntRef percent = new SdlRefs.IntRef();
        int power = sdl.gamepad().SDL_GetGamepadPowerInfo(h, percent);
        ok(power >= -1 && percent.value == -1 && sdl.gamepad().SDL_GetGamepadSerial(h) == null, "power unknown (" + power + "), no serial");
        ok(sdl.gamepad().SDL_RumbleGamepad(h, (short) 0xffff, (short) 0x8000, 100) && pad.rumble == 0xffff8000, "rumble");
        ok(!sdl.gamepad().SDL_RumbleGamepadTriggers(h, (short) 1, (short) 1, 1) && !sdl.gamepad().SDL_SetGamepadLED(h, (byte) 1, (byte) 1, (byte) 1)
            && !sdl.gamepad().SDL_SendGamepadEffect(h, ByteBuffer.allocate(8)), "trigger rumble, light bar and effects answer false");

        seen.clear(); vanilla.clear();
        key(true); pad.button(12, true); pad.axis(0, 12345); frame();
        key(false); pad.button(12, false); frame();
        ok(seen.stream().anyMatch(e -> e.type() == 0x651 && e.data() instanceof SdlEvent.GamepadButton b && b.button() == 12 && b.down() && b.which().equals(id) && e.timestamp() != 0), "D-pad down event, copied");
        ok(seen.stream().anyMatch(e -> e.type() == 0x650 && e.data() instanceof SdlEvent.GamepadAxis x && x.axis() == 0 && x.value() == 12345), "stick event, copied");
        ok(seen.stream().allMatch(e -> e.type() >= 0x600 && e.type() <= 0x6ff), "Controlify sees only controller events");
        ok(vanilla.contains(0x300) && vanilla.contains(0x301), "Minecraft still gets its key events");
        key(true); pad.button(0, true); SDLJoystick.SDL_UpdateJoysticks();
        sdl.events().SDL_FlushEvents(0, 0xffff); sdl.events().SDL_FlushEvents(1536, 1627); vanilla.clear(); frame();
        ok(vanilla.contains(0x300), "flushing never drops keys");
        pad.button(0, false); frame();
        seen.clear();
        for (int type = 0x600; type <= 0x608; type++) ok(push(type), "event 0x" + Integer.toHexString(type));
        for (int type = 0x650; type <= 0x65b; type++) ok(push(type), "event 0x" + Integer.toHexString(type));

        Thread t = new Thread(() -> { key(true); try (SDL_Event e = SDL_Event.calloc()) { e.jdevice().type(0x606).which(99); SDLEvents.SDL_PushEvent(e); } });
        seen.clear(); t.start(); t.join();
        ok(seen.size() == 1 && seen.get(0).type() == 0x606, "an event from another thread is safe");
        frame();

        pad.detach(); frame();
        ok(seen.stream().anyMatch(e -> e.type() == 0x606), "JOYSTICK_REMOVED reaches Controlify");
        sdl.gamepad().SDL_CloseGamepad(h);
        ok("0".equals(SDLHints.SDL_GetHint(PadSdl.OWNER_HINT)), "closed: handed back");
        ok(sdl.gamepad().SDL_OpenGamepad(id) == null && sdl.joystick().SDL_OpenJoystick(id) == null, "opening a gone pad answers null");

        int calls = 0;
        calls += callAll(SdlAudio.class, sdl.audio(), 0) + callAll(SdlHidApi.class, sdl.hidApi(), 0) + callAll(SdlKeyboard.class, sdl.keyboard(), 0);
        calls += callAll(SdlGamepad.class, sdl.gamepad(), h.address()) + callAll(SdlJoystick.class, sdl.joystick(), h.address());
        calls += callAll(SdlStdinc.class, sdl.stdinc(), 0) + callAll(SdlTimer.class, sdl.timer(), 0) + callAll(SdlProperties.class, sdl.properties(), 0) + callAll(SdlPlatform.class, sdl.platform(), 0) + callAll(SdlIoStream.class, sdl.ioStream(), 0);
        ok(true, calls + " API methods answer without throwing, also with a closed controller");

        sdl.events().SDL_RemoveEventWatch(filter, SdlPointer.NULL); seen.clear();
        pad.attach(); frame();
        ok(seen.isEmpty(), "watch removed");
        SdlGamepadHandle late = sdl.gamepad().SDL_OpenGamepad(new SdlJoystickId(pad.id));
        SDLInit.SDL_Quit();
        sdl.gamepad().SDL_CloseGamepad(late);
        ok(!sdl.gamepad().SDL_RumbleGamepad(late, (short) 1, (short) 1, 1) && sdl.joystick().SDL_GetJoysticks().length == 0, "after Minecraft's own SDL_Quit nothing is touched");

        Path config = Files.createTempDirectory("ali269");
        ok(PadDefaults.write(config) && Files.readString(config.resolve("controlify/controlify.json")).contains("\"steam_api_spacewar\": \"disabled\""), "first start: defaults written");
        Files.writeString(config.resolve("controlify/controlify.json"), "mine");
        ok(!PadDefaults.write(config) && Files.readString(config.resolve("controlify/controlify.json")).equals("mine"), "existing settings are kept");
        Path legacy = Files.createTempDirectory("ali269"); Files.writeString(legacy.resolve("controlify.json"), "{}");
        ok(!PadDefaults.write(legacy) && !Files.exists(legacy.resolve("controlify")), "settings of an older Controlify are kept");
        System.out.println("PAD_SDL_TEST ok checks=" + checks);
    }

    static boolean push(int type) {
        int n = seen.size();
        try (SDL_Event e = SDL_Event.calloc()) { e.type(type); e.jdevice().which(7); SDLEvents.SDL_PushEvent(e); }
        boolean copied = seen.size() > n && seen.get(seen.size() - 1).type() == type && !(seen.get(seen.size() - 1).data() instanceof SdlEvent.Common);
        frame();
        return copied;
    }
}
