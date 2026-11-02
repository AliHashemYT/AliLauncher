package dev.ps4java.controller;

/** Pure input math, independently testable without a graphics context. */
public final class InputMath {
    private InputMath() {}
    public record Stick(double x, double y) {}
    public static double clamp(double value, double low, double high) {
        if (!Double.isFinite(value)) return low;
        return Math.max(low, Math.min(high, value));
    }
    public static Stick stick(double x, double y, double deadzone) {
        if (!Double.isFinite(x) || !Double.isFinite(y)) return new Stick(0, 0);
        deadzone = clamp(deadzone, 0, .5);
        double length = Math.hypot(x, y);
        if (length <= deadzone) return new Stick(0, 0);
        double magnitude = (Math.min(length, 1) - deadzone) / (1 - deadzone);
        return new Stick(x / length * magnitude, y / length * magnitude);
    }
    public static double frameSeconds(double now, double before) { return clamp(now - before, 0, .1); }
    public static float mergeMovement(float keyboard, double gamepad) { return (float)clamp(keyboard + gamepad, -1, 1); }
}
