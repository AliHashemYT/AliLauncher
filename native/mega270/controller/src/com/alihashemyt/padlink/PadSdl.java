/* AliLauncher - created and maintained by AliHashemYT.
 * Controlify's SDL interface on top of the SDL3 that Minecraft already runs, through LWJGL (org.lwjgl.sdl).
 *
 * Rules, because Minecraft owns this SDL:
 * - only the joystick, gamepad and event subsystems are ever started; SDL_Quit is never called;
 * - Minecraft pumps events once per frame on the same thread just before Controlify, so SDL_PumpEvents does
 *   not pump again, and flushing is limited to joystick/gamepad events: keys and mouse stay Minecraft's;
 * - hints are limited to joystick ones; the environment is not changed;
 * - SDL audio (DualSense haptics) is reported as not started, so Controlify leaves it alone.
 * Everything Controlify does not use answers "not available" (SdlDefaults). Nothing here throws. */
package com.alihashemyt.padlink;

import dev.isxander.sdl.*;
import dev.isxander.sdl.SdlCallbacks.EventFilter;
import org.lwjgl.sdl.*;
import org.lwjgl.system.MemoryStack;
import org.lwjgl.system.MemoryUtil;

import java.nio.ByteBuffer;
import java.nio.IntBuffer;
import java.util.HexFormat;
import java.util.function.BooleanSupplier;

import static org.lwjgl.system.MemoryUtil.*;

public final class PadSdl implements Sdl {
    static final int JOYSTICK = 0x200, EVENTS = 0x4000, GAMEPAD = 0x2000, OURS = JOYSTICK | EVENTS | GAMEPAD;
    static final int FIRST = 0x600, LAST = 0x6FF;
    /** "1" while Controlify has the pad; the console's input code then stops its own key/mouse emulation. */
    static final String OWNER_HINT = "ALILAUNCHER_PAD_OWNER";

    private final BooleanSupplier inUse;
    private int open;
    private boolean owner;
    private ByteBuffer mappingText;
    private EventFilter watched;
    private SDL_EventFilter watch;
    private boolean watchFailed;

    /** inUse: whether Controlify has a controller selected right now. */
    PadSdl(BooleanSupplier inUse) { this.inUse = inUse; }

    /** False once Minecraft has shut SDL down: handles are gone then. */
    static boolean alive() { return SDLInit.SDL_WasInit(JOYSTICK) != 0; }

    private void updateOwner() {
        boolean now = open > 0 && inUse.getAsBoolean();
        if (now == owner) return;
        owner = now;
        SDLHints.SDL_SetHint(OWNER_HINT, now ? "1" : "0");
        PadLink.log(now ? "Controlify has the controller" : "Controlify released the controller");
    }

    private static boolean start(int flags) {
        int mine = flags & OURS;
        return mine != 0 && (SDLInit.SDL_WasInit(mine) & mine) == mine || mine != 0 && SDLInit.SDL_InitSubSystem(mine);
    }

    private final SdlInit init = new SdlDefaults.Init() {
        @Override public boolean SDL_Init(int flags) { return start(flags); }
        @Override public boolean SDL_InitSubSystem(int flags) { return (flags & ~OURS) == 0 && start(flags); }
        @Override public int SDL_WasInit(int flags) { return SDLInit.SDL_WasInit(flags) & OURS; }
    };

    private final SdlError error = new SdlDefaults.Error() {
        @Override public String SDL_GetError() { String e = SDLError.SDL_GetError(); return e == null ? "" : e; }
    };

    private final SdlVersion version = new SdlDefaults.Version() {
        @Override public int SDL_GetVersion() { return SDLVersion.SDL_GetVersion(); }
        @Override public SdlVersionNumber SDL_GetJavaBindingsVersion() { return SdlVersionNumber.fromPacked(SDLVersion.SDL_GetVersion()); }
    };

    private final SdlPlatform platform = new SdlDefaults.Platform() {
        @Override public String SDL_GetPlatform() { return SDLPlatform.SDL_GetPlatform(); }
    };

