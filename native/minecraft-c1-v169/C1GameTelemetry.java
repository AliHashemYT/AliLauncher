package org.ps4java.launch;

/** Metadata from the running VM; flags alone never prove game compilation. */
public final class C1GameTelemetry {
    private C1GameTelemetry() {}
    private static native String snapshot(Class<?> minecraftClass);
    public static String sample(Class<?> minecraftClass) {
        return snapshot(minecraftClass);
    }
}
