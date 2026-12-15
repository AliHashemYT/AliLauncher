# AliLauncher 2.69

Created and maintained by AliHashemYT.

Built and checked on a PC. **Not tested on a PS4 yet.**

## What's new

### 1. The DualShock works on Minecraft 26.4

The native DualShock support (a virtual SDL gamepad in `game25.bin`) already existed. Controlify could not see it, because it brings its own SDL bindings and only desktop SDL libraries.

- `ControlifySdlFix` (in `boot.jar`) and a small Fabric mod, `alilauncher-controller-1.0.0.jar`, connect Controlify to the SDL that Minecraft 26.4 itself is already running.
- While Controlify has the controller, AliLauncher's own keyboard and mouse emulation steps aside. It comes back when Controlify is off, missing or lets go.
- The virtual gamepad had wrong numbers for 10 of its 14 buttons. They now match SDL's order.
- Default mods are copied to a temporary name first, so a power cut cannot leave half a mod behind.

The buttons follow Controlify's layout on 26.4.

Correction to the 2.68 notes: they say Controlify initialised in the PC run. The saved log shows that it never got past its pre-initialisation.

### 2. A launcher that is easier to read

- One menu on the left: My Games, New Game, Get Mods, Modpacks, Downloads, Settings, Account.
- Every page says what it is for, and the bottom bar shows what each button does right now.
- New Game shows four choices with one sentence each. The rest is behind "Show more versions".
- Errors are short sentences with what to do next, not internal messages. "Error number" is still shown when a game could not start.
- Only actions that work for a game are offered. A plain 1.20.1 game has no Mods page, for example.
- Deleting a world asks first. Deleting files shows their names, and only ticked or highlighted files are taken.
- Copy to USB is a button on each world, mod and pack.
- Settings has a Backups page, so a backed-up game can be brought back.

### 3. Downloads and imports that work

Changes in the launcher service (`front/services_jar.py`, patched into `ps4-real-minecraft-launch.jar`):

- Installing a mod in a 1.20.1 game used to fail when the game already had an older copy of something it needed, such as Fabric API. The older copy is now replaced.
- Sodium, Iris, Controlify and ImmediatelyFast are never replaced, because the PS4 needs the versions that come with the game. Mods that only fit those versions (Sodium Extra, Indium) stay too.
- Before a change is kept, the mods' own version rules are compared. A mod that needs another Sodium, such as Create, is refused and nothing changes. Before, the game would have stopped opening.
- Two mods that ask for different Fabric API releases can be installed together. The newer release stays.
- A power cut during a mod change can no longer cost the mods folder or block later changes.
- Mods from USB are matched by real Fabric version ranges (`>=1.20`, `~1.20.1`, `1.20.x`), not by exact text.
- 26.3 and 26.4 accept worlds made in exactly that version, and their texture packs.
- A game brought back from a backup keeps its version, loader, memory and kind.
- A failed job keeps the list on the screen and says why. "Try the last one again" restarts the last stopped download, also after looking at other pages.
- A lock left behind by a power cut is removed when the launcher starts.

## What changed in the package

`eboot.bin`, `game-c2.bin`, `game25.bin`, `game25/boot.jar`, `game25/fabric/`, `runtime/ps4-real-minecraft-launch.jar`, the docs and the version. Everything else is byte-identical to 2.68.

## Checks (PC only)

- **Controller:** real Minecraft 26.4 with a virtual DualShock, `controller/test/run_host_pad.py`: menus, making a world, walking, looking, pausing, unplugging and plugging in again. Unit tests: `run_unit_tests.py` and `run_pad_input_test.py`.
- **Launcher screens:** `front/test_ui.py` presses every control on every page, makes all 10 kinds of new game, and runs the real job code against prepared answers.
- **Launcher service:** `front/test_services.py` runs the older reference suites and the new cases on the jar that ships. One older case changed on purpose: a mod the game already has no longer makes the install fail.
- **Real downloads:** nine mods from Modrinth into a copy of the bundled 1.20.1 mod set, with the service from this jar. Installed: AppleSkin, Xaero's Minimap, JEI, Waystones. Already there: Sodium, Sodium Extra, Indium. Turned off: Simple Voice Chat (needs a PC). Refused: Create (needs another Sodium). The games were not started with these mods.
- **Package:** validated and extracted again. The file hashes compiled into the three binaries match the extracted files.

## Known limits

- Get Mods and Modpacks only work for 1.20.1. The other versions take mods from USB.
- A 26.4 game whose Controlify was moved away by 2.68 keeps AliLauncher's own controls. Making a new game gets the new ones.