    private final SdlHints hints = new SdlDefaults.Hints() {
        private boolean ours(String name) { return name != null && (name.startsWith("SDL_JOYSTICK_") || name.startsWith("SDL_GAMECONTROLLER_")); }
        @Override public boolean SDL_SetHint(String name, String value) { return ours(name) && SDLHints.SDL_SetHint(name, value); }
        @Override public boolean SDL_SetHintWithPriority(String name, String value, int priority) {
            return ours(name) && SDLHints.SDL_SetHintWithPriority(name, value, priority);
        }
        @Override public String SDL_GetHint(String name) { return name == null ? null : SDLHints.SDL_GetHint(name); }
    };

    private final SdlProperties properties = new SdlDefaults.Properties() {
        @Override public boolean SDL_GetBooleanProperty(SdlPropertiesId id, String name, boolean missing) {
            return id == null || id.value() == 0 ? missing : SDLProperties.SDL_GetBooleanProperty(id.value(), name, missing);
        }
        @Override public String SDL_GetStringProperty(SdlPropertiesId id, String name, String missing) {
            if (id == null || id.value() == 0) return missing;
            String s = SDLProperties.SDL_GetStringProperty(id.value(), name, null);
            return s == null ? missing : s;
        }
    };

    private final SdlEvents events = new SdlDefaults.Events() {
        @Override public void SDL_PumpEvents() { updateOwner(); }
        @Override public void SDL_FlushEvents(int first, int last) {
            int a = Math.max(first, FIRST), b = Math.min(last, LAST);
            if (a <= b) SDLEvents.SDL_FlushEvents(a, b);
        }
        @Override public void SDL_FlushEvent(int type) { SDL_FlushEvents(type, type); }
        @Override public boolean SDL_AddEventWatch(EventFilter filter, SdlPointer data) {
            if (filter == null || watch != null) return false;
            SDL_EventFilter callback = SDL_EventFilter.create((unused, event) -> { pass(filter, event); return true; });
            if (!SDLEvents.SDL_AddEventWatch(callback, NULL)) { callback.free(); return false; }
            watch = callback;
            watched = filter;
            return true;
        }
        @Override public void SDL_RemoveEventWatch(EventFilter filter, SdlPointer data) {
            if (watch == null || filter != watched) return;
            SDLEvents.SDL_RemoveEventWatch(watch, NULL);
            watch.free();
            watch = null;
            watched = null;
        }
    };

    private void pass(EventFilter filter, long event) {
        try {
            int type = memGetInt(event);
            if (type >= FIRST && type <= LAST) filter.filter(SdlPointer.NULL, copy(type, event));
        } catch (Throwable failure) {
            if (!watchFailed) { watchFailed = true; PadLink.log("controller event dropped: " + failure); }
        }
    }

