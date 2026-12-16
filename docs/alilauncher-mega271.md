# AliLauncher 2.71

Created and maintained by AliHashemYT.

Built and checked on a PC. **Not tested on a PS4 yet.**

## What was broken

**Minecraft 26.4 could not start in 2.68, 2.69 and 2.70.** The game program asked its Java for 288 MiB of class memory, and that Java accepted only 128 or 192. It stopped before Minecraft. PC tests use a normal Java, so they did not show it. The console logs of 2.70 did.

A search for more problems that only a PS4 shows found these. All are fixed:

| Version | Problem | Fix |
|---|---|---|
| 26.4 | Java refused the memory setting | `image/vm_metadata_policy.h` allows it. The build now stops if a program asks for something its Java refuses |
| 26.4 with Fabric | The Java image had no `java.compiler` and no `java.awt.Color`. Fabric and Controlify's library need them | New image (`image/build_image.py`). Everything that was in the old one is unchanged |
| 26.3, 26.4 | Copying a file always failed, so the packaged mods were never added | The file code that the Java 17 programs already use (`image/vm.py`) |
| 1.13 to 1.16.5 | A missing Java module (`java.scripting`) ended every one of them at the first log line | `c2/build_scripting.py` |
| 1.20.2 to 1.20.4 | Sodium 0.5 looks for PC graphics cards and stops on an unknown system | It gets the answer "none" |
| 1.20.4 | Controlify 2 looks for a PC library | It gets the answer "not there" and reads the pad through GLFW |
| 1.19.4 | Controlify 1.2.1 needs Fabric API but does not say so | The launcher always adds Fabric API with Controlify |
| 1.20.3, 1.20.4 | Changing a file's time is not possible in this program (server resource packs) | Skipped |
| All | "Fix game files" did not see damage that keeps the file size | It now checks the content |

## Checks (PC only)

Played on a PC (title, new world, walking, inventory, menu):

| Version | Mods | Result |
|---|---|---|
| 26.4 | Sodium 0.9.4, Controlify 4.1.0, with a virtual DualShock 4 | All 31 controller checks passed |
| 1.20.4 | Sodium 0.5.8, Controlify 2.1.2 | Passed |
| 1.20.2 | Sodium 0.5.5, Controlify 1.7.0 | Passed |
| 1.19.4 | Sodium 0.4.10, Controlify 1.2.1 | Passed |
| 1.19.2 | Sodium 0.4.4, MidnightControls 1.7.4 | Passed |
| 1.18.2 | Sodium 0.4.1, MidnightControls 1.5.0 | Passed |
| 1.17.1 | Sodium 0.3.4, LambdaControls 1.7.1 | Passed |
| 1.16.5 | Sodium 0.2.0, LambdaControls 1.6.0 | Passed |
| 1.14.4, 1.13.2 | None | Passed |

The Java 17 runs with mods used the keyboard, so a controller was not tested in them.


- The PC runs of 26.4 now use only the Java classes that the PS4 image has. Before, they used a full Java.
- The finished programs are checked for the new Java settings, the image size and the file copy code.
- Launcher screens, launcher service and package checks: as in 2.70, all passed.

## Known limits

- Nothing in this version has run on a PS4. Speed, memory use and the real controller are not proven there for the new versions.
- A version that is marked "not tested" can crash or be slow. Nothing is deleted when that happens.
- Minecraft versions that need Java 21, or a newer Java than 25, do not start.
