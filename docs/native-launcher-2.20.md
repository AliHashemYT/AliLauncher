# OrbisCraft Launcher 2.20 — preserve OptiFine's first startup error

Native base PS4 FW11.00. This candidate repairs the confirmed secondary JVM abort in 2.19 crash reporting. The original PS4 OptiFine initialization exception is still unknown and must not be claimed fixed. Physical 2.20 testing is pending. The working 1.8.9 Vanilla / 1080p configuration and modern 1.20.1 runtime are retained.

## Physical 2.19 evidence

`artifacts/native-launcher-2.19-outcome-v1.json` binds the 43-file, zero-error targeted archive under `G:/OrbisCraft-Builds/native-launcher-console-2.19/all-20261025T115149403061Z`. The runs are kept separately.

- Vanilla game run 1792927023421428 reached the title at 45.037 seconds, entered a world and exited with requested code0 after normal Save/Quit and sound shutdown. The final extent was 1920x1080; VideoOut registered 1920-pixel pitch and acknowledged 6,278 flips. No GPU allocation failures were recorded. The user confirms the default1.8.9 profile is okay. Closing-time VideoOut mode queries were unavailable after the handle closed; do not turn that unavailable query into a physical pixel-proof claim.
- OptiFine game run1792929000437915 completed official M5 downloading and local derivation at50.379s, configured1080p, invoked original Main at51.024s and never created a game GL context. Last telemetry at50.292s showed no logical Vulkan allocations, submissions or GPU allocation failures. The last VM collection at57.378s preceded a JNI fatal error: `GL11C.nglGetString` had no current GL context, called from original `ave$16` while `ave.b` was constructing an initialization crash report. No normal-exit record exists; the user saw CE-34878.

This identifies the fatal secondary call, not the primary Java initialization exception. The old initializer constructs its crash report before logging the caught Throwable, so that original error was lost when native GL aborted. Optional Forge-class-not-present messages are normal upstream OptiFine probes and are not established as the cause.

The exact console-derived runtime JAR was retrieved only into the private diagnostic directory, along with its checksum and vecmath dependency. Its6,988 entries match the host-tested derived JAR byte-for-byte at the entry level. Only the selected instance's nonsensitive metadata/display/options files were inspected; options contained useVbo:true and no optionsof.txt. No worlds, account vaults, refresh tokens or SaveData were retrieved or modified. These private derived game files must never be publicly redistributed.

## Source repair

`native/legacy-runtime-v220/LegacyRepairs.java` adds two strictly bound OptiFine-only changes:

1. Immediately before the original initializer catch calls its original crash-report factory, duplicate the same Throwable and phase to `LegacyFailureDiagnostics.record`. It writes the first exception through the existing guarded per-instance output. The original catch and report path still run; no exception is swallowed or reported as success.
2. In original crash-report callback ave$16, replace exactly three glGetString calls with a checked query. With no current legacy context, it throws a normal Java IllegalStateException which the original Callable report collector formats as unavailable. With a real current context it calls the genuine GL implementation. No fake GL version, context, capability or success is supplied.

Original ave and ave$16 SHA-256 pins and exact hook-count assertions prevent patching an unreviewed class. Normal OptiFine rendering code, image adaptations, upstream JAR, downloader, heap policy and display settings remain unchanged. The219 OptiFine installer and LegacyResolution compiled classes are byte-identical; the existing218 VBO migration marker is retained.

## Meaningful PC verification

`launcher-legacy-failure-reference-2.20-v1.json` verifies actual transformed game classes. All five Vanilla transformation outputs (ave, ave$16, bpo, bho, bhp) are byte-identical to delivered219. For OptiFine, only ave's initialization catch and ave$16's crash-report query change; the stop/save and chunk classes retain their bytes.

A host-only injection makes original Minecraft's initializer throw a marked NoClassDefFoundError before Display.create. With the final image-compiled helper classes, original Minecraft records the first error, writes its actual crash report containing that same error, marks the GL query unavailable and exits with the expected game error status. No JNI abort occurs. The fixture is never packaged and is not a successful game-launch claim.