    /** SDL's event memory is only valid during the callback, so everything is copied. */
    static SdlEvent copy(int type, long e) {
        SdlJoystickId who = new SdlJoystickId(memGetInt(e + SDL_JoyDeviceEvent.WHICH));
        SdlEvent.EventData data = switch (type) {
            case 0x600 -> new SdlEvent.JoyAxis(who, memGetByte(e + SDL_JoyAxisEvent.AXIS), memGetShort(e + SDL_JoyAxisEvent.VALUE));
            case 0x601 -> new SdlEvent.JoyBall(who, memGetByte(e + SDL_JoyBallEvent.BALL), memGetShort(e + SDL_JoyBallEvent.XREL), memGetShort(e + SDL_JoyBallEvent.YREL));
            case 0x602 -> new SdlEvent.JoyHat(who, memGetByte(e + SDL_JoyHatEvent.HAT), memGetByte(e + SDL_JoyHatEvent.VALUE));
            case 0x603, 0x604 -> new SdlEvent.JoyButton(who, memGetByte(e + SDL_JoyButtonEvent.BUTTON), memGetByte(e + SDL_JoyButtonEvent.DOWN) != 0);
            case 0x605, 0x606, 0x608 -> new SdlEvent.JoyDevice(who);
            case 0x607 -> new SdlEvent.JoyBattery(who, memGetInt(e + SDL_JoyBatteryEvent.STATE), memGetInt(e + SDL_JoyBatteryEvent.PERCENT));
            case 0x650 -> new SdlEvent.GamepadAxis(who, memGetByte(e + SDL_GamepadAxisEvent.AXIS), memGetShort(e + SDL_GamepadAxisEvent.VALUE));
            case 0x651, 0x652 -> new SdlEvent.GamepadButton(who, memGetByte(e + SDL_GamepadButtonEvent.BUTTON), memGetByte(e + SDL_GamepadButtonEvent.DOWN) != 0);
            case 0x653, 0x654, 0x655, 0x65A, 0x65B -> new SdlEvent.GamepadDevice(who);
            case 0x656, 0x657, 0x658 -> new SdlEvent.GamepadTouchpad(who, memGetInt(e + SDL_GamepadTouchpadEvent.TOUCHPAD), memGetInt(e + SDL_GamepadTouchpadEvent.FINGER),
                memGetFloat(e + SDL_GamepadTouchpadEvent.X), memGetFloat(e + SDL_GamepadTouchpadEvent.Y), memGetFloat(e + SDL_GamepadTouchpadEvent.PRESSURE));
            case 0x659 -> new SdlEvent.GamepadSensor(who, memGetInt(e + SDL_GamepadSensorEvent.SENSOR), new float[]{memGetFloat(e + SDL_GamepadSensorEvent.DATA),
                memGetFloat(e + SDL_GamepadSensorEvent.DATA + 4), memGetFloat(e + SDL_GamepadSensorEvent.DATA + 8)}, memGetLong(e + SDL_GamepadSensorEvent.SENSOR_TIMESTAMP));
            default -> new SdlEvent.Common();
        };
        return new SdlEvent(type, memGetLong(e + SDL_CommonEvent.TIMESTAMP), data);
    }

    private interface PowerCall { int get(IntBuffer percent); }
    private static int power(SdlRefs.IntRef percent, PowerCall call) {
        try (MemoryStack s = MemoryStack.stackPush()) {
            IntBuffer p = s.ints(-1);
            int state = call.get(p);
            if (percent != null) percent.value = p.get(0);
            return state;
        }
    }

    private static ByteBuffer direct(ByteBuffer b) {
        if (b.isDirect()) return b.slice();
        ByteBuffer d = MemoryUtil.memAlloc(Math.max(1, b.remaining()));
        d.put(b.duplicate()).flip();
        return d;
    }
    private interface EffectCall { boolean send(ByteBuffer data); }
    private static boolean effect(ByteBuffer b, EffectCall call) {
        if (b == null || !alive()) return false;
        ByteBuffer d = direct(b);
        try { return call.send(d); } finally { if (!b.isDirect()) MemoryUtil.memFree(d); }
    }

    /** The GUID from the start of SDL's mapping text; SDL's own call returns a struct by value (libffi), kept as the second choice. */
    static SdlGuid guid(int id) {
        try {
            long text = SDLGamepad.nSDL_GetGamepadMappingForID(id);
            if (text != NULL) {
                String s = memUTF8(text);
                SDLStdinc.nSDL_free(text);
                if (s.length() > 32 && s.charAt(32) == ',') return new SdlGuid(HexFormat.of().parseHex(s, 0, 32));
            }
        } catch (Throwable ignored) {}
        try (MemoryStack s = MemoryStack.stackPush()) {
            byte[] bytes = new byte[16];
            SDLJoystick.SDL_GetJoystickGUIDForID(id, SDL_GUID.malloc(s)).data().get(bytes);
            return new SdlGuid(bytes);
        } catch (Throwable failure) { return new SdlGuid(new byte[16]); }
    }

