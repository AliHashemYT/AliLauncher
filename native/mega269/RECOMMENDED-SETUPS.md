# AliLauncher 2.69: which game should I make?

Open **New Game** and pick one. The first three already have smooth mods and a controller mod.

| Pick this | What you get | Tested on a PS4? |
|---|---|---|
| **Minecraft 1.20.1** (best choice for mods and modpacks) | Fabric, Sodium, Iris, Controlify and the rest of Fabulously Optimized 5.2.8 | Yes, in earlier versions |
| **Minecraft 26.4** (newest version) | Fabric, Fabric API, Sodium 0.9.4 and Controlify 4.1.0 | Plain 26.4 yes. Fabric with the controller: only on a PC so far |
| **Minecraft 1.8.9** (classic PvP) | Forge, OptiFine and a controller mod | Yes, in earlier versions |
| **Minecraft 26.3 (plain)** | No mods. Pick 26.4 if you want it smoother | Partly, in earlier versions |

**Show more versions** has the plain games, OptiFine only and Forge.

## Controller

- **26.4:** from 2.69 the DualShock works through Controlify, so the buttons follow Controlify's layout. Change them in the game: Options, Controls, Controller settings.
  - In menus Circle goes back. On the title screen Circle is Quit Game.
  - If Controlify is missing or turned off, AliLauncher's own controller support takes over as before.
- **1.20.1:** Controlify, as before.
- **1.8.9:** the Forge controller mod, as before.

## Adding mods

- **1.20.1:** Get Mods and Modpacks download from the internet.
- **26.4:** copy Fabric mods made for 26.4 from a USB stick: open the game, Add files from USB.
- **1.8.9:** copy Forge mods made for 1.8.9 from a USB stick. There is no Sodium and no Fabric controller mod for 1.8.9.

Mods that need a PC (they contain Windows, Linux or Mac files) are added but stay turned off.

## Worlds

A world only goes into the exact Minecraft version it was made in. Back up a game with Options for this game, Back up. Bring it back from Settings, Backups.

## 26.4 tips

- Render distance is limited to 12 and simulation distance to 8. Higher values ran the PS4 out of threads.
- If Fabric fails to start twice in a row, Controlify and YACL are moved to `mods/disabled-by-alilauncher`. After two more failures that game runs plain 26.4 until the next AliLauncher update.
- To force plain 26.4, put an empty file named `alilauncher-vanilla.txt` in the game's folder.
- If 26.4 crashes, you are back in the launcher after about 90 seconds. The crash report stays in the game's `crash-reports` folder.
