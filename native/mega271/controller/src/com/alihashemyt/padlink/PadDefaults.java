/* AliLauncher - created and maintained by AliHashemYT.
 * First start only: Controlify settings that fit the console. Written before Controlify reads its settings and
 * only when there are none (an existing controlify.json, also one of an older Controlify, is never touched).
 * - steam_api_spacewar "disabled": no "use Steam?" question and no attempt to load a Steam library;
 * - out_of_focus_input true: the console has one full-screen window, so focus must never block the pad;
 * - show_splitscreen_ad false: no advertisement for another mod.
 * Everything else is Controlify 4.1.0's own default; a newer Controlify upgrades the file itself. */
package com.alihashemyt.padlink;

import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.entrypoint.PreLaunchEntrypoint;

import java.nio.file.*;

public final class PadDefaults implements PreLaunchEntrypoint {
    static final String JSON = """
        {
          "schema_version": 17,
          "global": {
            "virtual_mouse_screens": [
              "net.minecraft.client.gui.screens.inventory.AbstractContainerScreen"
            ],
            "mixed_input": false,
            "out_of_focus_input": true,
            "reach_around": "off",
            "allow_server_rumble": true,
            "extra_ui_sounds": true,
            "notify_low_battery": true,
            "keyboard_movement": false,
            "analogue_movement_whitelist": [],
            "seen_servers": [],
            "show_splitscreen_ad": false,
            "steam_api_spacewar": "disabled",
            "bypass_steam_input": true,
            "seen_bypass_steam_input_notice": false
          },
          "devices": {}
        }
        """;

    @Override public void onPreLaunch() {
        try {
            FabricLoader loader = FabricLoader.getInstance();
            if (loader.isModLoaded("controlify") && write(loader.getConfigDir())) PadLink.log("first start: console defaults for Controlify written");
        } catch (Throwable failure) { System.out.println("ALI269 controller: Controlify defaults not written (" + failure + ")"); }
    }

    /** False when Controlify already has settings. */
    static boolean write(Path config) throws Exception {
        Path folder = config.resolve("controlify"), file = folder.resolve("controlify.json");
        if (Files.exists(file) || Files.exists(config.resolve("controlify.json"))) return false;
        Files.createDirectories(folder);
        Path tmp = folder.resolve("controlify.json.alilauncher");
        Files.writeString(tmp, JSON);
        Files.move(tmp, file, StandardCopyOption.REPLACE_EXISTING);
        return true;
    }
}