    private final SdlJoystick joystick = new SdlDefaults.Joystick() {
        @Override public SdlJoystickId[] SDL_GetJoysticks() {
            IntBuffer ids = alive() ? SDLJoystick.SDL_GetJoysticks() : null;
            if (ids == null) return new SdlJoystickId[0];
            SdlJoystickId[] out = new SdlJoystickId[ids.remaining()];
            for (int i = 0; i < out.length; i++) out[i] = new SdlJoystickId(ids.get(ids.position() + i));
            SDLStdinc.SDL_free(ids);
            return out;
        }
        private SdlJoystickHandle handle(long p) { return p == NULL ? null : new SdlJoystickHandle(p); }
        @Override public SdlJoystickHandle SDL_OpenJoystick(SdlJoystickId id) {
            SdlJoystickHandle h = handle(SDLJoystick.SDL_OpenJoystick(id.value()));
            if (h != null) open++;
            return h;
        }
        @Override public SdlJoystickHandle SDL_GetJoystickFromID(SdlJoystickId id) { return handle(SDLJoystick.SDL_GetJoystickFromID(id.value())); }
        @Override public void SDL_CloseJoystick(SdlJoystickHandle h) {
            open = Math.max(0, open - 1);
            if (alive()) { SDLJoystick.SDL_CloseJoystick(h.address()); updateOwner(); }
        }
        @Override public SdlGuid SDL_GetJoystickGUIDForID(SdlJoystickId id) { return guid(id.value()); }
        @Override public short SDL_GetJoystickVendorForID(SdlJoystickId id) { return SDLJoystick.SDL_GetJoystickVendorForID(id.value()); }
        @Override public short SDL_GetJoystickProductForID(SdlJoystickId id) { return SDLJoystick.SDL_GetJoystickProductForID(id.value()); }
        @Override public String SDL_GetJoystickNameForID(SdlJoystickId id) { return SDLJoystick.SDL_GetJoystickNameForID(id.value()); }
        @Override public SdlPropertiesId SDL_GetJoystickProperties(SdlJoystickHandle h) { return new SdlPropertiesId(SDLJoystick.SDL_GetJoystickProperties(h.address())); }
        @Override public String SDL_GetJoystickName(SdlJoystickHandle h) { return SDLJoystick.SDL_GetJoystickName(h.address()); }
        @Override public String SDL_GetJoystickSerial(SdlJoystickHandle h) { return SDLJoystick.SDL_GetJoystickSerial(h.address()); }
        @Override public short SDL_GetJoystickVendor(SdlJoystickHandle h) { return SDLJoystick.SDL_GetJoystickVendor(h.address()); }
        @Override public short SDL_GetJoystickProduct(SdlJoystickHandle h) { return SDLJoystick.SDL_GetJoystickProduct(h.address()); }
        @Override public boolean SDL_JoystickConnected(SdlJoystickHandle h) { return alive() && SDLJoystick.SDL_JoystickConnected(h.address()); }
        @Override public int SDL_GetNumJoystickAxes(SdlJoystickHandle h) { return SDLJoystick.SDL_GetNumJoystickAxes(h.address()); }
        @Override public int SDL_GetNumJoystickHats(SdlJoystickHandle h) { return SDLJoystick.SDL_GetNumJoystickHats(h.address()); }
        @Override public int SDL_GetNumJoystickButtons(SdlJoystickHandle h) { return SDLJoystick.SDL_GetNumJoystickButtons(h.address()); }
        @Override public boolean SDL_GetJoystickAxisInitialState(SdlJoystickHandle h, int axis, SdlRefs.ShortRef state) {
            try (MemoryStack s = MemoryStack.stackPush()) {
                var v = s.mallocShort(1).put(0, (short) 0);
                boolean ok = SDLJoystick.SDL_GetJoystickAxisInitialState(h.address(), axis, v);
                if (state != null) state.value = v.get(0);
                return ok;
            }
        }
        @Override public int SDL_GetJoystickConnectionState(SdlJoystickHandle h) { return SDLJoystick.SDL_GetJoystickConnectionState(h.address()); }
        @Override public int SDL_GetJoystickPowerInfo(SdlJoystickHandle h, SdlRefs.IntRef percent) { return power(percent, p -> SDLJoystick.SDL_GetJoystickPowerInfo(h.address(), p)); }
        @Override public boolean SDL_RumbleJoystick(SdlJoystickHandle h, short low, short high, int ms) { return alive() && SDLJoystick.SDL_RumbleJoystick(h.address(), low, high, ms); }
        @Override public boolean SDL_RumbleJoystickTriggers(SdlJoystickHandle h, short l, short r, int ms) { return alive() && SDLJoystick.SDL_RumbleJoystickTriggers(h.address(), l, r, ms); }
        @Override public boolean SDL_SetJoystickLED(SdlJoystickHandle h, byte r, byte g, byte b) { return alive() && SDLJoystick.SDL_SetJoystickLED(h.address(), r, g, b); }
        @Override public boolean SDL_SendJoystickEffect(SdlJoystickHandle h, ByteBuffer data) { return effect(data, d -> SDLJoystick.SDL_SendJoystickEffect(h.address(), d)); }
    };

