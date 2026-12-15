/* AliLauncher - created and maintained by AliHashemYT.
 * Entry point used by KnotHooks.sharedSdl when Controlify looks for an LWJGL SDL. */
package com.alihashemyt.padlink;

import org.lwjgl.sdl.SDLHints;
import org.lwjgl.system.Platform;

public final class PadLink {
    /** Set by the console's SDL input code when it can stop its own emulation (2.69 and later). */
    static final String HANDOVER_HINT = "ALILAUNCHER_PAD_HANDOVER";
    private PadLink() {}

    static void log(String text) { System.out.println("ALI269 controller: " + text); }

    /** Controlify's Sdl object, or null to leave controller support off and keep AliLauncher's own controls. */
    public static Object open() {
        // Without the handover the console would send every press twice: as keys/mouse and as a controller.
        if (needsHandover() && !"1".equals(SDLHints.SDL_GetHint(HANDOVER_HINT))) {
            log("this game25.bin cannot hand the controller over; keeping AliLauncher's own controls");
            return null;
        }
        PadSdl sdl = new PadSdl(PadLink::controlifyHasController);
        log("Controlify shares Minecraft's SDL " + sdl.version().SDL_GetJavaBindingsVersion());
        return sdl;
    }

    static boolean needsHandover() {
        return Platform.get().name().equals("ORBIS") || Boolean.getBoolean("alilauncher.padlink.needHandover");
    }

    private static boolean controlifyHasController() {
        try { return dev.isxander.controlify.api.ControlifyApi.get().getCurrentController().isPresent(); }
        catch (Throwable unknown) { return true; }
    }
}
