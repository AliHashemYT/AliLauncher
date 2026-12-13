# AliLauncher Mega Dev 2.58

AliLauncher — created and maintained by AliHashemYT.

## Physical evidence from 2.57 (PS4, 2026-12-13)

**Minecraft 26.3, run j25-2955218747:** code 92 at `configure-java25`, with
`gate.image` 92. Java was never started. The Java 25 VM's `validate_image()`
(`java25-hotspot-primitives.cpp`) compares the runtime image with a hard-coded
`pinned_image_bytes = 41465544`, which is the 2.51–2.55 image size. 2.56 grew the image
to 41,519,008 bytes and 2.57 to 41,525,035, but neither rebuilt that unit. 2.56 would
have failed the same way; it was never physically run.

**Vanilla 1.20.1 C2 + Parallel GC, run 1797145927846616:** this is new progress. The
2.56 `stat` fix worked. The C2 VM started, Parallel GC ran four collections, LWJGL
loaded, and Minecraft's real `Main` was invoked. `Main` then threw
`java.lang.VerifyError: Could not link verifier` from DataFixerUpper
`RecordCodecBuilder` during early static initialization. A class below version 50
needs HotSpot's legacy inference verifier. HotSpot locates `libverify` by file name,
and the statically linked C2 runtime has no such file.

## Fixes

- **26.3:** only `java25-hotspot-primitives.o` is recompiled, with
  `pinned_image_bytes` equal to the packaged image size. The member is replaced in a
  copy of `libhotspot25-game.a`. The build disassembles the linked `validate_image`
  and fails unless it compares against the packaged size and no longer contains
  41465544. Any future image change without a gate update now fails on the PC.
- **C2:** `verify_byte_codes_fn()` returns the statically linked
  `VerifyClassForMajorVersion`. This is the same change the Java 17 C1 VM has used
  since `legacy-verifier-v1`. It links the same genuine OpenJDK 17 `check_code` object.
  Verification stays enabled. The build checks the final symbol table and that the
  2.56 `stat` delegation survived the relink.
- The 2.57 runtime image (AudioFormat) and the whole-client JDK dependency gate are
  unchanged.

Other file-based native loads in the C2 VM were reviewed. `libjimage` is opened at
VM start, which already passed on the PS4. `libzip` is only loaded for boot
class-path jars, which this profile does not use.

## Physical test

1. Install 2.58 as an upgrade.
2. Start Minecraft 26.3 Vanilla. Continue to the title, listen for music, click a
   button, and quit.
3. Start Vanilla 1.20.1 - C2 Parallel GC and report its furthest screen.
4. Leave any freeze or PS4 error visible with FTP enabled.

Rollback: /data/pkg/AliLauncher-Mega-Dev-2.56.pkg.
