package org.ps4java.launch;

/** Pure policy: bounded world diagnostics never impose a gameplay timer. */
public final class WorldDiagnosticPolicy {
    public enum Action { NONE, REQUEST_NORMAL_STOP, REPORT_STOP_NOT_COMPLETED }
    private final boolean diagnostic;
    private final long maximumNs, worldSampleNs, stopGraceNs;
    private boolean started, worldSeen, stopRequested, graceReported;
    private long beginNs, worldNs, stopNs;
    public WorldDiagnosticPolicy(String mode, int maximumSeconds, int worldSampleSeconds, int stopGraceSeconds) {
        if (!mode.equals("interactive") && !mode.equals("diagnostic") && !mode.equals("world-diagnostic"))
            throw new IllegalArgumentException("Launch mode");
        if (maximumSeconds < 30 || maximumSeconds > 600 || worldSampleSeconds < 0 || worldSampleSeconds > 60 || stopGraceSeconds < 1 || stopGraceSeconds > 120)
            throw new IllegalArgumentException("Diagnostic bounds");
        diagnostic=mode.equals("world-diagnostic");
        maximumNs=maximumSeconds*1_000_000_000L;worldSampleNs=worldSampleSeconds*1_000_000_000L;stopGraceNs=stopGraceSeconds*1_000_000_000L;
    }
    public Action observe(long now, boolean worldLoadingScreen, boolean worldAndPlayer) {
        if (!diagnostic) return Action.NONE;
        if (!started && (worldLoadingScreen || worldAndPlayer)) { started=true;beginNs=now; }
        if (!started) return Action.NONE;
        if (worldAndPlayer && !worldSeen) { worldSeen=true;worldNs=now; }
        if (!stopRequested && (now-beginNs>=maximumNs || (worldSeen && now-worldNs>=worldSampleNs))) {
            stopRequested=true;stopNs=now;return Action.REQUEST_NORMAL_STOP;
        }
        if (stopRequested && !graceReported && now-stopNs>=stopGraceNs) {
            graceReported=true;return Action.REPORT_STOP_NOT_COMPLETED;
        }
        return Action.NONE;
    }
    public boolean diagnostic() { return diagnostic; }
    public boolean started() { return started; }
    public boolean requestedStop() { return stopRequested; }
}
