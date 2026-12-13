# AliLauncher 2.62

Built on 2.61. Changes `eboot.bin` (launcher), `game-c2.bin` (Java 17 C2 game) and `game263.bin` (Minecraft 26.3).

## Every Java 17 game on C2 + Parallel GC

2.61 PS4 test: "Vanilla 1.20.1 - C2 Parallel GC" plays well. 2.62 starts every non-26.3 instance with
`/app0/game-c2.bin`. That binary is the same launcher/game link as `eboot.bin`, with only the Java core
replaced, so 1.8.9, Fabric and Forge profiles take the same game paths as before.

These stay on C1 + Serial GC:

- the "Vanilla 1.20.1 - C1 comparison" profile (`i-c1-1201`), kept as a known-good fallback;
- an instance whose folder holds `runtime-c1.ini`
  (`/data/ps4java/launcher/v1/instances/<id>/runtime-c1.ini`);
- every instance, while `/data/ps4java/launcher/v1/runtime-c1.ini` exists.

The marker files can be empty and can be created over FTP.

Source: `native/mega262/build_front.py`. It recompiles `core/platform.cpp` and repeats the 2.53 link with
that one object replaced.

`game-c2.bin` has to be relinked too. Its C2 bootstrap only starts the VM when `ali_c2_game_profile()`
returns true, and that function is part of the same platform object. The 2.61 copy accepted only
`i-c2-1201`, so the new routing alone would have made every other instance stop with code 22.
`native/mega262/build_c2.py` relinks it with the 2.62 object and checks that the old id comparison is gone.
The pre-delivery review caught this.

## Minecraft 26.3

From the 2.61 run (j25-2876880369):

- **Create New World failed** with `IOException: Invalid argument` in `UnixFileDispatcherImpl.lock0`.
  The Java 25 channel archive built `lock0` against the SDK's `fcntl.h`. That header uses Linux's
  `struct flock` field order and lock types, while the console kernel is FreeBSD 9.
- **Multiplayer failed** with `UnsatisfiedLinkError: sun.nio.ch.Net.getInterface4` (LAN discovery).
  After that, every Esc threw a NullPointerException because the screen never finished initializing.

Found before the console hit them, by scanning the image and the 26.3 client:

- **World loading** calls `FileStore.getUsableSpace` (`checkForLowDiskSpace`). The mount-table and
  `statvfs` natives were missing, and the resulting Error escapes Minecraft's `catch (Exception)`.
- **Socket options:** Java's option table holds Linux numbers for IP-level options. For example IP_TOS is
  1 instead of 3, and IP_MULTICAST_IF/TTL/LOOP are 32/33/34 instead of 9/10/11. They are translated now.
- **Other missing natives:** file times (server resource packs), links, mapped-buffer natives (`force0`
  msyncs the range, as upstream does; the descriptor Java passes there is deliberately invalid), the
  datagram dispatcher and NetworkInterface. NetworkInterface reuses the console implementation the
  Java 17 runtime has used since 1.71.

`native/mega262/java25_net_262.c` declares the FreeBSD structures itself and calls the kernel's entry
points (`_fcntl`, `_fstatfs`, `sceKernelFutimes`/`Utimes`, sockets). The archive's own
`lock0`/`release0`/`setIntOption0`/`getIntOption0` are renamed out of the way in a copy of the archive.
The build fails if the image scan still reports any added native as missing.

What is still unimplemented, and why it doesn't matter here:

- `isReachable0`, `PortConfig` and `DefaultProxySelector.init`: Minecraft doesn't call them.
- Unix-domain sockets, `openat`-family natives and xattr: not advertised, so Java never selects them.
- `link`/`symlink`/`readlink`: the console's application kernel interface doesn't offer them, so these
  answer ENOSYS as an IOException. Minecraft's file fixer then copies instead of linking.

## Pointer and camera timing

The pointer and camera now move over the real time between frames, with a 25 ms low-pass while the stick
is held, and stop the moment the stick is released.

The pre-delivery review showed that the reasoning I first gave for this was wrong. The pad is polled
inside the per-frame pump, so the old timing already followed frame time. There was no 125 Hz aliasing.
This change makes the motion steadier and the release sharper, but it may not remove the jitter.

The 2.61 driver log shows menus at about 57-58 fps against a 60 Hz vsync. Frames that miss vsync are
shown twice, and a moving pointer then visibly hitches. If the pointer still looks jittery in 2.62, frame
pacing is the next thing to fix.

## Test

1. **26.3 Vanilla:** create a world and play. Then open Multiplayer and back out with Esc. Check the
   pointer in menus and the camera in game.
2. **Any other instance** (1.8.9, Fabric, ...): it now runs on C2. If one misbehaves, the C1 comparison
   profile and `runtime-c1.ini` are the fallback.

Collect logs:

    python native/mega262/collect_game.py --host 192.168.1.38
    python native/mega262/collect_c2.py --host 192.168.1.38
