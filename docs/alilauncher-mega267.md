# AliLauncher 2.67

Created and maintained by AliHashemYT.

## Why 26.4 still froze in 2.66

On a 2.66 run, 26.4 crashed after 19 minutes with `OutOfMemoryError: unable to create native thread` (crash report 2026-12-14 22:09). It was not a Java heap problem:

- Each thread on the PS4 uses a 2 MiB stack and objects from a small per-process pthread pool.
- Minecraft's IO-Worker and Download pools are `newCachedThreadPool`s: no limit, and they grow in bursts (save, chunk IO).
- On the title screen, Realms polls over HTTPS every 10 s. Every new HTTPS connection starts a short-lived JDK thread (`HandshakeCompletedNotify-Thread`).
- The crash came 15 s after render distance went from 8 to 18.
- 2.66 had capped only Netty and the common ForkJoin pool.
- The VM's own "pthread_create failed" line was lost: the C1 JIT log filled the 1 MiB vm.log in the first minute.

## Changes

**game25.bin / boot.jar (26.4):**
- `IoPoolCap`: rewrites one instruction of `Util.makeIoExecutor`, so IO-Worker and Download use at most 4 threads each. Idle threads still end after 60 s. The change is shape-checked; on any mismatch nothing changes.
- `OptionsGuard`: at every launch, turns Realms notifications off and limits render distance to 12 and simulation distance to 8. Lower values the player chose are kept.
- Logging: no JIT compilation log; vm.log cap raised to 8 MiB; `os+thread` at info level.
- `-XX:-UseDynamicNumberOfCompilerThreads`: compiler threads are no longer started and stopped during play.

**eboot.bin / game-c2.bin (frontend):**
- "Fabric Custom 1.20.1" used to create an empty Fabric instance. It now gets the same Fabric + Sodium 0.4.10 + Iris + Controlify set as Fabulously Optimized, which is the set the launcher's compatibility patches are pinned to.
- The launcher jar is unchanged.

**RECOMMENDED-SETUPS.md:**
- Corrected. 2.66 said plain Fabric came with mods; it did not.
- Explains why Fabric + Sodium + controller exists only on 1.20.1 for now.

## Fabric + Sodium + controller per version

| Version | Status in 2.67 |
|---|---|
| 1.20.1 | Every Fabric instance (Fabulously Optimized and Fabric Custom) |
| 26.4, 26.3 | Upstream exists (Fabric Loader 0.20.1, Sodium 0.9.4, Controlify 4.1.0 + YACL 3.9.12). The Java 25 route is vanilla only. See the port list below. |
| 1.8.9 | No Sodium or Fabric controller mod exists. The Forge "1.8.9 Controller" profile (Joypad/SplitScreen) is the equivalent. |

What porting Fabric to the 26.x route takes:
- a Knot entry point in boot.jar;
- `TransientBufferFix`, `JnaBootstrapFix`, `PipelineCompileLock` and `IoPoolCap` rewritten as mixins, because Knot loads game classes in its own loader;
- the Fabric jars as compiled-in package rows (`java25_identity.h`);
- removing the `lc_launch_supported` / `lc_version_locked` gates for game25;
- statically linked SDL JNI natives for Controlify;
- testing Sodium's experimental Vulkan mode on Mesa RADV for Orbis.

## Build

```
python native/mega267/front/build_front.py
python native/mega267/front/build_c2.py
python native/mega267/build_game25.py          (uses artifacts/sdl-input-266.json)
python native/mega267/test/run_test.py 26.4
python native/mega267/package.py
python native/mega267/deliver.py
```

## Known side effects (from review)

- Realms world upload may time out: its upload workers and its HTTP client share the 4-thread Download pool.
- Slow or missing network can delay sounds and skins until the 5 s HTTP timeouts end. Nothing blocks the render thread.
- No deadlock was found in the 26.4 code that uses either pool.

## Not verified

These changes have not been tested on a PS4.
