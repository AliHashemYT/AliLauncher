# AliLauncher 2.79

AliLauncher, created and maintained by AliHashemYT.

## What was wrong in the logs of 2.78

- **Fabulously Optimized** (1.20.1) ended at once with "Selected Fabric Loader is not packaged". The pack names Fabric Loader 0.14.22 and the
  launcher only accepted its own 0.16.14. A newer loader runs older packs, so now every pack starts with the packaged one.
- **Frame rate in 26.x:** the graphics log wrote one line for every picture and waited for the disk each time, 12735 times in 12 minutes. The
  faster the game, the more it cost, so the games with Sodium and the controller mod lost most. The line is gone.
- **Frame rate in 1.20.1:** a stopwatch ran around every part of every chunk. It is now only for developer mode. A separate cause inside the
  controller mod was not found.
- **720p:** a settings file of version 1.83 said 1280x720 for every Java 17 game, and 26.x had that size built in.

## New

- **1920x1080** in every game. With Iris shaders turned on, a game starts in 1600x900. To choose yourself, put one line into
  `/data/ps4java/alilauncher-screen.ini`: `1920x1080`, `1600x900` or `1280x720`.
- **26.3 and newer use Java's optimizing compiler (C2)**, as 1.20.1 does. Before they had only the simple one (C1). If Java itself crashes with it, or no
  picture comes, twice, the next start uses the old one (`c2-state.ini` next to the game logs). Crashes inside the compiler count twice.
- **Iris and BSL shaders** come with Sodium and the controller mod, where Iris exists for the version. Iris names the exact Sodium it needs, so the
  three are chosen together. BSL is set to its own lowest profile and is off at first: Video Settings, Shader Packs. Settings and packs of the
  player are never changed, and a set that does not start twice goes back to the one before (not for 1.20.1, which gets the fixed pair Sodium 0.4.10 and
  Iris 1.6.4). BSL is downloaded from its Modrinth page; this project does not contain it.

## Sources used

The idea that one lock can serve all `MethodData` objects, which C2 needs on the PS4, comes from CyreneLauncher/orbis-openjdk (GPL version 2 with the
Classpath Exception, as OpenJDK itself). `native/mega279/java25c2/build_vm.py` compiles OpenJDK 25 for the rest.

## Checks

On the PC: the launcher suites; the real Modrinth for 26.4, 1.20.4, 1.20.1, 1.19.2 and 1.16.5; the real GLFW with the new sizes; the rules for the
compiler; the options with a real Java 25; the memory test of 2.78 for all four programs. **Not yet run on a PS4:** everything new here, above all C2 in
26.x, 1080p from the first picture, and Iris with BSL.
