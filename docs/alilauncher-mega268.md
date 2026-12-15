# AliLauncher 2.68

Created and maintained by AliHashemYT.

## What's new: Fabric on Minecraft 26.4

Every 26.4 instance now starts through Fabric Loader 0.20.1 by default. These mods come with it:

- Fabric API 0.169.4+26.4
- Sodium 0.9.4+mc26.4
- Controlify 4.1.0+mc26.4
- YACL 3.9.12+26.4 (Controlify needs it)

The mods are copied into the instance's `mods` folder on its first start. After that the folder belongs to the player: add or remove Fabric mods for 26.4 there.

This is experimental. It has started on a PC through the exact console launch path and reached the title screen, but it has not been tested on a PS4 yet.

## How it works

The 1.20.1 Fabric port needed three loader changes. The same three were applied to Fabric Loader 0.20.1, by `native/mega268/fabric/PatchLoader26.java` (shape-checked, so the build stops if the loader changes):

1. **Parent-first classes.**
   - Knot normally loads almost every class itself.
   - On the PS4, LWJGL's natives are linked into game25.bin and bound to the app class loader's classes. Native code also calls `org.alilauncher.*` and `org.ps4java.*` classes by name.
   - So Knot now hands those three packages to its parent, the same way it already handles `java.*`.
2. **Class-byte hook.**
   - Vanilla 26.4 on the PS4 depends on four rewritten classes: Vulkan transient buffers, the JNA bootstrap, the pipeline compile lock and the IO pool cap.
   - On the vanilla route they are defined before Minecraft starts.
   - Under Fabric, `KnotClassDelegate.getRawClassByteArray` passes every class through `KnotHooks.transform`, which applies the same four rewrites to the bytes before Mixin sees them.
3. **Mod archives as folders.**
   - Upstream Fabric keeps one open zip filesystem per mod archive. Fabric API alone has 45 nested jars.
   - On 1.20.1 that ran the PS4 out of file descriptors.
   - `ModContainerImpl.obtainRootPath` now extracts each archive once to `<game>/.fabric/alilauncher-roots/` and uses the folder.

The loader, Mixin and ASM jars and the default mods are in `/app0/game25/fabric/`. `boot.jar` checks every one against the SHA-256 values in `FabricPins` before loading anything. Sources and hashes are listed in `native/mega268/fabric/fabric26.lock.json`.

Other changes:

- The class metadata limit went from 192 MiB to 288 MiB. On the PC, Fabric with these mods used 136 MiB at the title screen. Memory is committed only as it is used.
- Sodium's LWJGL version check (it wants desktop LWJGL 3.4.3) is turned off with `-Dsodium.checks.issue2561=false`.

## Fallback

A start counts as failed if the game ends (crash or exit) within 2 minutes.

1. After 2 failed Fabric starts in a row, Controlify and YACL are moved to `mods/disabled-by-alilauncher`. This only happens if they are still the files AliLauncher added.
2. After 4 failed starts in a row, that instance runs vanilla 26.4 until the next AliLauncher build.
3. A start that lasts past 2 minutes resets the count.

To force vanilla, create an empty file `alilauncher-vanilla.txt` in the instance's game folder. The state is kept in `<game>/.alilauncher-fabric-state`.

## Known limits

- **Controlify** uses its own SDL3 bindings through Java FFM and only ships desktop SDL libraries. On the PS4 it finds no SDL library, so it switches controller support off and the game continues. Keyboard and mouse work as before. A real controller on 26.4 needs the PS4's built-in SDL to be exposed to FFM; that is the next step.
- **Sodium** runs its Vulkan renderer. It needs `multiDrawIndirect`, which the PS4's RADV driver reports. Sodium's Vulkan support is still marked experimental upstream.
- **Quick exits:** quitting to the launcher within 2 minutes also counts as a failed start.

## Checks

- PC (Windows, JDK 25, NVIDIA, Vulkan): real 26.4 started through `FabricLaunch` with the pinned jars.
  - 64 mods loaded; Sodium, YACL and Controlify initialised.
  - All four KnotHooks rewrites applied.
  - The game reached the title screen. The only errors were asset objects missing from the local cache.
  - Run it with `native/mega268/test/run_host_fabric.py`.
- `Boot268Test` (31 checks):
  - the hooks on the real 26.4 classes;
  - parent-first rules;
  - folder extraction, including rejecting unsafe zip entries;
  - mod seeding;
  - each fallback step;
  - pins.
- game25 build gates: boot-link-check on 26.4 with no unresolved references, native scope scan, symbols and linked image gate.
- Package: pkg validate, the 16 compiled-in file rows, the 70-input contract and the client/JDK dependency gate.
