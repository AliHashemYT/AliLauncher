/* AliLauncher, created and maintained by AliHashemYT.
 * 2.70: tells the native start screen (ali_splash.c) what Java is doing while the mods load.
 * One number through the existing Game263.phase(int): 0x40000000 | step<<24 | done<<12 | total. game-graphics.c takes
 * such numbers for the picture only. On the PC (no native method) and on any error nothing happens. */
package org.alilauncher.port263;

public final class StartProgress {
    static final int MODS = 1, GAME = 2, FLAG = 0x40000000;
    private static volatile boolean off;
    static volatile int last;
    private StartProgress() {}

    static int encode(int step, int done, int total) {
        return FLAG | (step & 15) << 24 | Math.clamp(done, 0, 4095) << 12 | Math.clamp(total, 0, 4095);
    }

    static void show(int step, int done, int total) {
        last = encode(step, done, total);
        if (off) return;
        try { Game263.phase(last); } catch (Throwable noNative) { off = true; }
    }
}
