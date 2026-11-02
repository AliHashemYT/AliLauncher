package dev.ps4java.controller;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
public final class InputMathTest {
    @Test void deadzoneRemovesDrift() { assertEquals(new InputMath.Stick(0, 0), InputMath.stick(.08, -.09, .18)); }
    @Test void preservesAnalogMagnitudeAndDirection() { var mid = InputMath.stick(.59, 0, .18); assertEquals(.5, mid.x(), 1e-6); assertEquals(0, mid.y()); }
    @Test void diagonalNeverExceedsUnitCircle() { var corner = InputMath.stick(1, 1, .18); assertEquals(1, Math.hypot(corner.x(), corner.y()), 1e-6); }
    @Test void corruptInputsAreNeutral() { assertEquals(new InputMath.Stick(0, 0), InputMath.stick(Double.NaN, 1, .18)); }
    @Test void focusPauseCannotCauseGiantLookJump() { assertEquals(.1, InputMath.frameSeconds(100, 0)); assertEquals(0, InputMath.frameSeconds(0, 1)); }
    @Test void keyboardAndPadMergeWithoutOverspeed() { assertEquals(1f, InputMath.mergeMovement(1, .6)); assertEquals(0f, InputMath.mergeMovement(-1, 1)); }
    @Test void invalidConfigValuesRestoreSafeBindings() {
        var config = new ControllerConfig(); config.sensitivity = Double.NaN; config.deadzone = -1; config.gui_speed = 9000;
        config.bindings.put("attack", 100); config.bindings.put("jump", 4); config.bindings.put("unknown", 2); config.normalize();
        assertEquals(.1, config.sensitivity); assertEquals(0, config.deadzone); assertEquals(2400, config.gui_speed);
        assertEquals(16, config.bindings.get("attack")); assertEquals(4, config.bindings.get("jump")); assertFalse(config.bindings.containsKey("unknown"));
    }
}
