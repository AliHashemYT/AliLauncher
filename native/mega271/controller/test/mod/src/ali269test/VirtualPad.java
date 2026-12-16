/* AliLauncher - created and maintained by AliHashemYT. PC tests: the virtual DualShock 4 the PS4 build attaches
 * (SDL_orbisinput.cpp of build_sdl_input.py), made through LWJGL: same name, ids, masks and button order. */
package ali269test;

import org.lwjgl.sdl.*;
import org.lwjgl.system.MemoryStack;

public final class VirtualPad {
    /** Gamepad button indexes the PS4 code has a button for; SDL numbers the virtual buttons in this order. */
    static final int[] BUTTONS = {0, 1, 2, 3, 6, 7, 8, 9, 10, 11, 12, 13, 14, 20};
    static final int SOUTH = 0, EAST = 1, START = 6, UP = 11, DOWN = 12, TOUCHPAD = 20;
    public int id;
    public long joystick;
    public volatile int rumble = -1;
    private final SDL_VirtualJoystickDescRumbleCallback callback = SDL_VirtualJoystickDescRumbleCallback.create((u, low, high) -> { rumble = (low & 0xffff) << 16 | high & 0xffff; return true; });

    public void attach() {
        try (MemoryStack s = MemoryStack.stackPush()) {
            int mask = 0;
            for (int b : BUTTONS) mask |= 1 << b;
            SDL_VirtualJoystickDesc d = SDL_VirtualJoystickDesc.calloc(s).version(SDL_VirtualJoystickDesc.SIZEOF)
                .type((short) SDLJoystick.SDL_JOYSTICK_TYPE_GAMEPAD).vendor_id((short) 0x054c).product_id((short) 0x09cc)
                .naxes((short) 6).nbuttons((short) BUTTONS.length).axis_mask(0x3f).button_mask(mask)
                .name(s.UTF8("DualShock 4 (native Orbis)")).Rumble(callback);
            id = SDLJoystick.SDL_AttachVirtualJoystick(d);
            if (id == 0) throw new IllegalStateException(SDLError.SDL_GetError());
            joystick = SDLJoystick.SDL_OpenJoystick(id);
            axis(4, -32768); axis(5, -32768);
        }
    }
    public void detach() { SDLJoystick.SDL_CloseJoystick(joystick); SDLJoystick.SDL_DetachVirtualJoystick(id); id = 0; joystick = 0; }
    public void button(int gamepadButton, boolean down) {
        for (int i = 0; i < BUTTONS.length; i++) if (BUTTONS[i] == gamepadButton) { SDLJoystick.SDL_SetJoystickVirtualButton(joystick, i, down); return; }
        throw new IllegalArgumentException("" + gamepadButton);
    }
    public void axis(int axis, int value) { SDLJoystick.SDL_SetJoystickVirtualAxis(joystick, axis, (short) value); }
}
