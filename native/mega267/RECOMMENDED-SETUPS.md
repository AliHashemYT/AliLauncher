# AliLauncher 2.67: recommended setups

Proven setups on a PS4 (firmware 11.00), best first.

| Want | Create this | Runs on | What you get |
|---|---|---|---|
| Mods + Sodium + controller (recommended) | **Fabulously Optimized** (Fabric 1.20.1), the first and default choice | Java 17 C2 | Fabric Loader, Sodium 0.4.10, Iris, Controlify (DualShock 4), Lithium, FerriteCore and the rest of the Fabulously Optimized 5.2.8 pack |
| Same, with your own name | **Fabric Custom 1.20.1** | Java 17 C2 | From 2.67 this gets the same Fabric + Sodium + Controlify set as Fabulously Optimized. Turn mods off in the Mods tab if you want a bare instance. |
| Vanilla, fast | **Minecraft 1.20.1** | Java 17 C2 | The fastest vanilla version on PS4 |
| 1.8.9 with a controller | **Minecraft 1.8.9 Controller** | 1.8.9 legacy profile | Forge 11.15.1.2318 + Joypad/SplitScreen mod (controller); OptiFine by user import |
| Newest Minecraft | **Minecraft 26.4** | Java 25, Vulkan | Vanilla only, experimental, slow chunk loading |

## Fabric + Sodium + controller on other versions

- **1.20.1:** yes, every Fabric instance (see above).
- **26.4 / 26.3:** Fabric Loader 0.20.1, Sodium 0.9.4 and Controlify 4.1.0 exist for these versions. The PS4's Java 25 route can't load a mod loader yet, so 26.x stays vanilla. Porting it is a separate project: a Knot entry point, the 26.4 fixes rewritten as mixins, new compiled-in file hashes, SDL natives for Controlify, and Sodium's experimental Vulkan mode on the PS4 GPU driver.
- **1.8.9:** no Sodium and no Fabric controller mod exist for 1.8.9. The Forge "1.8.9 Controller" profile above is the closest equivalent.

## 26.4 tips

- 2.67 limits 26.4 to render distance 12 and simulation distance 8 at every launch. Higher values ran the PS4 out of threads.
- Shift (sneak) and Ctrl (sprint) work from 2.66.
- If 26.4 crashes, the game returns to the launcher within about 90 seconds. The crash report stays in the instance's `crash-reports` folder.