    private final SdlGamepad gamepad = new SdlDefaults.Gamepad() {
        @Override public int SDL_AddGamepadMappingsFromIO(SdlIoStreamHandle io, boolean close) {
            if (io == null || io.isNull()) return -1;
            int added = SDLGamepad.SDL_AddGamepadMappingsFromIO(io.address(), close);
            if (close) mappingText = null;
            return added;
        }
        @Override public boolean SDL_IsGamepad(SdlJoystickId id) { return SDLGamepad.SDL_IsGamepad(id.value()); }
        @Override public SdlGuid SDL_GetGamepadGUIDForID(SdlJoystickId id) { return guid(id.value()); }
        @Override public int SDL_GetGamepadTypeForID(SdlJoystickId id) { return SDLGamepad.SDL_GetGamepadTypeForID(id.value()); }
        @Override public SdlGamepadHandle SDL_OpenGamepad(SdlJoystickId id) {
            long p = SDLGamepad.SDL_OpenGamepad(id.value());
            if (p == NULL) return null;
            open++;
            return new SdlGamepadHandle(p);
        }
        @Override public void SDL_CloseGamepad(SdlGamepadHandle h) {
            open = Math.max(0, open - 1);
            if (alive()) { SDLGamepad.SDL_CloseGamepad(h.address()); updateOwner(); }
        }
        @Override public SdlPropertiesId SDL_GetGamepadProperties(SdlGamepadHandle h) { return new SdlPropertiesId(SDLGamepad.SDL_GetGamepadProperties(h.address())); }
        @Override public String SDL_GetGamepadName(SdlGamepadHandle h) { return SDLGamepad.SDL_GetGamepadName(h.address()); }
        @Override public int SDL_GetGamepadType(SdlGamepadHandle h) { return SDLGamepad.SDL_GetGamepadType(h.address()); }
        @Override public short SDL_GetGamepadVendor(SdlGamepadHandle h) { return SDLGamepad.SDL_GetGamepadVendor(h.address()); }
        @Override public short SDL_GetGamepadProduct(SdlGamepadHandle h) { return SDLGamepad.SDL_GetGamepadProduct(h.address()); }
        @Override public String SDL_GetGamepadSerial(SdlGamepadHandle h) { return SDLGamepad.SDL_GetGamepadSerial(h.address()); }
        @Override public int SDL_GetGamepadConnectionState(SdlGamepadHandle h) { return SDLGamepad.SDL_GetGamepadConnectionState(h.address()); }
        @Override public int SDL_GetGamepadPowerInfo(SdlGamepadHandle h, SdlRefs.IntRef percent) { return power(percent, p -> SDLGamepad.SDL_GetGamepadPowerInfo(h.address(), p)); }
        @Override public boolean SDL_GamepadConnected(SdlGamepadHandle h) { return alive() && SDLGamepad.SDL_GamepadConnected(h.address()); }
        @Override public boolean SDL_GamepadHasAxis(SdlGamepadHandle h, int axis) { return SDLGamepad.SDL_GamepadHasAxis(h.address(), axis); }
        @Override public boolean SDL_GamepadHasButton(SdlGamepadHandle h, int button) { return SDLGamepad.SDL_GamepadHasButton(h.address(), button); }
        @Override public int SDL_GetNumGamepadTouchpads(SdlGamepadHandle h) { return SDLGamepad.SDL_GetNumGamepadTouchpads(h.address()); }
        @Override public int SDL_GetNumGamepadTouchpadFingers(SdlGamepadHandle h, int pad) { return SDLGamepad.SDL_GetNumGamepadTouchpadFingers(h.address(), pad); }
        @Override public boolean SDL_GamepadHasSensor(SdlGamepadHandle h, int sensor) { return SDLGamepad.SDL_GamepadHasSensor(h.address(), sensor); }
        @Override public boolean SDL_SetGamepadSensorEnabled(SdlGamepadHandle h, int sensor, boolean on) { return alive() && SDLGamepad.SDL_SetGamepadSensorEnabled(h.address(), sensor, on); }
        @Override public boolean SDL_RumbleGamepad(SdlGamepadHandle h, short low, short high, int ms) { return alive() && SDLGamepad.SDL_RumbleGamepad(h.address(), low, high, ms); }
        @Override public boolean SDL_RumbleGamepadTriggers(SdlGamepadHandle h, short l, short r, int ms) { return alive() && SDLGamepad.SDL_RumbleGamepadTriggers(h.address(), l, r, ms); }
        @Override public boolean SDL_SetGamepadLED(SdlGamepadHandle h, byte r, byte g, byte b) { return alive() && SDLGamepad.SDL_SetGamepadLED(h.address(), r, g, b); }
        @Override public boolean SDL_SendGamepadEffect(SdlGamepadHandle h, ByteBuffer data) { return effect(data, d -> SDLGamepad.SDL_SendGamepadEffect(h.address(), d)); }
    };

