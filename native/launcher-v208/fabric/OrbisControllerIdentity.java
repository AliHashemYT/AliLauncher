package org.ps4java.launch;
import org.lwjgl.glfw.GLFW;

/** Platform identity from the existing scePad-backed bridge, not a fabricated USB VID/PID.
 * Controlify continues to use its genuine GLFW driver and standardized gamepad mapping.
 * No HID handle, rumble, gyro, battery or touch coordinates are claimed. */
public final class OrbisControllerIdentity {
    public static boolean matches(String name, String guid, boolean mapped) {
        return mapped && "Orbis DualShock 4".equals(name)
            && "5053344a415641000000000000000001".equals(guid);
    }
    public static boolean isDualShock4(int joystick) {
        return GLFW.glfwJoystickPresent(joystick)
            && matches(GLFW.glfwGetJoystickName(joystick), GLFW.glfwGetJoystickGUID(joystick), GLFW.glfwJoystickIsGamepad(joystick));
    }
    public static Object preserveType(int joystick,Object supplied) {
        // Other non-HID controllers retain upstream UNKNOWN behavior. This is a
        // one-time discovery operation, never an input tick or frame callback.
        try {
            Object unknown=Class.forName("dev.isxander.controlify.controller.ControllerType",true,Thread.currentThread().getContextClassLoader()).getField("UNKNOWN").get(null);
            Object selected=selectPlatformType(isDualShock4(joystick),supplied,unknown);
            if(selected!=unknown)System.out.println("ORBIS_CONTROLLER_TYPE native=DS4 controlify=DualShock4 theme=dualshock4 usbHidClaimed=false calibrationUidUnchanged=true");
            return selected;
        }catch(ReflectiveOperationException failure){throw new IllegalStateException("Controlify platform type contract",failure);}
    }
    public static Object selectPlatformType(boolean nativeMatch,Object supplied,Object unknown)throws ReflectiveOperationException {
        if(nativeMatch&&supplied!=null&&"dualshock4".equals(supplied.getClass().getMethod("themeId").invoke(supplied)))return supplied;
        return unknown;
    }
}
