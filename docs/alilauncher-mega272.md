# AliLauncher 2.72

2.71 ran on a PS4 (fw 11.00) on 2026-12-16. Two games stopped, and both for the same reason.

## What the PS4 showed

- **Minecraft 26.4 with Fabric, Sodium and Controlify** passed Fabric, the mods and the title screen for the first time and
  started to make a world. Then Java stopped: `Failed to reserve memory for metaspace` (64 MiB). 128 MiB of class memory
  were in use.
- **Minecraft 1.20.1 with Fabric** stopped 98 seconds after the start: `malloc failed to allocate 32744 bytes`, while C2
  compiled `Blocks.<clinit>` (40041 bytes). The 2.58 crash of 2026-12-13 was compiling the same method.

The PS4 has a big pool (direct memory, 4.5 GiB) and a small one for ordinary anonymous memory. Only Java's game heap used
the big one. Class memory, compiled code, thread stacks and the compiler shared the small one.

## What changed

- Class memory blocks come from direct memory. If that fails, anonymous memory is used as before. Compiled code stays in
  anonymous memory because it has to be executable.
- The Java 17 games do not compile static initialisers (`-XX:CompileCommand=exclude,*::<clinit>`). They run once. With
  `-XX:-TieredCompilation`, Java 17 skips its own limit for huge methods.

Only `game25.bin`, `game263.bin`, `game-c2.bin` and the version number in `eboot.bin` differ from 2.71.

## Checks

On a PC: the routing of every request size with a stand-in for the PS4 kernel, the compile of a huge static initialiser
with and without the new option, the same symbols as in 2.71, and the package checks. **2.72 has not run on a PS4 yet.**
