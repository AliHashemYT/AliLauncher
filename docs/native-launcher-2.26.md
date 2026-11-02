# OrbisCraft Launcher 2.26 — legacy Forge disconnect/shutdown fix

Target: native base PS4, firmware 11.00. Private development candidate, not a public redistribution release.

## What physically happened in 2.25

Read-only collection: `G:/OrbisCraft-Builds/native-launcher-console-2.25/all-20261031T183506011773Z/receipt.json`. Each session is archived separately. Account vaults/tokens/SaveData were excluded; no worlds/configuration were changed.

- Run `1793470713593491`: real Forge/OptiFine/Joypad world gameplay, then server-side player disconnect at 2026-10-31 18:23:53.852 UTC. First terminal error: `IllegalStateException: Cannot validate Forge server owner`, caused by `ReflectiveOperationException: Invalid server owner`. Stack: `LegacyForgeShutdown.owner -> await -> IntegratedServer.func_71263_m -> NetHandlerPlayServer.func_147231_a`. Minecraft saved its server crash report and requested `System.exit(-1)`. The native fault record is empty. This is a Java guard failure, not evidence of a GPU fault or heap OOM.
- Run `1793471062336965`: separate later multiplayer session. Connection to the user-reported Hypixel server appears at 18:26:24.252 UTC; game `Stopping!` at 18:34:40.744 UTC; JVM exit hook records 0. Nonterminal packet/disconnection errors remain archived. A normal exit is not a claim that networking produced no warnings.

Exact evidence: `artifacts/native-launcher-2.25-outcome-v1.json`. Physical trigger-release/calibration correctness was not independently established by this feedback.

## Focused repair

Only one gameplay/helper class changes semantically against delivered 2.25: `org.ps4java.legacy.LegacyForgeShutdown`.

The old guard rejected a valid server owner merely because it was also the caller. Vanilla/Forge may stop the integrated server from its own thread when the local player disconnects. Minecraft normally executes that scheduled task inline, returning an already completed future. The fixed guard accepts this legitimate call. If an original FutureTask is pending on its owning thread, it executes that exact task there once, without a foreign-thread handoff. For a different live owner, the waiter never runs server work. The previous orphan-task recovery still requires owner termination. Interrupt restoration and original failures are retained; no saves are skipped.

The native graphics/audio/JVM/GLFW archives and all other game payloads are byte-identical to 2.25. The Joypad trigger/deadzone/caching bridge is unchanged. Three other launch-JAR class differences are version strings only. See `launcher-focused-delta-2.26-v1.json`.

## PC verification and its limits

- Archived 2.25 compiled guard reproduces the exact owner-thread failure; fixed compiled helper passes completed-owner-future, pending-owner-task exactly once, live foreign-owner wait, terminated-owner recovery, interrupt and failure tests. `launcher-forge-stop-reference-2.26-v1.json`.
- The genuine Forge 11.15.1.2318 / OptiFine M5 / Joypad 0.21 integration test requires real title/world entry, original server-owned shutdown, mouse-event Save and Quit, reopening the saved world, another Save and Quit and normal Quit Game. It verifies actual Minecraft attack/use held states and the genuine calibration UI, using a synthetic native controller boundary. The final acceptance receipt is `launcher-joypad-integration-2.26-v3.json` and binds this build's exact compiled helpers. It must exist/pass before packaging.
- Sparse desktop availability and the Orbis platform JNDI assignment are imposed on the desktop reference. This remains Windows GPU/null OpenAL testing; it establishes no physical PS4 FPS, sound or controller pass.
- Test failures are retained explicitly. The first fixture called a blocking Save/Quit while holding Minecraft's task-queue lock; it now uses mouse input in the normal input tick. Another exact-class check caught an old 2.25 build path; that run is preserved as actual old-game failure reproduction, not a 2.26 pass. Strict assertions reject false success even when Minecraft exits 0.
- Vanilla/standalone OptiFine transformation differential, modern Fabric/FO49/Controlify references, authentication/input/storage/graphics regression checks and extracted PKG payload validation remain required. Existing nonterminal upstream warnings are not hidden or called fixed.

## Data and delivery

Controller instance stays `/data/ps4java/launcher/v1/instances/i-legacy189-controller/game/`; legacy heap remains 1536 MiB. No configuration/world reset, migration or copy is performed. Modern default remains `i-bench204-fo`, with its preserved 2 GiB configuration and 49-mod template. Rescue application is unchanged.

Expected remote path: `/data/pkg/OrbisCraft-Launcher-2.26.pkg`. Only `artifacts/native-launcher-delivery-2.26-v4.json` establishes upload and full-file SHA-256 readback. Neither upload nor desktop tests install/run the package on PS4.

Build recipe: `python -X utf8 native/launcher-v226/prepare_repair.py`, then `build.py v4`, bound regression/reference checks, `package.py`, keystone/package-preservation/repair-package validation, then `deliver.py`. Prerequisites are hash-bound historical local build artifacts/toolchains; this is not a claim of a complete clean-machine rebuild of every historical native dependency. Original Minecraft, OptiFine and Joypad binaries are not bundled in the PKG.

## Next physical test

Manually install only 2.26. Open the existing Minecraft 1.8.9 Controller test world; check R2/L2 release and the genuine calibration menu, then Save and Quit, reopen, Save and Quit and Quit Game. No new world, reset, modern-world import or multiplayer retest is required. Leave any failure available with FTP enabled at 192.168.1.15:2121. Physical repair remains pending until this test.

Known unchanged baseline issue: standalone legacy F8 reflection can resolve absent java.awt.Canvas; resolution testing is outside this shutdown repair.
