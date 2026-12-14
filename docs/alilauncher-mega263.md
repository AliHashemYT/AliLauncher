# AliLauncher 2.63

Built on 2.62. Adds `game25.bin` and `/app0/game25/`. Changes `eboot.bin`, `game-c2.bin` and the launcher jar
(`runtime/ps4-real-minecraft-launch.jar`). `game263.bin`, `game263/*` and `jre25/*` are byte-identical to
2.62. The package script checks this.

## Minecraft 26.4, and the releases after it

26.4 is a new instance, "Minecraft 26.4 Vanilla". It runs on a version-generic Java 25 route instead of
another per-version binary:

- **`/app0/game25/versions.ini`** lists the versions the package offers (`26.4`). At startup the frontend
  creates one fresh instance per listed version, with `port25-instance.ini` as its marker. Existing
  instances are never converted.
- **The launcher installs each listed version.** `Official25Install` verifies the version against the
  manifest (TLS + sha1) and checks that it belongs to this runtime family:
  - Java 25;
  - `net.minecraft.client.main.Main`;
  - SDL3 present;
  - only the LWJGL 3.4.3 modules game25.bin links natives for.

  It then downloads the client and libraries to `/data/ps4java/port25/content` and the asset index and
  objects to the shared, content-addressed `/data/ps4java/port263/content/assets`. Only the objects 26.3
  doesn't already have are new: 279 objects, 11 MB.

  The last thing it writes is `versions/<v>/game25-receipt.ini`, which holds the classpath and every file's
  size and sha256.
- **`game25.bin` reads that receipt** (`receipt25.hpp`). Paths may only point at the port25 content, the
  shared asset index, or the five Orbis LWJGL jars. Before Java starts it hashes:
  - the 16 package files compiled into it;
  - every file the receipt names.

  It then builds the classpath from the receipt. The version and asset index reach Java as properties; the
  Java entry is a generic copy of the 26.3 one.
- **A later release in the same family needs no new native build**, only a package with one more line in
  `versions.ini`. A release that changes the family fails the install check with a clear message, before
  anything is downloaded.

Worlds stay with the version that made them:

- The instance's version must equal its marker. Both the frontend (`lc_launch_supported`) and `game25.bin`
  (`transaction25.cpp`) refuse otherwise.
- A 26.4 instance whose version is changed in the UI is refused, not opened in another game. The same
  applies to a 26.3 instance changed to 26.4.
- The launcher now refuses to change the version of a 26.4 or 26.3 instance at all, with a message saying
  so. A copied instance keeps its marker, so a copy of a 26.4 instance is again a 26.4 instance.
- When a 26.4 instance can't start, the message says why: files not installed yet, version changed,
  damaged marker, or package incomplete.

### Predicted 26.4 failures, fixed before the console hit them

Three, found by reading the 26.4 client and its libraries against what the console runtime provides.

#### 1. JNA bootstrap


From 26.4, `NativeLibrariesBootstrap.loadLibraries()` calls a new `loadJNA()`, and that calls
`com.sun.jna.Native.getLastError()`. Any failure becomes a crash report. Orbis has no JNA dispatch library,
so the game would stop before its window opened. 26.3 has no `loadJNA`.

- **The fix:** `JnaBootstrapFix` (boot jar) replaces only that method body with `return`, before Minecraft
  loads the class.
- **Kept working across versions:** it checks the method's shape rather than pinning a hash: one static
  `loadJNA()V` whose first call is `Native.getLastError()I`. Without the method (26.3) it changes
  nothing; any other shape stops with a message instead of patching unknown code.
- **Tested on the PC:** the real 26.4 class, with JNA kept off the classpath, throws
  `ReportedException` unpatched and returns normally patched.

#### 2. Startup discovery check (authlib 13)

game25.bin runs the 2.47 discovery check before Minecraft starts. That class called
`MinecraftClient.unauthenticated(Proxy)`, which authlib 13 (26.4) replaced with
`unauthenticated(Proxy, String)`. The result would have been NoSuchMethodError, and 26.4 would never
start.

- **The fix:** boot25.jar has its own `NetworkStartup247` that picks whichever overload the running authlib
  has. TLS validation and the host check are unchanged.
- **New gate:** `tools/versions/BootLinkCheck.java` loads every class, field and method reference in the
  boot jar against each listed version's real classpath on host Java 25, with exact descriptors. The build
  fails on any break. 26.3 resolves all 710 references. 26.4 flagged exactly this break, and resolves all
  of them now.

#### 3. SPIR-V validation (SPIRV-Tools)

26.4 validates every shader module through LWJGL's `SPV` binding (`PipelineValidator`). Its class
initializer resolves 55 SPIRV-Tools functions through the Orbis "shaderc" lookup table, which only knew the
45 `shaderc_*` names. The first shader would have failed right after the window opened.

- **The fix:** the code was already linked into the binary (shaderc contains SPIRV-Tools); only the names
  were missing. game25.bin's shaderc table now has all 100 names.
- **New gate:** `tools/versions/native_scope_scan.py` lists, for each version, every LWJGL binding the
  client references and every name it would look up that the Orbis tables lack. 26.3 has none. 26.4 had
  only these 55, and the build now requires zero.

These two mean "no native rebuild for later releases" holds only while a release stays inside what the
gates accept. The gates catch it at build time, not on the console.

The M0 scan had already checked the rest of 26.4 against the console runtime:

- no missing LWJGL natives (Mojang's `3.4.3-mojang` jars use the same native set);
- no new JDK gaps;
- `TransientBufferFix`'s pinned class hash is unchanged, so it applies to 26.4 too;
- the client's own classes reference no missing natives.

The new oshi (7.7.2, FFM) is only reached inside Minecraft's `catch (Throwable)` system report.

## Not in 2.63

- **The OpenGL backend switch.** `game263.bin`/`game25.bin` link SDL without `SDL_VIDEO_OPENGL`, and the
  Orbis video driver has no GL hooks. A GL setting would silently fall back to Vulkan. Mesa's EGL/Zink is
  already linked, so this needs an SDL rebuild, not a new driver. Planned separately.
- **Fresh 26.3 installs are broken by Mojang.** Mojang republished the 26.3 metadata on 2026-12-10: new sha1,
  and asset index 34 changed (597035 → 597235 bytes). `Official263Install` pins the old metadata and
  `game263.bin` pins the old index, so a new or repaired 26.3 install now fails at the metadata check. An
  existing 26.3 install is unaffected. The planned fix is to move 26.3 new installs onto the game25
  route.

## Files

- `native/mega263/build_game25.py`: game25.bin (2.62 link; new main, transaction and graphics objects) and
  `game25/boot.jar`.
- `native/mega263/build_front.py`: store, handoff, platform and session objects, and the jar. A control
  compile shows the 2.35 `LauncherAccount` source reproduces the shipped classes byte for byte, so the only
  jar change is the install hook and `Official25Install`.
- `native/mega263/build_c2.py`: game-c2.bin with the same four objects.
- Host tests:
  - `transaction25_reference.cpp`;
  - `receipt25_reference.cpp` (also run on a real receipt written by `Official25Install` from the cached
    26.4 files);
  - the JNA fix on the 26.4 class.

Not tested on a PS4 yet.