    private final SdlIoStream ioStream = new SdlDefaults.IoStream() {
        @Override public SdlIoStreamHandle SDL_IOFromConstMem(ByteBuffer data) {
            if (data == null || !data.hasRemaining()) return new SdlIoStreamHandle(0);
            // SDL reads this memory later, so it stays referenced until the mappings are loaded.
            mappingText = ByteBuffer.allocateDirect(data.remaining()).put(data.duplicate()).flip();
            return new SdlIoStreamHandle(SDLIOStream.SDL_IOFromConstMem(mappingText));
        }
    };

    private final SdlStdinc stdinc = new SdlDefaults.Stdinc() {
        @Override public int SDL_unsetenv_unsafe(String name) { return 0; }  // Minecraft's environment is left alone
    };

    private final SdlGuidApi guidApi = new SdlDefaults.GuidApi() {
        @Override public String SDL_GUIDToString(SdlGuid guid) { return HexFormat.of().formatHex(guid.data()); }
    };

    private final SdlTimer timer = new SdlDefaults.Timer() {
        @Override public long SDL_GetTicksNS() { return SDLTimer.SDL_GetTicksNS(); }
    };

    private final SdlAudio audio = new SdlDefaults.Audio() {};
    private final SdlHidApi hidApi = new SdlDefaults.HidApi() {};
    private final SdlKeyboard keyboard = new SdlDefaults.Keyboard() {};

    @Override public SdlInit init() { return init; }
    @Override public SdlError error() { return error; }
    @Override public SdlVersion version() { return version; }
    @Override public SdlPlatform platform() { return platform; }
    @Override public SdlHints hints() { return hints; }
    @Override public SdlProperties properties() { return properties; }
    @Override public SdlEvents events() { return events; }
    @Override public SdlJoystick joystick() { return joystick; }
    @Override public SdlGamepad gamepad() { return gamepad; }
    @Override public SdlAudio audio() { return audio; }
    @Override public SdlHidApi hidApi() { return hidApi; }
    @Override public SdlIoStream ioStream() { return ioStream; }
    @Override public SdlKeyboard keyboard() { return keyboard; }
    @Override public SdlStdinc stdinc() { return stdinc; }
    @Override public SdlGuidApi guid() { return guidApi; }
    @Override public SdlTimer timer() { return timer; }
}
