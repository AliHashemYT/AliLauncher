# AliLauncher roadmap: every Minecraft Java version, plus Horizon as an optional runtime

This roadmap merges the three reports (launch-arch, version-facts, horizon) and checks them against the repo at `H:\JAVA PS4` (branch `experimental/java25`, HEAD `72a67ff` "AliLauncher 2.62"). I only read files. Nothing was built or run, and the PS4 was not contacted.

## 0. Corrections after checking the reports against the repo

1. **Where the 2.62 routing lives.** launch-arch cites `core/platform.cpp:73` in `frontend253` as the place that sends every non-26.3 game to `game-c2.bin`. That file does something different: it sends only the `i-c2-1201` profile with `runtime-comparison253.ini` to `game-c2.bin`, and everything else to `orbiscraft_handoff_exec()` (eboot).
   - The route-everything-to-C2 behaviour is a text patch applied by `native/mega262/build_front.py`. It keeps C1 for `i-c1-1201` and for `runtime-c1.ini` at instance or root level.
   - Any 2.63 frontend work must start from the mega262-patched `platform.cpp`, not the frontend253 copy.
   - The mega262 receipt records `physicalPS4Tested=False`. Only "Vanilla 1.20.1 – C2 Parallel GC" (2.61) has physical evidence. 1.8.9 and Fabric on C2 are still unproven.
2. **26.3 is forced onto Vulkan by AliLauncher.** version-facts shows that 26.3 defaults to OpenGL 3.3, with Vulkan as an experimental opt-in. AliLauncher passes `--graphicsBackend vulkan` explicitly in `native/minecraft-263/game/java/Game263.java:19` and in `host_startup.py`. So game263 runs the non-default path on purpose.
   - game263.bin also contains Zink strings and `lwjgl-opengl-orbis-game-3.4.3.jar`.
   - Whether 26.3's GL 3.3 path works on Zink → RADV in game263 has never been tested. That test is the cheapest way to find out whether a Java 25 + OpenGL runtime (needed for 1.20.5–1.21.11 and 26.1/26.2) is viable.
3. **The fixed-function GL risk is smaller than launch-arch says.** launch-arch rates the OpenGL compatibility context for 1.13–1.16.5 as a major unknown. But 1.8.9 already renders fixed-function GL through the same Orbis GLFW 3.3.1 → EGL → Zink → RADV stack, using an explicit compat request. The remaining risk is narrower: whether GLFW gives a compat context when the game requests none (1.13–1.16). That is a hint or default in the Orbis GLFW, not a new graphics path.
4. **26.x eras are now resolved.** launch-arch left open whether 26.x uses GLFW or SDL3. version-facts answers it:

   | Version | Windowing | LWJGL | Vulkan libraries |
   |---|---|---|---|
   | 26.1 | GLFW | 3.4.1 | none |
   | 26.2 | GLFW | 3.4.1 | yes, plus an `unsafe` classifier |
   | 26.3 | SDL3 | 3.4.3 | yes |
   | 26.4 (current release, 2026-12-08) | SDL3 | 3.4.3-mojang | yes |

   26.4 has exactly 26.3's artifact set. It is the cheapest new version and the model for future updates.
5. **Java 25 runs Java 21 class files.** launch-arch frames 1.20.5–1.21.x as needing "a new Java 25 + GLFW binary". Classfile 65 loads on Java 25, so the missing piece is GLFW + OpenGL on the existing Java 25 core, not a new Java.
   - The cost is speed: game263's Java 25 is C1-only. Java 17 has C2 + Parallel GC, which the 2.61 test showed matters.
   - A Java 25 C2 build is therefore a performance milestone, not a correctness one.
6. **Horizon facts confirmed:**
   - Repo `G:/OrbisCraft-Builds/horizon-src/repo` is at `0948b37191564f2a6603a3dad8484b253c538247` (2026-12-13).
   - `research-lock.json` pins version 26.3, client_sha1 `e877b6a0…` and java_major 25.
   - `native/minecraft-263/sdl/SDL_orbisvideo.c:91-93` does use `vkCreateHeadlessSurfaceEXT`.
   - There is no `rustc` or `cargo` on this PC.
   - Horizon tracks 26.3 only; when upstream moves to 26.4, the PS4 patch series has to be rebased.
   - "Horizon worlds use vanilla 26.3 format" is Horizon's own claim and has not been tested here. Treat Horizon worlds as a separate instance type.
