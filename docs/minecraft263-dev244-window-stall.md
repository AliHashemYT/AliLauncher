# AliLauncher Dev 2.44: preserve the real startup stacks and locate the wait

AliLauncher — created and maintained by AliHashemYT.

## Physical 2.43 evidence

Run `j25-2954944108`, child `sdl-18916838184`, matches build
`alilauncher-minecraft263-v243-32cfe9aafa8c4b60`. The creator reports black output.
Both early hash checks pass. JVM creation returns 0 at 9.889094 seconds.
The properties/memory queries return, VMA creation returns VK_SUCCESS at
47.644696 seconds, and SDL window creation returns nonnull at 47.855195 seconds.
These are useful startup passes, not HDMI/title/gameplay verification.

At native elapsed 1,742.598715 seconds there are still zero submitted frames,
zero VideoOut acknowledgments and no recorded main return, VM destruction or
process exit. From 180.272535 to 1,742.598715 seconds, process getrusage reports
only 0.206326 CPU seconds over 1,562.326180 wall seconds (0.00013206 process
core equivalents). The status guards are 0. This supports an almost idle startup
wait, not sustained computation; it does not identify a lock owner or thread.

The VM compilation log shows observer methods executing at approximately
62/92/122 seconds of VM uptime and its thread exiting at 152.230 seconds.
However no snapshot text reached the captured Java output, and the bounded
instance-log lookup retrieved neither latest.log nor debug.log. The exact number
of completed snapshots and actual main-thread stack remain unverified. The game
replaces System.out; the old observer looked up that mutable stream each time.
Source and host tests establish that redirected output can lose these records.
No exact blocking SDL/WSI operation is yet proven.

See `docs/evidence/minecraft263-dev243-result.json`. Raw console, VM and optional
instance logs remain outside Git. Worlds and account storage are not read.

## Changes

- Capture the original PrintStream before invoking Minecraft and use that
  retained stream for bounded thread snapshots, request markers and observer
  errors. No raw thread names, source paths, arguments or messages are logged.
- Preserve all original boot-JAR entries, adding only the new observer class.
  The native startup invokes this class; the old observer is not also started.
- Add typed observations around eight following SDL window operations and six
  real WSI surface/swapchain operations. Together with the previous nine native
  boundaries this gives 23, each capped at eight entry/return pairs.
- Forward original arguments, outputs and return values unchanged. Preserve
  VMA, SDL, driver, shader and JVM implementations and assertions. No guessed
  mutex/driver rewrite, automatic exit or gameplay timer is added.
- Regenerate the single input table, early aliases and classpath from pinned
  inputs. Recompile the header-dependent executables and native observations.
  The complete extracted-PKG early/table regression is required again.

The host JVM verifies a real waiting-thread stack still arrives in the retained
stream after System.out is replaced, excludes its private label, and verifies
cooperative daemon shutdown. Fourteen extra typed forwarding wrappers are tested
with injected callees, including false SDL results, negative Vulkan errors,
VK_INCOMPLETE and output fields. Those are ABI/forwarding tests, not GPU tests.
The final ELF registration references must point to the actual wrappers.

## Limits and physical test

This repairs missing observations, not a confirmed black-screen root cause.
The actual Minecraft entry point remains selected. Physical title, audio,
controls, rendering and clean game shutdown remain unverified for 26.3.
No old game, world, account, profile, native archive or rescue package is reset.

After full verified delivery, install only
`/data/pkg/AliLauncher-Dev-2.44.pkg` as an AliLauncher upgrade. Play the existing
Minecraft 26.3 Vanilla profile and allow three minutes. Report Mojang/title,
an error/return or continued black. If still black, leave it open with FTP
enabled for collection; do not wait hours. No world loading/reset is required.
