# AliLauncher 2.73

2.72 ran on a PS4 (fw 11.00) on 2026-12-16. Both crashes of 2.71 are gone: Minecraft 1.20.1 and Minecraft 26.4, each with
Fabric, Sodium and Controlify, made a world and were played for about 26 and 28 minutes.

## What the PS4 showed

- 26.4 ended when **the controller's settings were opened in Controlify**: `NoClassDefFoundError: java/awt/Image`. YACL, the
  library for settings screens, shows animated help pictures there, and Java 25 on the PS4 has no desktop picture classes.
  The 2.71 notes took those pictures for harmless. They were not.

## What changed

- A help picture that cannot be loaded is left out. The settings and their texts stay (`PictureFix`, `KnotHooks.picture`).
- Only `game25.bin` with its `boot.jar`, and the version number in `eboot.bin` and `game-c2.bin`, differ from 2.72.

## Checks

On a PC, with the PS4's set of Java classes:

- Real Minecraft 26.4 with Fabric, Sodium and Controlify: with the classes of 2.72 it fails in the controller settings with
  the same error as on the PS4. With 2.73 every page of the controller settings and the global settings opens.
- Minecraft 1.20.1 with a pack that ran under launcher 2.15 (BBS 2.7, Fabric API 0.92.12, Sodium 0.5.13): all 60 mods load
  with today's start code, and 7391 game classes load with the changes those mods make to them. 12 classes do not: they need
  parts of Java for macOS and for Java's own profiler, also without mods.
- The same check passes for Fabulously Optimized 5.2.8 (49 mod files), with one optional link to a mod that is not in the pack.

**2.73 has not run on a PS4 yet.** The BBS pack has not run there with the C2 compiler, which replaced C1 in 2.62.