7. **Unverified across all reports:** the source matching the packaged `RealMinecraftStart` (runInternal / LaunchIdentity / LegacyGame dispatch) is not checked in. The closest source is `native/launcher-v231/fabric/generated/RealMinecraftStart.java`. New generic code should be new classes beside it, not edits to that lineage.

## 1. Current state (2.62)

### Binaries

| Binary | Java core | Graphics and windowing | Runs | Pins |
|---|---|---|---|---|
| `eboot.bin` | Java 17, C1 + Serial | GLFW 3.3.1 (Orbis) → EGL → Zink → RADV | Launcher plus all game paths | Config path `/data/ps4java/launcher/v1/shared/1.20.1/launch.properties`; 1.20.1 libraries (guava 31.1, netty 4.1.82, log4j 2.19, authlib 4.0.43, DFU 6.0.8, intermediary-1.20.1) on the system classpath |
| `game-c2.bin` | Java 17, C2 + Parallel GC | Same as eboot | Same link as eboot | Same as eboot |
| `game263.bin` | Java 25, C1 | SDL3 + Vulkan, RADV via `VK_EXT_headless_surface` | 26.3 | Classpath and about 70 SHA-256 checks built in by `native/minecraft-263/game/build_game.py`; `Official263Install` pins META sha1 `5df1795e…` and asset index 34; `TransientBufferFix` pins `ca8c82dc…` |

### What gates each launch

- **Frontend:** `lc_launch_supported` and `lc_version` in `frontend-source/core/store.cpp` (about lines 149–167). `auth/handoff.cpp` whitelists only the three exec targets.
- **Java launch code:** the packaged `runtime/ps4-real-minecraft-launch.jar` (sha256 `affe1d1b…`). It hard-codes the version, asset index and game arguments, and ignores the version JSON's `arguments` and `minecraftArguments`.
- **Parent-first loading:** `ChunkProfileLoader` loads parent-first, so every version would get 1.20.1's libraries. `legacy/LegacyLoader` is child-first and is the pattern to reuse.
- **Hash pins that throw on other bytes:**
  - Modern path: `GameplayPatches.HASHES` covers `enn`, `dcb` and `enq$a`.
  - Legacy path: `LegacyRepairs` covers `ave`, `bpo`, `bho` and `bhp`.
  - Fabric path: Graphics, Streaming, Pipeline, Vanilla and ModCompatibility hashes.

  On any other obfuscated version these throw SecurityException or IllegalStateException.
- **Success check:** the launch only counts as successful once `enn.f(Z)V` is seen on the "Render thread" (WorldPerformanceObserver → phase 3). Without it, `session.cpp` reports EPROTO even if the game runs.
- **Installers:** they accept only the reviewed 1.20.1, 1.8.9 and 26.3 metadata.

### Verified on hardware

- 1.20.1 vanilla: verified.
- 1.20.1 Fabric and FO, 1.8.9 vanilla/Forge 11.15.1.2318, 26.3 vanilla: experimental.
- Nothing else launches.

## 2. Version matrix

"Runtime" is the binary that should run the range. Status is as of 2.62.

