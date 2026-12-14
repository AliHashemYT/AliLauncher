# AliLauncher 2.64: faster chunk generation for 26.4 (game25)

## What the PS4 showed

2.63 run `j25-2869849157` (26.4, new world): it took 25 s to select a spawn and 46 s to prepare the spawn area, and
chunks loaded slowly while exploring. The log shows only two background workers, and the integrated server set view
distance 16 and simulation distance 12.

Three causes, in order of effect:

1. **One worker.** game25.bin passes `-Dmax.bg.threads=1`. 2.55 added it for 26.3 because parallel pipeline compiles
   on the background workers (shaderc, then Mesa inside `vkCreateGraphicsPipelines`) ran out of native memory
   (`docs/alilauncher-mega255.md`). In 26.4 the same pool (`Util.backgroundExecutor`, size
   `clamp(cores - 1, 1, max.bg.threads)`) also generates and meshes chunks, so all chunk work ran on one thread.
2. **Distance 16 / 12.** These come from 26.4's default graphics preset, "fancy", which Minecraft applies again at
   every start (`Minecraft.<init>` calls `applyGraphicsPreset` with the saved preset). That is about 1,089 chunks to
   generate and mesh around the player; distance 8 is about 289.
3. **C1 + SerialGC.** The Java 25 build on the console has no C2 or ParallelGC. That is a separate, larger milestone
   (roadmap: Java 25 C2), not part of 2.64.

## What 2.64 changes

Only `game25.bin` and `/app0/game25/boot.jar`. eboot.bin, game-c2.bin, the launcher jar, game263.bin and the 26.3
files are byte-identical to 2.63.

- **PipelineCompileLock** (boot jar). Rewrites `PipelineBuilder.compilePipeline(RenderPipeline, Subpass,
  ShaderSource)` so its body runs inside a `static synchronized` method. That is the one path to both native
  compilers, so at most one pipeline compile runs at a time, as under 2.55. The class is shape-checked like
  JnaBootstrapFix: missing class or method means not installed; an unexpected shape fails with a message.
- **Three workers when the lock is in.** Game263 sets `max.bg.threads=3` before Minecraft first loads `Util`. With
  `ActiveProcessorCount=4` the pool is `clamp(4 - 1, 1, 3) = 3`. If the lock is not installed, the 2.55 value of 1
  from game25.bin stays.
- **Console distances, once per instance.** GameDistances sets the preset to "custom", render distance 8 and
  simulation distance 6. "custom" keeps every other fancy setting, and Minecraft's preset step does nothing for it:
  - a new `options.txt` when there is none, with the client's data version (so Minecraft runs no options data fixes);
  - in an existing one, only when it is still on fancy (or has no preset line, which loads as fancy) at 16 and 12.
    Exactly those three lines change.

  Any other preset or distance the player chose is left alone.
  An adversarial review caught that changing only the two distance lines would have been undone by the fancy preset
  at the next start; the host test now runs on the reporter's real `options.txt`. A marker file (`.alilauncher-game25-distances-v1` in the instance's game
  folder) makes this run once, so a value set later, even 16, is never changed again.

## Checks

- `native/mega264/test/run_test.py 26.4` (host JDK 25, real 26.4 classpath): the rewrite on the real
  `PipelineBuilder`, defined and verified by the JVM; flags of the three methods; a second thread's compile waits
  while the lock is held, then runs the original body; all GameDistances cases.
- `build_game25.py` reruns every 2.63 gate: boot link check for 26.4, native scope scan, symbol and string checks,
  and the image gate.
- `package.py` asserts that only game25.bin, game25/boot.jar, the SFO, alilauncher-build.json and the manifest
  change, and that the 16 game25 rows match the extracted package.

## What to look for on the PS4

- `java.log` should show `ALI264 pipeline lock: pipeline compiles run one at a time`, `ALI264 workers:
  max.bg.threads=3` and `ALI264 distances: ...`, and thread names up to `Worker-Main-3`.
- World creation and exploring should be clearly faster. If the game runs out of memory with three workers, the log
  shows `OutOfMemoryError` or a native allocation failure; 2.65 would then drop to two workers.

## Files

`native/mega264/`: `build_game25.py` (runs the 2.63 recipe with the new boot sources), `game25/*.java`,
`test/`, `package.py`, `deliver.py`, `verify_contract.py` and `verify_menu_deps.py` (2.64 receipt names).
