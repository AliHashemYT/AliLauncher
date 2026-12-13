# Version eras: measured on the PC (M0)

Data: `version-eras-v263.json`, made by `tools/versions/` against package
`alilauncher-mega-dev262-1263aaff9d0b2115`. It covers all 104 Minecraft releases from
1.0 to 26.4, using Mojang's version JSONs, client jars and LWJGL jars. Every file was
checked against Mojang's sha1. Nothing here has been tested on a PS4.

```
python tools/versions/fetch_meta.py --clients all --libraries   # into G:/OrbisCraft-Builds/version-cache (never Git)
python tools/versions/run_all.py                                 # writes version-eras-v263.json
python tools/versions/args_render_test.py                        # launcher-contract check
```

Each release is scanned against what the PS4 actually ships:

- the Orbis LWJGL 3.3.1 set (`runtime/`);
- the Orbis 3.4.3 set plus Mojang's other modules, which is what game263.bin uses;
- the LWJGL2 facade (`runtime/legacy189/`);
- the PS4 Java 17 and Java 25 images.

As a self-check, every release is also scanned against Mojang's own LWJGL jars for
that version, and all 104 resolve completely. A JDK class only counts as a gap if a
full desktop JDK has it and the PS4 image does not, and if a working baseline doesn't
already live without it. The baselines are 1.20.1 and 1.8.9 for Java 17, and 26.3 for
Java 25.

## Findings

| Releases | Era | Gaps against what ships today |
|---|---|---|
| **26.4** | Java 25, SDL3, LWJGL 3.4.3-mojang (same set of modules as 26.3) | **None found.** Mojang rebuilt jemalloc, sdl, shaderc, spvc and stb, but added no JNI natives and no C function names compared with 26.3. The Orbis core/openal/opengl/vma/vulkan jars resolve every LWJGL member 26.4 references. The arguments render with no unknown placeholders. This is the cheapest new version (M2). |
| 26.1 – 26.2 | Java 25, GLFW, LWJGL 3.4.1 | No JDK gaps. GLFW route, so it needs the new Java 25 + GLFW/GL binary (M5). 26.2 also ships Vulkan, VMA, shaderc and spvc, and has the same `preferredGraphicsBackend` / `graphicsBackend` strings as 26.3, so it can select Vulkan or OpenGL. 26.1 has OpenGL only. |
| 1.21.11 | Java 21, LWJGL 3.3.3 | No JDK gaps (M5). |
| 1.20.5 – 1.21.10 | Java 21, LWJGL 3.3.3 | M5. These reference **`javax.imageio.ImageIO`, `java.awt.image.BufferedImage` and `java.awt.event.ActionListener`**, which the PS4 Java 25 image lacks and 26.3 never uses. Expect NoClassDefFoundError on whichever path touches them. M5 needs a small `java.desktop` subset or stubs. |
| 1.13 – 1.20.4 | LWJGL 3.1.6 – 3.3.2, Java 8–17 | **The Orbis 3.3.1 jars resolve every LWJGL member** these versions reference, from 3.1.6 up through 3.3.2. The only missing class is `TinyFileDialogs` (1.15+): ship a stub in M3. No JDK gaps beyond 1.20.1's. |
| 1.6.1 – 1.12.2 | LWJGL 2.9.x | The facade has no `org/lwjgl/util/glu/{GLU,Project}` or `util/vector/*`; these normally come from Mojang's `lwjgl_util` jar, and 1.8.9 already runs, so they presumably arrive that way, but this is unconfirmed. **`org/lwjgl/opengl/OpenGLException` (1.7.4+) is missing from the facade.** If a GL error is ever raised it becomes NoClassDefFoundError. Add it to the facade (M4). 1.2.1–1.2.4 also use `AWTGLCanvas`. |
| 1.0 – 1.5.2 | Applet era | Uses `java.applet.Applet`, AWT `Canvas`/`Frame` and `javax.sound.midi`/`sampled`, none of which the PS4 Java 17 image has. This needs its own applet shim; it is the last priority. |

## Launcher contract

- All 104 releases render with no unknown `${...}` placeholders.
- No argument-rule feature is new since 1.20 (`args_render_test.py` passes).
- Era boundaries:
  - `minecraftArguments` up to 1.12.2, `arguments` from 1.13;
  - Java 16 at 1.17; Java 17 at 1.18; Java 21 at 1.20.5; Java 25 at 26.1;
  - SDL3 replaces GLFW at 26.3.

## Patch pins

- The 1.20.1 class-hash pins (`enn`, `dcb`, `enq$a`, `eim`, `fmp`, `fkq$d`) match 1.20.1.
- The 1.8.9 pins (`ave`, `bpo`, `bho`, `bhp`, `ave$16`) match 1.8.9.
- Other versions reuse those obfuscated names with different bytes: the 1.8.9 names appear in 90 releases, the 1.20.1 names in 39. A generic route must **skip** pinned patches whose hash doesn't match, never throw. This confirms the roadmap's M3/M4 rule.

## What this does not check

- Whether game263.bin links every native that Mojang's Java code calls. Mojang's jars
  only changed between 26.3 and 26.4 with no new names, so 26.4 is covered. For a new
  LWJGL version, rerun the scan and read `mojangModulesVs263`.
- The OpenGL context version a release requests. GLFW hints are integer constants, not
  strings, so they need a bytecode read. That is left for M5.
- Anything about running on a PS4.

For every future Minecraft release, rerun the three commands above. New versions show
up in the manifest automatically, and any change to the launcher contract, LWJGL
natives or JDK classes appears as a non-empty gap.