| Range | Java (JSON) | LWJGL / windowing | Runtime target | Graphics path | Status | Main blockers |
|---|---|---|---|---|---|---|
| < 1.6 | 8 | LWJGL2 applet era, pre-1.6 assets | none | — | Out of scope | Applet launch, pre-1.6 resources |
| 1.6–1.7.10 | 8 | LWJGL 2.9.1, jinput | game-c2 (legacy route) | LWJGL2 facade → GLFW 3.3.1 → Zink (compat) | Blocked | LegacyGame pins to 1.8.9; `legacy`/virtual asset layout; log4j beta9 config; AWT remap audit; JInput/Twitch stubs |
| 1.8.9 | 8 | LWJGL 2.9.4-nightly | game-c2 / eboot | Same as above | Experimental, works on C1; C2 not hardware-verified | — |
| 1.9–1.12.2 | 8 | LWJGL 2.9.4-nightly | game-c2 (legacy route) | Same as above | Blocked | Same as 1.6–1.7.10 except assets (hashed); Forge stays 1.8.9-only |
| 1.13–1.16.5 | 8 (run on 17) | LWJGL 3.1.6 / 3.2.2, GLFW, jemalloc, tinyfd | game-c2 (generic) | GLFW 3.3.1 → Zink, compat context | Blocked | Generic entry and child-first loader; LWJGL 3.1/3.2 API diff against Orbis 3.3.1; compat-context default when no profile is requested; jemalloc/tinyfd stubs |
| 1.17–1.18.2 | 16/17 | LWJGL 3.2.2 | game-c2 (generic) | GLFW → Zink, GL 3.2 core | Blocked | Generic entry, loader, arguments, liveness |
| 1.19–1.20.1 | 17 | LWJGL 3.3.1 (classifier natives) | game-c2 | Same as above | 1.20.1 verified; others blocked | Pins only; best-matched range |
| 1.20.2–1.20.4 | 17 | LWJGL 3.3.2 | game-c2 (generic) | Same as above | Blocked | Any 3.3.2 symbols missing from Orbis 3.3.1, to be measured by ASM scan |
| 1.20.5–1.21.11 | 21 | LWJGL 3.3.3, GLFW, freetype | Java 25 binary with GLFW (new: `game25gl.bin`) | GLFW (Orbis port to 3.3.3+, or GLFW-on-SDL3 shim) → Zink → RADV | Blocked; biggest gap | No Java 25 + GLFW + GL binary; Java 25 is C1-only (performance); exact GL minimum for 1.21.5+ unverified (3.2 or 3.3) |
| 26.1, 26.2 | 25 | LWJGL 3.4.1, GLFW (26.2 adds Vulkan libraries and `unsafe`) | Same new Java 25 GLFW binary | GLFW → Zink (26.2 Vulkan backend existence and default unverified) | Blocked | Same as 1.20.5+; Mojang freetype 3.4.1-mojang; 26.2 `unsafe` artifact |
| 26.3 | 25 | LWJGL 3.4.3, SDL3 | game263.bin | SDL3 + Vulkan (forced); GL 3.3 via Zink untested | Experimental | — |
| 26.4 and later SDL3-era | 25 | LWJGL 3.4.3-mojang, SDL3 | Generalized game263 | Same as 26.3 | Blocked | Built-in classpath and sha pins; 3.4.3-mojang vs Orbis 3.4.3 API diff; TransientBufferFix class pin |
| Horizon (26.3 data) | n/a (Rust) | winit / wgpu-Vulkan | `horizon263.bin` (new) | wgpu-hal Vulkan → headless surface → RADV | Not started | Rust toolchain, custom target, winit/cpal forks, wasm-mods feature, memory, naga SPIR-V on GFX7 |
| Modded beyond 1.20.1 Fabric / 1.8.9 Forge | various | — | — | — | Out of scope until vanilla works | Per-version intermediary; Forge modlauncher (Java 8-era) |

## 3. Milestones, in order

All new work goes into new revision directories (for example `native/mega263/`, `native/launcher-v263/`). `native/launcher-v231` and existing receipts stay frozen. 1.20.1, 1.8.9 and 26.3 keep their pinned routes as the baseline, and the generic routes are added beside them.

### M0. PC evidence tooling (no PS4 package)

- **Effort:** S–M (1–2 weeks). **Risk:** low.
- **Why first:** it turns the matrix from inference into measured data.
- **Deliverables:**
  - `tools/versions/fetch_meta.py`: downloads the manifest and version JSONs, checking each JSON's sha1 against the manifest. Mojang metadata only; nothing goes into Git.
  - `tools/versions/era_receipt.py`: per version, records javaMajor, LWJGL version and modules, hasSdl, hasGlfw, argument era, asset index id/type, logging file, mainClass.
  - `tools/versions/ClientScan.java` (ASM): for each client jar, the classfile major; LWJGL symbols referenced but missing from `lwjgl-orbis-*-3.3.1` and from game263's `lwjgl-*-orbis-*-3.4.3`; `java.awt`/`javax.imageio` references; whether any class is named like a pinned class (`enn`, `dcb`, `enq$a`, `ave`, `bpo`, `bho`, `bhp`) with a different hash.
  - `tools/versions/args_render_test.py`: renders `arguments.game/jvm` and `minecraftArguments` templates against a fixed identity.
