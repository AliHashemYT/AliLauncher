# AliLauncher 2.66: recommended setups

What is known to work on a PS4 (firmware 11.00), best first.

| Want | Create this | Runs on | Notes |
|---|---|---|---|
| Best overall: mods, Sodium, controller | **Fabulously Optimized** (Fabric 1.20.1) | Java 17 C2 (`game-c2.bin`) | Fabric Loader + Sodium + Iris + Controlify (controller) + Lithium + FerriteCore. This is the recommended Fabric instance for everyone. |
| Plain Fabric with controller | **Fabric 1.20.1** | Java 17 C2 | Fabric API + Controlify 2.1.2 + Lithium + FerriteCore + YACL are added by default. Add Sodium from the mod browser if you want it. |
| Vanilla, fast | **Minecraft 1.20.1** | Java 17 C2 | The fastest vanilla version on PS4. |
| Old-school PvP | **Minecraft 1.8.9 Controller / Forge** | legacy 1.8.9 profile | Forge 11.15.1.2318. |
| Newest Minecraft | **Minecraft 26.4** (and 26.3) | Java 25 C1, Vulkan | Experimental: playable but chunk loading is slow. Vanilla only, no mod loader. Render distance starts at 8. |

Tips
- For any version where you want mods, pick a Fabric 1.20.1 instance. Fabulously Optimized already has Sodium and controller support.
- 26.x keyboard: Shift (sneak) and Ctrl (sprint) work from 2.66.
- If 26.x crashes, the game now returns to the launcher within about 90 seconds instead of hanging. The crash report stays in the instance's `crash-reports` folder.
- Mod loaders: Fabric 1.20.1 and Forge 1.8.9 are supported. Other versions run vanilla only.
