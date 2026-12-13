# AliLauncher Mega Dev 2.59

AliLauncher — created and maintained by AliHashemYT.

## Physical evidence from 2.58 (PS4, 2026-12-13)

**Minecraft 26.3, run j25-2916312289:** this is new progress. The Java 25 VM
started, Vulkan initialized on RADV Liverpool, shaders compiled, and the game
rendered the red Mojang screen for 133 client ticks. Minecraft then crashed with
`GpuDeviceLossException: VK_ERROR_DEVICE_LOST: Failed to present image`. That is a
GPU hang or fault in the driver path, not a Java failure. The 2.58 image-gate fix is
confirmed on hardware.

**Vanilla 1.20.1 C2, run 1797150446187838:** this is new progress. The legacy
verifier fix is confirmed. Minecraft ran through DataFixerUpper bootstrap (about 49 s,
10 Parallel GC collections). HotSpot then aborted with
`Native memory allocation (malloc) failed ... ChunkPool::allocate` while C2 compiled
`ClassReader::readCode`. The C2 executable linked the C1 game's `native_heap.o`
(`sceLibcHeapSize` = 256 MiB). The Java heap was healthy.

## 2.59 change

The C2 executable links a copy of that heap object with the pool raised to 512 MiB.
Only two fields change: the size and its JSON report. The build reads the linked
`sceLibcHeapSize` back from the ELF. The C1 game, the 26.3 game and the Java 25 image
are unchanged from 2.58.

## 26.3 device loss: not fixed in 2.59

CyreneLauncher (reviewed for ideas only; its repository has no license, so no code
was copied) reached 26.3 title and world after extensive RADV changes for the PS4. One
of those changes handles oversized command submissions with chain-to-fence. AliLauncher
passes submissions straight through (`native/gpu/v107/submission.c`). Oversized or
mis-chained submissions are the leading hypothesis for the device loss. This is
unconfirmed: the trace has no submission-size telemetry. The next step is a
driver-level submission splitter with size tracing, written independently.

## Physical test

Install 2.59 and start Vanilla 1.20.1 - C2 Parallel GC. Report the furthest screen.
26.3 is expected to behave as in 2.58.
