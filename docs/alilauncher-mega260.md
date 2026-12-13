# AliLauncher Mega Dev 2.60: Minecraft 26.3 GPU submissions are split instead of refused

AliLauncher, created and maintained by AliHashemYT.

## What 2.58 showed on the PS4

Minecraft 26.3 started Java 25 and Vulkan and drew the red Mojang loading screen for about
7 seconds (133 game ticks). It then stopped with `GpuDeviceLossException
VK_ERROR_DEVICE_LOST: Failed to present image`.

The driver log for that run (`sdl-26141883767-driver.log`) names the cause. From the first
frame after loading, every submission was refused:

    orbis-drm: submission does not fit the 524288 dword staging buffer - chunk 1 of 3, ...

The Orbis RADV port copies each submission into one 2 MiB staging slot, because one flat
command buffer per `sceGnmSubmitCommandBuffers` call is the only shape proven on this
console. Minecraft's command stream after loading is larger than 2 MiB. RADV treats a
refused submission as a lost device, so the next present failed. The "GPU has not finished
submit #353" line in the same log is a side effect. The refused submission gave its
sequence number back, so the hang detector looked for a submission that was never sent.

The 2.59 C2 run is not in this evidence. The PS4 still holds only the 2.58 C2 crash.

## The change

Only the driver object `ac_orbis_drm.c.o` inside `libvulkan_radeon.a` changes, and only for
the 26.3 executable. The Java 17 games keep their proven driver.

- `native/mega260/orbis_split.h` walks RADV's command stream with the flattener's own
  rules: the same packet parsing, chain following, padding-NOP and odd-tail handling. It
  records each packet range as a pointer into RADV's own IB memory, so no large buffer is
  allocated. It then cuts the ranges at packet boundaries into pieces of at most
  393,216 dwords (3/4 of a slot) and 16 segments. It never cuts inside a `COND_EXEC`
  window, and it refuses a chain cycle instead of looping.
- `native/mega260/patch_drm.py` derives the 2.60 source from the frozen 2.14 source with
  checked single-occurrence edits:
  - The old submit function becomes `orbis_submit_one`, unchanged except for one return
    code. The "does not fit" refusal returns `-E2BIG`, so it can be told apart from other
    failures.
  - The new `ac_drm_cs_submit_raw2` takes a whole-submission lock and calls
    `orbis_submit_one`. On `-E2BIG` it submits the pieces in order, each through
    `orbis_submit_one`. So each piece is still one flat command buffer with its own
    end-of-pipe fence.
  - Wait-syncobjs go with the first piece. Signal-syncobjs and the returned sequence number
    go with the last.
  - The "does not fit" log line is limited to four reports. The split path logs a summary
    for the first eight splits.
- Registers persist between submissions on the one graphics ring. RADV itself chains IBs
  between arbitrary packets, so a packet boundary is a valid place for a submission to end.

## Checks on the PC

- `test_split.c` ran 402 cases: random chained streams with chain packets, padding NOPs in
  front of chains, dead packets after chains, `COND_EXEC` windows, type-2 tails and
  truncated packets.
  - It uses a copy of the 2.14 flattener as the reference.
  - The pieces, re-flattened one at a time, reproduce the flattened stream exactly.
  - No piece is over its size or segment limit, and no cut lands inside a `COND_EXEC`
    window.
  - It includes a 2.6-million-dword stream cut into slot-sized pieces, and a two-IB chain
    cycle, which is refused.
- `build_game263.py`:
  - Reproduces the delivered 2.14 driver object byte for byte first, then compiles the 2.60
    source with the identical command.
  - Replaces one archive member and asserts that every other member is byte-identical.
  - Rebuilds the identity units with a v260 identity and relinks game263 from the 2.58 link
    command.
  - Checks that the 2.58 image gate still matches the packaged image.

This is PC evidence. Whether the GPU executes the pieces correctly has not been measured on
the PS4 yet.

## What to test

Install `AliLauncher-Mega-Dev-2.60.pkg` as an upgrade and play **Minecraft 26.3 Vanilla**.
Report how far it gets: the title screen, the menu, any error or a return to the launcher.
No world needs to be opened. Then also run **Vanilla 1.20.1 - C2 Parallel GC**, which carries
the 2.59 memory fix and has not been tested yet.
