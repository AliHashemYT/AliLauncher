# AliLauncher 2.70

Created and maintained by AliHashemYT.

Built and checked on a PC. **Not tested on a PS4 yet.**

## What's new

### 1. A start screen instead of black

After PLAY, a loading picture stays up while the game starts, in all game programs. The launcher shows "Starting AliLauncher..." too. A moment of black (about 2 seconds) can remain while the PS4 switches programs.

### 2. Every Minecraft version ever

New Game has a list of all versions Mojang published (934 in the packaged list, refreshed from the internet), with search and filters. Each one says if it can start here.

- **1.13 to 1.20.4** use a new shared Java 17 start (`generic17/`, `game-c2.bin`). 31 versions, all marked as not tested.
- **1.13 to 1.16** ask for old OpenGL features, so the window code now gives them a compatibility context (`c2/platform_profile.py`).
- **Newer than 26.4:** the console compares the new version with the parts that are in `game25.bin` (`game25/contract.json`, `provided-classes.txt`). It can be played only when everything it needs is there.
- **Not playable:** 1.20.5 to 26.2, and everything older than 1.13 except 1.8.9.

### 3. Sodium and a controller mod, kept up to date

- New games get the newest Sodium and controller mod that fit their version, plus the libraries those need. Nothing else.
- A new set counts as good after the game has run for 2 minutes. After two failed starts the last good set comes back.
- Mods that the player added are never replaced, and an update that would break one of them is not installed.
- 1.20.1 now has only Sodium 0.4.10, Controlify 1.6.0 and their two libraries, instead of Fabulously Optimized. These versions stay fixed because of the PS4 memory fixes.
- 1.8.9 is unchanged (Forge, OptiFine, controller mod). Games made before 2.70 are not changed.

## Checks (PC only)

- **Played on a PC:** 26.4 with Sodium and Controlify and a virtual DualShock; 1.20.4 and 1.19.4 without mods (title, world, quit). An earlier prototype of the Java 17 start also played 1.18, 1.18.1, 1.20 and 1.20.1.
- **Not played anywhere:** all other new versions, and the new Java 17 start together with Sodium and a controller mod.
- **Launcher screens:** `front/test_ui.py` reaches and presses every control, and makes every kind of game.
- **Launcher service:** `services/test_services.py`: downloads cut at every request, damaged files, new versions that fit and do not fit, mod updates, rollback, the player's own mods, backups.
- **Window code:** `c2/platform_profile.py` runs the real GLFW with the requests of 1.13, 1.15 and 1.17.
- **Package:** validated and extracted again. The file hashes compiled into the programs match the extracted files.

## Known limits

- A version that is marked "not tested" can crash or be slow. Nothing is deleted when that happens.
- The automatic check for new versions looks at the files a version needs. It cannot promise that the game runs well.
- Minecraft versions that need Java 21, or a newer Java than 25, do not start.
