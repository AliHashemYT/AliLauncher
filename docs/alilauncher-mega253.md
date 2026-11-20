# AliLauncher Mega Dev 2.53

AliLauncher — created and maintained by AliHashemYT. Private development candidate for the base PS4 on firmware 11.00.

## What changed

- Two clean Vanilla 1.20.1 comparison profiles use separate game directories. The C1 profile launches the existing game runtime. The C2 profile launches game-c2.bin in a fresh process using an embedded C2 VM, Parallel GC with two GC workers, and two compiler threads. Both start with the same 1536 MiB maximum heap. The existing default and profiles retain their previous routing.
- The C2 game links the same patched HotSpot core used in the standalone 2.52 hardware test, with game-specific native library resolution and JNI telemetry compiled against its VM headers. The new game executable has its own native layout and requires a hardware test.
- The genuine 26.3 Java 25 client has the three OpenJDK UnixDispatcher native methods needed for socket creation and closure. In the previous physical run, session j25-2962517043, DNS resolution and default TLS context initialization completed. The first HTTPS socket failed with UnsatisfiedLinkError on UnixDispatcher.init. Gate 11 exited before the game entry point.
- USB enumeration continues through directory pages containing only deleted or dot entries. The scanner checks the storage-service mapping and both standard mount namespaces. An empty directory in the FTP service does not establish whether the drive is visible to the game process.
- The per-instance memory dialog gives the focused choice a visible highlight and lets the controller reach Cancel. GPU allocations continue to use the existing native allocator.
- Native Java 21 and 25 cache repair checks the actual installed files against inventories derived from SHA-256-pinned Orbis archives. Repair preserves the previous tree. Downloading a runtime and activating it in a game are separate operations.

## Physical test

1. Open **Vanilla 1.20.1 - C2 Parallel GC**. Use a new disposable world with a recorded seed. Record resolution, render distance, graphics settings and route. Explore for three minutes once the world is controllable, then Save and Quit, reopen and Quit Game. If startup fails, leave the error visible for collection.
2. Repeat in **Vanilla 1.20.1 - C1 comparison** with the same seed, world settings, movement and camera route. Compare fresh generation separately from reopening. Use the same physical console and connected peripherals for both runs. Compare game frame timing, GC pauses, chunk activity, world-entry time and observed stutters before selecting a default.
3. On a disposable instance, open **Content → Files / USB → Rescan USB**. Check for the actual files. If present, copy a disposable folder into the instance and export it to USB. The expected result is the same file contents and directory structure on both sides.
4. Launch the separate **Minecraft 26.3 Vanilla** instance. Report the last startup stage or exact error. A title-screen pass requires the actual visible Minecraft menu. This test does not require opening a world.

The 2.52 standalone C2 and Parallel GC test passed on the development PS4. Actual C2 Minecraft performance, the 2.53 USB result and the Minecraft 26.3 title require new physical results. Java 21/25 installer and UI regression checks run on the host. The experimental profiles start empty. The existing 2.52 PKG is the rollback package.