- **PC verification:** run on 1.7.10, 1.8.9, 1.12.2, 1.13.2, 1.16.5, 1.17.1, 1.18.2, 1.19.4, 1.20.1, 1.20.4, 1.20.6, 1.21.1, 1.21.11, 26.1, 26.2, 26.3 and 26.4. Downloading the client jars needs the user's approval and stays local. Confirm 1.20.1/1.8.9/26.3 receipts match today's pins. Settle the 26.2 backend default and the 1.21.11 GL context version with `javap`.
- **Output:** `docs/evidence/version-eras-v263.json`. Nothing marked "verified".

### M1. Java 25 OpenGL probe on game263 (one switch)

- **Effort:** S. **Risk:** low; default unchanged.
- **Deliverables:** a game263 build that reads `/data/ps4java/launcher/v1/instances/<id>/graphics-opengl.ini` and passes `--graphicsBackend opengl` instead of `vulkan`. 26.3 then uses SDL_GL_CreateContext → (Orbis SDL GL) → Zink → RADV. Vulkan stays the default.
- **Files:** `native/mega263/game263_backend.py` (patch for `Game263.java` in a new revision), plus a `verify_contract.py` check.
- **PC verification:** class diff showing only the argument change; image scan for the SDL GL symbols and Zink.
- **PS4 test (user):** title screen, then a world, with the marker file present.
- **Why it matters:** it settles whether Java 25 + GL on Zink works at all, which is the main risk for 1.20.5–26.2.

### M2. Generalized Java 25 / SDL3 route: 26.4 and future SDL3 releases

