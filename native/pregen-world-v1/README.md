# Pregenerated vanilla world control

This is a control fixture for measuring existing-world loading separately from generation. It is not evidence of PS4 gameplay or usable FPS. No PS4 connection has been opened by this work.

Use `artifacts/minecraft-pregen-world-v3.json` and its bound `manifest.json`. Earlier prepare revisions failed on validator representation checks; their source/logs are preserved. The successful validator is `world_check_v2.py`, and the root-callable staging helper is `stage.py`.

The source is the real original-signed-client saved demo from the completed `minecraft-world-final-host-v1` reference. A new immutable clone contains 24 files / 12,082,651 bytes including isolated launch settings. `session.lock` is excluded, and neither the original PC save nor any PS4 save is modified. The level metadata reports Minecraft 1.20.1, DataVersion 3465, WasModded 0, seed -343522682, spawn (-48,69,64), and player position (-37.5,76,66.5). All 529 stored overworld terrain chunks are full and lit; spawn/player 3x3 neighborhoods are full and lit. Every region allocation/compression/NBT/coordinate/version is checked, including entity and POI containers. A zero-byte lazy POI container is accepted without pretending it contains chunks.

The separate host reload reference, `artifacts/minecraft-pregen-world-host-v1.json`, clicked the real demo button in an isolated clone. The world/player appeared 7,447 ms after the menu click, remained present for 15,179 ms, and the original shutdown saved all three dimensions. The target desktop-class availability and native-AWT guard remained active; the signed client was unchanged. This PC timing must not be reported as a PS4 estimate.

`artifacts/minecraft-pregen-world-reference-v1.json` records 18 checks: actual container/chunk inspection plus malformed NBT/region headers/lengths/external-payload, path escape/session-lock/wrong-root, existing-profile overwrite and corrupted readback rejection. FTP tests use an explicit in-memory simulation and never access the console.

## Root integration

The new remote root is `/data/ps4java/performance-worlds/pregen-20261021t173123966252z`; game directory is its `game` child, and config is its `launch.properties`. The new world remains `game/saves/Demo_World` because the original demo button expects that name. The entire game directory is separate from `/data/ps4java/minecraft-1.20.1/game`.

The new config changes only `gameDir` from the original native config. Official-demo mode, exact version, client, assets, all 43 libraries, logging and demo restrictions stay unchanged. The current Java launcher already reads gameDir from this config, so no Java change is needed solely for the control.

Before native launch, root must:

1. Coordinate the single FTP connection, then invoke `python native/pregen-world-v1/stage.py --upload --host 192.168.1.18 --port 2121`. Without `--upload`, the helper only validates local files and opens no connection.
2. Require `artifacts/minecraft-pregen-world-delivery-v1.json` with `allFullReadbacksVerified=true`. It creates only the unused profile directory and refuses to overwrite or retry an existing profile. An interrupted partial destination stays preserved; use a fresh fixture/profile revision instead of deleting or replacing it.
3. In a new native build/header, change `MC_CONFIG_PATH` and its one preflight row from the old config to the new path/length/SHA. The manifest's `launchConfig` supplies the exact bytes and hash. Recompile the real Minecraft JNI adapter against that new header, because `session.cpp` rejects config paths that differ from `MC_CONFIG_PATH`.
4. Change the bootstrap's single `ps4java_mc_java(..., config, ...)` argument to the new config path. Keep all other original content preflights and native fixes intact; update new bridge hashes separately as needed.

The fixture settings use fast graphics, render distance 2, simulation distance 5 and a 30 FPS cap. Physical framebuffer size and original game files are unchanged. This control reduces generation work; loading, NBT decoding, integrated-server initialization, Java execution and rendering can still be slow and must be measured on PS4.
