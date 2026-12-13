# AliLauncher Mega Dev 2.61: 26.3 world creation and pointer, C2 GC threads

AliLauncher, created and maintained by AliHashemYT.

## What 2.60 showed on the PS4

- **Minecraft 26.3 booted to its menus.** Splitting oversized GPU submissions fixed the 2.58
  device loss.
- **No pointer was visible in 26.3.** The DualShock still moved a virtual mouse and clicks
  landed. SDL's Orbis video driver has no cursor, and nothing else drew one.
- **26.3 "Preparing for world creation" never ended.** This was not slow generation. The click on
  Create New World threw `UnsatisfiedLinkError: sun.nio.ch.FileKey.init(FileDescriptor, long[])`
  from `DirectoryLock.create`: Minecraft locks the world folder with `FileChannel.tryLock`, and
  the Java 25 native registry lacked that method (run `j25-2945604320`).
- **1.20.1 on C2 + Parallel GC worked, with poor FPS.** The GC log of run `1797179844368815`
  shows young collections about every 1.2 s in play. Each was a ~100 ms stop of the whole game on
  2 GC threads, which is the stutter. There was also one 4.3 s full collection.

## Changes

### 26.3: missing Java 25 natives (`native/mega261/java25_nio_261.c`)

`scan_natives.py` lists every native method in the packaged Java 25 image and compares it with
the linked registry. Most of the gaps are VM-registered intrinsics or features Minecraft does not
use, such as IPv6, UDP, xattrs and Unix-domain sockets. Three gaps are on file paths Minecraft
can take, and 2.61 adds them:

| Native | Upstream use |
| --- | --- |
| `sun.nio.ch.FileKey.init` | `FileChannel.lock/tryLock`: world folder lock (`session.lock`) |
| `sun.nio.fs.UnixNativeDispatcher.fstat0` | attributes of an open file |
| `sun.nio.fs.UnixFileSystem.bufferedCopy0` | `Files.copy` |

They call `sceKernelFstat`, `sceKernelRead` and `sceKernelWrite` directly. Stat uses the explicit
120-byte Orbis layout the Java 17 runtime has used since 1.61, inside guard words. Failures
become the exceptions upstream throws. The native table is regenerated in sorted order with the
three entries added.

The build fails if the scan still finds any of the three missing.

### 26.3: software cursor

- `patch_wsi.py` derives the present code from `native/minecraft-c1-v176/wsi_orbis.c`. The
  build first reproduces the delivered object from that file byte for byte.
- After the GPU finishes a frame and before the flip, a 12×19 arrow (black outline, white fill)
  is written into the scan-out image. It is 2× at 1080p.
- The game's graphics unit supplies the position from SDL (`ali263_cursor_query`). It reports
  nothing while Minecraft has captured the mouse (in game) or hidden the cursor, so no arrow is
  drawn during gameplay.
- The hook is a weak reference. Nothing else that links the archive is affected.

The 2.60 submission-splitting driver object is kept unchanged.

### C2: four GC threads

- `-XX:ParallelGCThreads=2` becomes `=4`. The VM uses 4 of the 6 allowed cores, and nothing else
  runs during a stop-the-world pause.
- The string is patched in the C2 bootstrap object (same length), and the executable is relinked
  from 2.59.
- The build checks that exactly one byte of the executable differs from 2.59.

## Not changed

- UDP and multicast natives are still missing. LAN world discovery and "Open to LAN" in 26.3
  fail in their own threads, not in single-player.
- World generation speed itself is unchanged. The 26.3 slowness the user saw was the failed
  lock, not generation.

## What to test

1. Install `AliLauncher-Mega-Dev-2.61.pkg` as an upgrade.
2. **Minecraft 26.3 Vanilla:**
   - Check that a pointer shows in the menus.
   - Create a new world and say whether it loads, how long it takes, and how it plays.
3. **Vanilla 1.20.1 - C2 Parallel GC:** say whether the stutter is better.