- **Effort:** M (2–4 weeks). **Risk:** medium.
- **Deliverables:**
  - `OfficialGameInstall25` (new; replaces `Official263Install`'s constants): version, META sha1 (from the manifest), client sha1/size, asset index id and count, and `javaVersion.majorVersion == 25`, all from the JSON. Writes a per-instance receipt.
  - `Game25.java`: builds the classpath at runtime from the receipt (a `boot.jar` entry plus a child loader) instead of the `-Djava.class.path` built in by `build_game.py`. Arguments come from `arguments.game` with an allow-listed `arguments.jvm`. Version and asset index are no longer hard-coded.
  - Preflight checks game files against the JSON's sha1 receipt. The built-in sha256 rows stay only for package files.
  - `TransientBufferFix` becomes a shape check: apply only when exactly one deferred-destroy site is present, otherwise skip with a log line.
  - Mojang's `3.4.3-mojang` LWJGL artifacts are swapped for the Orbis 3.4.3 jars. M0's scan must show no missing symbols, or the Orbis build gets them added.
  - Frontend: `lc_launch_supported` accepts any version whose receipt says era = java25-sdl3, and routes it to the generalized binary. 26.3 keeps `game263.bin` and its existing route.
- **PC verification:** run 26.4 on the PC with `host_startup.py`-style startup using the Orbis-substituted LWJGL jars on desktop Java 25 (shape check only). Receipt tests for 26.3 and 26.4. 26.3 bytes and route unchanged.
- **PS4 test (user):** 26.4 new world and save/quit in its own instance. Do not open 26.3 worlds in it.

### M3. Generic Java 17 entry: 1.17–1.20.4, then 1.13–1.16.5

- **Effort:** M–L (4–6 weeks). **Risk:** medium.
- **Deliverables:**
  - `GenericGameInstall` (services jar), a generalized `OfficialGameInstall`: any manifest id with `javaMajor ≤ 17`, rules evaluated as os=linux, natives skipped, legacy natives map vs classifier natives handled, writes `instances/<id>/launch.properties` and a receipt.
  - `GenericGameStart`, a new class beside `RealMinecraftStart`:
    - argument templating for both eras through `LaunchIdentity`;
    - a child-first loader based on `LegacyLoader` that delegates only `java./jdk./sun./org.lwjgl./org.ps4java.`;
    - log4j pointed at the JSON's `logging.client` file, rewritten to be Log4Shell-safe;
    - pinned patches applied only when the hash matches, otherwise skipped (never thrown);
    - generic liveness: a "Render thread" exists plus at least 5 swap or session frames.
  - A new native link `game17g.bin` (same pattern as mega262's object swap). It accepts a per-instance config path, and its classpath has only the launch jar, Orbis LWJGL 3.3.1 and the probe/compat jars: no `/app0/runtime/minecraft-libs/*` and no intermediary-1.20.1. `game-c2.bin` and eboot stay byte-identical for the 1.20.1 baseline.
  - `handoff.cpp`: add the new target to the whitelist.
  - LWJGL work driven by the M0 scan: add any 3.3.2 deltas for 1.20.2–1.20.4; stubs for jemalloc (system allocator) and tinyfd; a GLFW compat-context default for requests that name no profile (1.13–1.16).
- **PC verification:** run `GenericGameStart` on desktop Java 17 with the Orbis-like classpath for 1.18.2, 1.20.4 and 1.16.5 to reach the title screen (catches loader, argument and log4j errors). Unit test the argument renderer. Confirm `game-c2.bin` and eboot are unchanged.
- **PS4 test order (user):** 1.20.4, then 1.18.2, 1.19.4, 1.17.1, 1.16.5, 1.13.2.

### M4. Generic legacy (LWJGL2) route: 1.6–1.12.2 vanilla

- **Effort:** M (3–4 weeks). **Risk:** medium.
- **Deliverables:**
  - `LegacyGenericGame`: JSON-driven `minecraftArguments` and asset index.
  - Assets: 1.7.x virtual assets materialized under `assets/virtual/legacy`.
  - Add-ons: `LegacyRepairs`, `LegacyTickIndex`, OptiFine, Joypad and Forge become add-ons gated by the 1.8.9 hash; on a mismatch they are skipped, not thrown.
  - `LegacyClassMapping` extended from the M0 AWT scan.
  - JInput and Twitch stubbed.
  - Safe log4j 2.0-beta9 configs.
- **PC verification:** facade coverage report from `native/legacy-runtime-v227/generate_bridge.py`'s unsupported list, intersected with each client's references. Desktop run on the facade where possible.
- **PS4 test (user):** 1.12.2, 1.7.10, 1.10.2.

### M5. Java 25 + GLFW/GL binary: 1.20.5–1.21.11, 26.1, 26.2

- **Effort:** L (6–10 weeks). **Risk:** high. **Depends on:** M1 passing.
- **Approach, decided by M1's result:**
  - (a) GLFW-on-SDL3 shim: implement LWJGL's `Java_org_lwjgl_glfw_*` JNI surface on game263's SDL3, which already has SDL_GL_CreateContext. One windowing stack; preferred if M1 shows the SDL GL path works.
  - (b) Port the eboot Orbis GLFW platform archive to LWJGL 3.3.3/3.4.1 headers and link it with the Java 25 core and the `java25_net_262.c` natives.
- **Deliverables:** `game25gl.bin`; Orbis LWJGL 3.3.3 and 3.4.1 jar sets (core, glfw, opengl, openal, stb, freetype; jemalloc/tinyfd stubs); runtime classpath from the receipt; the M3 generic entry ported to Java 25.
- **Option inside M5:** run 1.18–1.20.4 on Java 25 too, but only after performance is measured; Java 17 C2 stays the default for them.
- **PC verification:** M0 scan shows no missing GLFW/GL symbols for 1.20.6, 1.21.1 and 1.21.11; desktop Java 25 run with substituted jars; image scan for every JNI export the scan requires.
- **PS4 test (user):** 1.21.1 first (widest use), then 1.21.11, 1.20.6, 26.1, 26.2.
- **Follow-up (L, separate):** a Java 25 C2 build. Without it, 1.21.x runs on C1 only.

### M6. Fabric beyond 1.20.1 (optional)

- **Effort:** M. **Risk:** medium.
- **Deliverables:** per-version intermediary loaded in the child loader; FabricBoot no longer pinned to 1.20.1. Sodium, ImmediatelyFast and Controlify patches stay 1.20.1-only. Generic Fabric gets vanilla-level support with no mod-specific patches.

### H0–H8. Horizon on PS4 (parallel track; does not block M0–M5)

Order follows the horizon report. Estimate: 4–7 weeks to headless proof, about 3–4 months to playable, about 4–6 months to shippable experimental.

- **H0: toolchain and "hello std" PKG** (1–2 weeks).
  - Install rustup nightly ≥ 1.95 with rust-src.
  - `targets/x86_64-scei-ps4.json`: freebsd base, vendor scei, btver2, PIC, panic=abort.
  - `-Zbuild-std` staticlib linked through the game263 ld.lld + `orbis_crt1.o` + `orbis-tls-audio.ld` + create-fself pipeline.
  - `liborbis_rust_shim.a` provides: arc4random_buf/getentropy (from kern.arandom); accept4/pipe2/dup3 emulation; socket() that strips SOCK_CLOEXEC/NONBLOCK (FreeBSD 9 kernel); the openat family; statfs; getaddrinfo reused from game263's wrap.
  - Link-map check: fail the build if any Rust libc symbol binds to musl `libc.a`. This avoids the flock and IP_* mistakes documented in mega262.
  - The probe PKG tests threads, TLS, /data I/O, TCP, DNS, kqueue, a 512 MiB allocation and thread-stack limits.
- **H1: overlay and check build** (2–3 weeks).
  - winit 0.30.13 fork with a stub `platform_impl/orbis`.
  - arboard compiled out for scei.
  - `wasm-mods` feature in horizon-mod-host (about 11 sites; drops wasmtime 50.0.4 and libloading).
  - PS4 `guest-stack`: GUEST_STACK_BYTES cut from 128 MiB to about 8–16 MiB; about 30 threads × 136 MiB is not viable.
  - `system-allocator`; no `gles`.
  - `cargo tree` must show no aws-lc-sys, alsa, hidapi, x11rb or wayland.
- **H2: headless single-player on PS4** (1–2 weeks).
  - Flags: `--headless --developer-single-player --resources … --game-dir … --home …`.
  - Resources prepared on the PC by `horizon-prepare` from the owner's 26.3 client and server jars (needs Java 25 on PC; `.deps/jdk25-host` exists). Never shipped.
  - Pass: 20 TPS for 10+ minutes and a clean save, logs collected over FTP.
- **H3: Orbis winit window + wgpu-hal patch** (3–6 weeks, high risk).
  - wgpu-hal: `Entry::from_static_fn(vkGetInstanceProcAddr)`; `ext::headless_surface`; a marker handle mapped to `vkCreateHeadlessSurfaceEXT`.
  - Reuse game263's `libvulkan_radeon.a`, `liborbis-compat.a` and the wsi_/sceVideoOut wraps.
  - Run `--gpu-diag` first, then the title screen.
- **H4–H5: input and audio.** Pad state injected into `Pads.injected`, later a gilrs-core Orbis backend. A cpal fork with sceAudioOut.
- **H6: memory.** mimalloc on a direct-memory arena (`mi_manage_os_memory`); worker caps.
- **H7: online play.** The user's own MSA client ID, never Horizon's.
- **H8: launcher integration.** A `horizon` loader for 26.3 in `store.cpp` (`lc_launch_supported`/`lc_version`), `platform.cpp` routing, a `/app0/horizon263.bin` whitelist entry in `handoff.cpp`, and a PC helper `tools/horizon/prepare_and_upload.py`.
- **Licensing (2–4 days):** Horizon is LGPL-3.0, statically linked. Publish the full port source, relinkable objects, the link command and target JSON, LGPL §4(e) installation information, and `THIRD_PARTY_NOTICES.md`. Run `scripts/repository-audit.py` before any push.

## 4. Risks

- **No hardware coverage.** Every "likely" in the matrix is a PC inference, and each version needs a manual PS4 run by the user. AGENTS.md forbids treating a menu or a coloured screen as a pass.
- **The baseline can regress.** Touching `eboot.bin`, `game-c2.bin`, the store routing or the success check can break 1.20.1 or 1.8.9. Mitigation: new binaries and classes only, byte-identity checks on the frozen ones, and the C1 fallback markers kept.
- **Java 25 is C1-only**, so 1.20.5–1.21.x and 26.x may be slow on the 1.6 GHz Jaguar. Java 17 games stay on C2 unless measured otherwise.
- **Memory.** The PS4 has about 4.5 GiB of direct memory and about 263 MiB of flexible memory. Newer versions and Horizon (1.27 GiB resident on PC) use more. Thread stacks and mmap-based allocators may draw from flexible memory.
- **GPU.** RADV on GFX7 Liverpool:
  - for Vulkan 1.2, 26.x needs features such as dynamic_rendering and synchronization2;
  - Zink needs GL 3.2/3.3 core for 1.17+ and a compat context for ≤1.16;
  - Horizon brings a new SPIR-V corpus from naga.
- **Mojang's rebuilt LWJGL artifacts** (`3.4.1-mojang`, `3.4.3-mojang`) can diverge from the Orbis builds with each release. Every update needs the M0 scan.
- **Worlds.** Version isolation is mandatory: never open an older world in a newer game; each version gets its own instance and save dir. `UsbContent`'s DataVersion check must become per-version, not removed.
- **Log4j < 2.17** (1.7–1.18.0) must use Log4Shell-safe configs.
- **Horizon upstream moves fast**, as do its LGPL obligations. Rebase cost is ongoing, and its resources cannot be redistributed.

## 5. What to do first in 2.63

Keep the 2.62 binaries for 1.20.1, 1.8.9 and 26.3 byte-identical, and record that in the 2.63 receipt.

1. **Build the M0 tooling on the PC** and commit `docs/evidence/version-eras-v263.json`. This decides the LWJGL gap lists (3.3.1 vs 3.3.2; 3.4.3 vs 3.4.3-mojang) and the 26.2 and 1.21.11 GL questions before any native work. Client jar downloads need the user's approval and stay out of Git.
2. **Ship the M1 switch** in game263: `graphics-opengl.ini` → `--graphicsBackend opengl`. Default stays Vulkan. It is one small change and the result decides how M5 is built.
3. **Start M2 for 26.4** in `native/mega263/`: JSON-driven `OfficialGameInstall25`, a runtime-classpath `Game25`, the TransientBufferFix shape check, and frontend acceptance of java25-sdl3 receipts in a separate instance. 26.4 is the current release and the only new version that reuses an existing runtime unchanged in kind.
4. **Ask the user for one PS4 confirmation of C2 on 1.8.9 and on Fabric.** 2.62 moved them to C2 without hardware evidence. Do this before any generic Java 17 work builds on `game-c2.bin`.
5. **Optionally, in parallel and without a PS4 package:** install the Rust toolchain and produce the H0 target JSON plus a link-map check of a hello-std staticlib through the existing link script. Defer the probe PKG until the user wants the Horizon track.

Do not start M3 until steps 1–4 have results. Do not mark any new version "verified" in `lc_version` without physical evidence from the user.

## Files relevant to this roadmap

- `H:\JAVA PS4\AGENTS.md`
- `H:\JAVA PS4\docs\alilauncher-mega262.md`
- `H:\JAVA PS4\native\mega262\build_front.py` (the real 2.62 routing patch)
- `G:\OrbisCraft-Builds\alilauncher-frontend253\run-20261120T184521833797Z\frontend-source\core\store.cpp` (about lines 149–167)
- `G:\OrbisCraft-Builds\alilauncher-frontend253\run-20261120T184521833797Z\frontend-source\core\platform.cpp`
- `G:\OrbisCraft-Builds\alilauncher-frontend253\run-20261120T184521833797Z\frontend-source\auth\handoff.cpp`
- `H:\JAVA PS4\native\minecraft-263\game\java\Game263.java` (line 19 forces `--graphicsBackend vulkan`)
- `H:\JAVA PS4\native\minecraft-263\game\build_game.py`
- `H:\JAVA PS4\native\minecraft-263\game\host_startup.py`
- `H:\JAVA PS4\native\minecraft-263\sdl\SDL_orbisvideo.c` (lines 91–93)
- `H:\JAVA PS4\native\launcher-v231\fabric\generated\RealMinecraftStart.java`
- `H:\JAVA PS4\native\legacy-runtime-v227\generate_bridge.py`
- `G:\OrbisCraft-Builds\horizon-src\repo` (commit `0948b371…`, `research-lock.json`)
