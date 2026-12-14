# AliLauncher 2.66 (release)

Created and maintained by AliHashemYT.

## Changes from 2.65

**Sign-in uses AliLauncher's own Microsoft registration.**
- `launcher/account-default.ini` now points to AliLauncher's own Azure app, "AliLauncher by AliHashemYT" (client `00000000-0000-0000-0000-000000000000`, all Microsoft account users). Minecraft's AppID review approved it on 2026-11-02.
- The private override file `launcher/private-personal.ini`, which used another launcher's registration, has been removed from the package.
- Accounts saved under the old override need one new sign-in.
- Device-code sign-in needs "Allow public client flows" turned on in Azure, under App registration → Authentication.

**26.x keyboard: Shift, Ctrl, Alt.**
- The PS4 keyboard reports modifier keys only as a bitmask, never as pressed keys.
- The 1.20.1 GLFW path already converted that bitmask into keys 224-231. The SDL path used by 26.x did not, so sneak, sprint and Alt never reached Minecraft.
- `native/mega266/build_sdl_input.py` adds that conversion to the 2.62 SDL input file. Only one member of the SDL archive changes.

**26.x freeze.**
- A 2.65 run failed after 5 minutes with `OutOfMemoryError: unable to create native thread` (crash in IO-Worker).
- Minecraft then hung for two hours in "Saving worlds".
- 2.66 goes back to the 2.64 settings: 4 processors, 3 Minecraft workers, no sampler or GC log.
- It also limits Netty event loops and the common ForkJoin pool to 2 threads each.
- `CrashWatchdog` ends the game 90 s after a crash report is written if the game is still running. The PS4 then returns to the launcher instead of hanging. Worlds and the crash report are not touched.
- The distance settings (custom preset, render distance 8, simulation distance 6) and the shader-compile lock from 2.64 stay.

**Recommended setups.** See `RECOMMENDED-SETUPS.md` (packaged at the root of the package):
- Fabulously Optimized (Fabric 1.20.1 with Sodium, Iris, Controlify) is the recommended modded instance.
- Fabric 1.20.1 comes with Controlify by default.

## Unchanged

eboot.bin, game-c2.bin, the launcher jar, `runtime/` (Fabric, default mods, Fabulously Optimized), the 26.3 game and both JREs are byte-identical to 2.65.

## Build

```
python native/mega266/build_sdl_input.py
python native/mega266/build_game25.py
python native/mega266/test/run_test.py 26.4
python native/mega266/package.py
python native/mega266/deliver.py
```

## Not verified

- These changes have not been tested on a PS4.
- Mod loaders exist only for Fabric 1.20.1 and Forge 1.8.9. Other versions run vanilla.
