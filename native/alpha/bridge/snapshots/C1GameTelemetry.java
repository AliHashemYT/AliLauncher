package org.ps4java.launch;

/** Metadata from the running VM; flags alone never prove game compilation. */
public final class C1GameTelemetry {
    private C1GameTelemetry() {}
    public static native void phase(int phase);
    private static native String snapshot(Class<?> minecraftClass,String actualMethod);
    public static String sample(Class<?> minecraftClass) {
        return snapshot(minecraftClass,FabricNames.enabled()?FabricNames.methodName("enn","f","(Z)V"):"orbiscraft$frame$f");
    }
}
