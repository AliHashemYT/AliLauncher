# AliLauncher 2.65: more workers for 26.4, and measurements

## What 2.64 showed on the PS4

Run `j25-2907386683` (26.4, new world):

- The lock, the workers and the distances all took effect: `ALI264 workers: max.bg.threads=3` and `defaults lowered
  to 8/6`; options.txt now has `graphicsPreset:"custom"`, 8 and 6.
- Spawn preparation took 9.4 s, down from 46 s in 2.63.
- Exploring is still too slow to see ahead: the server logged `Can't keep up! ... 40 ticks behind`.

## What 2.65 changes

Only `game25.bin` and `/app0/game25/boot.jar`.

- **6 processors, 4 workers.** The JVM now sees the 6 cores the console gives a game (`-XX:ActiveProcessorCount=6`,
  was 4). Game263 sets `max.bg.threads=4` when the pipeline lock is in, so Minecraft runs 4 chunk workers. That
  leaves a core for the server thread and one for the render thread. Without the lock, game25.bin's 1 still applies.
- **GC and safepoint log.** `port25/j25-<run>-gc.log` (1 MiB cap): every SerialGC pause and its length.
- **GameSampler** (boot jar). While a world is open, every 2 seconds it takes each thread's stack and counts, per
  group (Server thread, Render thread, Worker-Main, IO-Worker), the thread state and the frame the thread is in.
  Every 30 seconds it writes `ALI265_PROFILE` / `ALI265_GROUP` / `ALI265_FRAME` lines to java.log, with GC count,
  GC time and heap in use. This shows whether the server thread is short on CPU, stopped by GC, or waiting.

## Checks

- `native/mega265/test/run_test.py 26.4`: 29 checks. These are the 2.64 checks plus the sampler: it names a busy fake
  "Server thread"'s method and prints the GC fields.
- All 2.63 gates in `build_game25.py`; the binary contains `ActiveProcessorCount=6` and the GC log option.

## Next

The larger lever is the JVM itself: Java 25 on the console is C1 + SerialGC, while the Java 17 build that runs 1.20.1
well is C2 + ParallelGC. The 2.65 measurements decide how much each part (compiler, GC, thread count) matters.
