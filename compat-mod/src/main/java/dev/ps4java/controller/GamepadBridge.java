package dev.ps4java.controller;

import dev.ps4java.controller.mixin.KeyBindingAccessor;
import dev.ps4java.controller.mixin.MouseInvoker;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.input.Input;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.glfw.GLFWGamepadState;

public final class GamepadBridge {
    private ControllerConfig config = new ControllerConfig();
    private final GLFWGamepadState state = GLFWGamepadState.create();
    private final boolean[] buttons = new boolean[17], previous = new boolean[17];
    private InputMath.Stick movement = new InputMath.Stick(0, 0), look = new InputMath.Stick(0, 0);
    private boolean connected, guiLeft, guiRight, attackHeld, useHeld, sprintHeld;
    private double previousFrame, cursorX, cursorY;
    private Screen previousScreen;

    public void configure(ControllerConfig value) { config = value; }
    private boolean action(String name) { return buttons[config.bindings.get(name)]; }
    private boolean pressed(String name) { int button = config.bindings.get(name); return buttons[button] && !previous[button]; }
    private void poll(MinecraftClient client) {
        connected = false;
        java.util.Arrays.fill(buttons, false);
        if (config.enabled && client.isWindowFocused()) {
            for (int id = GLFW.GLFW_JOYSTICK_1; id <= GLFW.GLFW_JOYSTICK_LAST; ++id) {
                if (GLFW.glfwJoystickIsGamepad(id) && GLFW.glfwGetGamepadState(id, state)) {
                    connected = true;
                    for (int n = 0; n <= GLFW.GLFW_GAMEPAD_BUTTON_LAST; ++n) buttons[n] = state.buttons(n) == GLFW.GLFW_PRESS;
                    buttons[15] = state.axes(GLFW.GLFW_GAMEPAD_AXIS_LEFT_TRIGGER) > 0;
                    buttons[16] = state.axes(GLFW.GLFW_GAMEPAD_AXIS_RIGHT_TRIGGER) > 0;
                    movement = InputMath.stick(state.axes(GLFW.GLFW_GAMEPAD_AXIS_LEFT_X), state.axes(GLFW.GLFW_GAMEPAD_AXIS_LEFT_Y), config.deadzone);
                    look = InputMath.stick(state.axes(GLFW.GLFW_GAMEPAD_AXIS_RIGHT_X), state.axes(GLFW.GLFW_GAMEPAD_AXIS_RIGHT_Y), config.deadzone);
                    break;
                }
            }
        }
        if (!connected) { movement = new InputMath.Stick(0, 0); look = movement; }
    }
    private static boolean physical(MinecraftClient client, KeyBinding binding) {
        InputUtil.Key key = ((KeyBindingAccessor)binding).ps4java$getBoundKey();
        if (key.getCategory() == InputUtil.Type.MOUSE) return GLFW.glfwGetMouseButton(client.getWindow().getHandle(), key.getCode()) == GLFW.GLFW_PRESS;
        return key.getCategory() == InputUtil.Type.KEYSYM && InputUtil.isKeyPressed(client.getWindow().getHandle(), key.getCode());
    }
    private static void hold(MinecraftClient client, KeyBinding binding, boolean held, boolean wasHeld) {
        if (!held && !wasHeld) return;
        boolean combined = held || physical(client, binding);
        // Direct state avoids StickyKeyBinding toggling repeatedly while a controller button is held.
        if (binding.isPressed() != combined) ((KeyBindingAccessor)binding).ps4java$setPressedDirect(combined);
        if (held && !wasHeld) KeyBinding.onKeyPressed(((KeyBindingAccessor)binding).ps4java$getBoundKey());
    }
    public void tick(MinecraftClient client) {
        poll(client);
        boolean game = connected && client.player != null && client.currentScreen == null;
        boolean attack = game && action("attack"), use = game && action("use"), sprint = game && action("sprint");
        hold(client, client.options.attackKey, attack, attackHeld); hold(client, client.options.useKey, use, useHeld); hold(client, client.options.sprintKey, sprint, sprintHeld);
        attackHeld = attack; useHeld = use; sprintHeld = sprint;
        if (game && pressed("inventory")) KeyBinding.onKeyPressed(((KeyBindingAccessor)client.options.inventoryKey).ps4java$getBoundKey());
        if (connected && pressed("pause")) {
            if (client.currentScreen == null && client.player != null) client.openPauseMenu(false);
            else if (client.currentScreen != null) client.currentScreen.keyPressed(GLFW.GLFW_KEY_ESCAPE, 0, 0);
        }
        if (connected && client.currentScreen != null && pressed("gui_back")) client.currentScreen.keyPressed(GLFW.GLFW_KEY_ESCAPE, 0, 0);
        if (connected && buttons[GLFW.GLFW_GAMEPAD_BUTTON_RIGHT_BUMPER] && !previous[GLFW.GLFW_GAMEPAD_BUTTON_RIGHT_BUMPER]) ((MouseInvoker)client.mouse).ps4java$onMouseScroll(client.getWindow().getHandle(), 0, -1);
        if (connected && buttons[GLFW.GLFW_GAMEPAD_BUTTON_LEFT_BUMPER] && !previous[GLFW.GLFW_GAMEPAD_BUTTON_LEFT_BUMPER]) ((MouseInvoker)client.mouse).ps4java$onMouseScroll(client.getWindow().getHandle(), 0, 1);
        System.arraycopy(buttons, 0, previous, 0, buttons.length);
    }
    public void applyInput(MinecraftClient client, Input input, boolean slowDown, float factor) {
        if (!connected || client.currentScreen != null || !client.isWindowFocused()) return;
        float speed = slowDown ? factor : 1;
        input.movementForward = InputMath.mergeMovement(input.movementForward, -movement.y() * speed);
        input.movementSideways = InputMath.mergeMovement(input.movementSideways, -movement.x() * speed);
        input.pressingForward |= movement.y() < -.1; input.pressingBack |= movement.y() > .1;
        input.pressingLeft |= movement.x() < -.1; input.pressingRight |= movement.x() > .1;
        input.jumping |= action("jump"); input.sneaking |= action("sneak");
    }
    public void frame(MinecraftClient client) {
        double now = GLFW.glfwGetTime(), dt = InputMath.frameSeconds(now, previousFrame); previousFrame = now;
        if (!connected || !client.isWindowFocused()) { releaseGui(client); return; }
        if (client.currentScreen == null) {
            releaseGui(client); previousScreen = null;
            if (client.player != null) client.player.changeLookDirection(look.x() * dt * config.sensitivity * 160 / .15, look.y() * dt * config.sensitivity * 160 / .15 * (config.invert_y ? -1 : 1));
            return;
        }
        if (client.currentScreen != previousScreen) {
            releaseGui(client); previousScreen = client.currentScreen;
            cursorX = client.mouse.getX(); cursorY = client.mouse.getY();
            guiLeft = action("gui_confirm"); guiRight = action("gui_secondary");
        }
        // Start from the latest physical pointer so a later controller movement
        // does not jump back to the cursor position from opening the menu.
        cursorX = InputMath.clamp(client.mouse.getX() + movement.x() * dt * config.gui_speed, 0, client.getWindow().getWidth() - 1);
        cursorY = InputMath.clamp(client.mouse.getY() + movement.y() * dt * config.gui_speed, 0, client.getWindow().getHeight() - 1);
        if (movement.x() != 0 || movement.y() != 0) {
            GLFW.glfwSetCursorPos(client.getWindow().getHandle(), cursorX, cursorY);
            ((MouseInvoker)client.mouse).ps4java$onCursorPos(client.getWindow().getHandle(), cursorX, cursorY);
        }
        boolean left = action("gui_confirm"), right = action("gui_secondary");
        if (left != guiLeft) guiButton(client, GLFW.GLFW_MOUSE_BUTTON_LEFT, left);
        if (right != guiRight) guiButton(client, GLFW.GLFW_MOUSE_BUTTON_RIGHT, right);
        guiLeft = left; guiRight = right;
    }
    private static void guiButton(MinecraftClient client, int button, boolean pressed) {
        // Physical mouse events already reach Minecraft. Preserve a physical
        // drag when the controller releases its own synthetic button.
        if (GLFW.glfwGetMouseButton(client.getWindow().getHandle(), button) == GLFW.GLFW_PRESS) return;
        ((MouseInvoker)client.mouse).ps4java$onMouseButton(client.getWindow().getHandle(), button, pressed ? GLFW.GLFW_PRESS : GLFW.GLFW_RELEASE, 0);
    }
    private void releaseGui(MinecraftClient client) {
        if (guiLeft) guiButton(client, GLFW.GLFW_MOUSE_BUTTON_LEFT, false);
        if (guiRight) guiButton(client, GLFW.GLFW_MOUSE_BUTTON_RIGHT, false);
        guiLeft = false; guiRight = false;
    }
}