The real console-derived OptiFine JAR also passes genuine title/world/save/reopen/normal-exit tests on PC under C1-only compilation, Serial GC, four processors,768MiB initial heap,1536MiB maximum heap,16MiB compressed class space,128MiB metaspace and64MiB code cache. Separate tests patch the host java.desktop with the actual reduced Orbis classes and restrict absent desktop APIs. These tests did not reproduce the primary PS4 initialization exception. They narrow the discrepancy and do not establish physical OptiFine compatibility.

Final normal OptiFine host run: `G:/OrbisCraft-Builds/legacy189-host-world/run-20261025T120801644800Z`.
Final Vanilla host run: `.../run-20261025T120831385693Z`.
Final injected error run: `.../run-20261025T120908820847Z`.
Reduced-desktop/C1 reference: `.../run-20261025T120244371043Z`.

The first genuine console exception remains the next required evidence. Do not guess a missing DLL, Forge dependency, graphics allocation failure, entitlement failure or shader problem from the existing logs.

## Preservation and delivery gates

All native archives, C1/JVM image, Mesa/Zink/RADV, audio/networking, FO49/Controlify/controller-FPS fix, standard template and modern2GiB heap are retained. Legacy heap remains1536MiB. No game timer, world/save format, render distance or renderer rewrite is introduced. The rescue app and all instance/world paths stay intact. No proprietary Minecraft/OptiFine/derived JAR or test fixture is included in the PKG.

The exact source/object/package bindings, authentication/TLS, native UI/input, genuine FO49 Knot/Mixin, graphics rollback/ring/capture and package crypto/extraction checks must pass before delivery. Full remote SHA-256 readback is authoritative in `artifacts/native-launcher-delivery-2.20-v2.json`. Historical whole-engine public clean-build provenance remains partial.

## Minimal physical check

Install only2.20 and select the same Minecraft1.8.9 Optimized instance. Press Play once and report whether it reaches the title, returns to the launcher with an error or shows a PS4 error. Leave FTP enabled and any failure visible; do not start an older build before collection. No Vanilla retest, world reset, copying or long gameplay exercise is required. The purpose is to verify the repaired abort path and obtain the original PS4 startup exception. If the title unexpectedly succeeds, a separately named1.8.9 test world can follow. Never open a1.20.1 save in1.8.9.

## Final package validation

Build `43cdc3f4-79f0-4dda-b52b-87aa11c764f6`. Package `G:\OrbisCraft-Builds\native-launcher-package-2.20\run-20261025T121429216566Z\IV0000-PSJV00004_00-ORBISCRAFT000000.pkg` is 843,186,176 bytes, SHA-256 `3e6f3ec02b876d5c279c3b23879d3acd3abac71849f87619d5010bcfef2ffff6`. Crypto validation and all2,062 extracted files pass. Keystone, all49 FO mod JARs,17 template files,30 native archives and the working219 legacy Display facade are preserved. Only six expected non-source payloads change from219: executable, bridge, SFO and package readme/metadata/manifest. All367 frozen218 and313 frozen219 source files remain unchanged. No runtime failure check was waived. A host-only collector assertion expecting a literal historical regex was replaced with functional tests of the expanded producer patterns; boot/module preservation checks pass. Physical OptiFine remains unverified and its original initialization exception remains unknown.

Targeted next collection: `python native/launcher-v220/collect.py`. Analysis: `python scripts/analyze-streaming-benchmark-220.py <collection> <absent-report.json>`. Search the fresh game log for `LEGACY189_FIRST_FAILURE`. A successful full FTP readback is required in `artifacts/native-launcher-delivery-2.20-v2.json` before requesting installation.

## Verified delivery

Uploaded `/data/pkg/OrbisCraft-Launcher-2.20.pkg`. All843,186,176 remote bytes were read back and SHA-256 matched `3e6f3ec02b876d5c279c3b23879d3acd3abac71849f87619d5010bcfef2ffff6`. No installation, console UI operation or game launch was performed. Physical220 error-report handling and the underlying OptiFine exception remain pending the user test.
