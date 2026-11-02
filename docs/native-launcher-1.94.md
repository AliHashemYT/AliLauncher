# OrbisCraft Launcher 1.94 — bounded Fabric resource archive channels

## Physical1.93 baseline and failure

The user confirms login and outgoing server connections now work. Separate archived1.93 sessions are bound in `artifacts/native-launcher-1.93-outcome-v1.json`; collection receipt is under H:/PS4-Java-Builds/native-launcher-console-1.93/all-20261023T122043548742Z.

Vanilla run1792757375377341 used a licensed identity, recorded21 samples with a real world/player present, and requested normal JVM exit0. Its log contains5 connection attempts; that count is not treated as5 successful joins. User confirmation establishes working server use. SaveData probe/read/write operations returned0. Independent cold-start auto-login confirmation remains separate from those native storage successes.

Fabric run1792757771330931 genuinely initialized Fabric Loader0.16.14 and discovered the real upstream Fabric API, Controlify2.1.2, YACL3.6.6, Lithium0.11.4 and FerriteCore6.0.1 (73 entries including nested mods). It then failed opening the processed fabric-networking-v0 JAR as a resource filesystem. Stack: ModContainerImpl.obtainRootPaths -> FileSystemUtil.getJarFileSystem -> ZipFileSystem constructor -> Files.newByteChannel -> FileSystemException Unknown error. Crash-report creation explicitly reported No file descriptors available. Minecraft invoked exit hook-2; its per-run native fault file was empty. This is a Java initialization failure, not a demonstrated GPU fault or a failed outgoing network connection.

New native evidence disproves the previous assumption of a small RLIMIT_NOFILE: soft and hard were both13952, unchanged by policy. Observed descriptors were95 before Knot,227 after Knot and226 before game Main. Census scanned4096 slots and explicitly marked incomplete; no claim is made about descriptors above that scan or the effective lower limit causing failure. No hard limit was raised. The exact failing capacity remains unmeasured.

Upstream ModContainerImpl intentionally keeps a ZipFS channel per archive resource root. The old PC reference initialized Knot/Mixin but did not resolve/read every mod root. That coverage gap is corrected here. Controlify HID/JNA warning was caught; it was not the terminal error. Real controller operation remains pending.

## Focused implementation

- Add an explicitly opted-in read-only ZipFS SeekableByteChannel pool with at most8 retained native file channels across all mod resource archives.
- Reads acquire the pool lock through seeking and IO; eviction cannot close a leased descriptor. Per-channel logical positions remain independent. Close is idempotent; descriptor-close failure poisons further pool opening rather than pretending success.
- Validate original regular-file identity, size and modification time on access/reopen. Changed archives fail with a restart-required IOException instead of serving content from mismatched offsets. The selected instance remains locked during gameplay.
- Keep normal ZipFS entry lookup, decompression, resource paths and original mod JAR code sources. No extraction, custom filesystem implementation, custom controller mod, disabled Fabric API or fabricated resource results.
- Apply one feature-gated hook to upstream Fabric Loader0.16.14 ModContainerImpl.obtainRootPath. The prior Knot JNI-parent patch remains byte-for-byte; all other loader entries are unchanged. File name identifies the new Orbis adaptation as orbis.2.
- The JDK patch is enabled only for a selected Fabric game process. Authentication/frontend/installer and Vanilla retain their original ZipFS classes. Writable ZIPs remain on stock behavior even under the patched module. Worlds/region files use the default filesystem and are not redirected to this pool.
- Hash-check every source-built patch class before VM initialization. Retain the exact proven boot image, C1 VM archive, GPU/audio/network native archives,2GiB heap policy, controls, saves and fresh-process lifecycle.
- Resolve real mod resource roots before invoking Minecraft Main and record a new FD census stage6. This captures failures at the relevant boundary and allows physical before/after comparisons.

## PC verification versus hardware

| Test | Actual result | Scope |
|---|---|---|
|96 simultaneously mounted real ZIPs | Stock retains96 independent channels; opted-in pool peaks at8 | PC, not PS4 capacity proof |
|6 concurrent readers | Resource bytes remain exact through repeated seeks/evictions | PC actual ZipFS/FileChannel IO |
|Read-only and lifecycle | Writes/create rejected, changed archive rejected, EOF/zero-read/closed-read checked, pool empty after filesystem close | PC |
|Stock writable ZIP | Create/update/reopen remains correct | PC |
|Genuine Fabric/Knot/Mixin | All74 real resource roots and72 mod metadata files opened/read; upstream Controlify fallback classes/config resolve | PC final compiled bridge, not Minecraft Main |
|Safe Mode | Empty mod directory skips actual user mods while retaining real Fabric | PC |
|Native auth/input/install | Account/refresh/guard, native UI/store input, install dependency/rollback and JNI binding fixtures pass | PC |
|Native engine preservation | VM/image/native archive hashes retained | PC integrity;1.93 baseline physically working |
|Fabric title/world/Controlify/audio/LAN under mods | Pending | Must be tested on physical PS4 |

WSL has no installed distribution, so no Unix ulimit experiment was performed. The pool reference uses real Windows Java channels and bounded channel accounting. Neither that test nor the successful resource-root reference establishes PS4 FPS, full mod initialization, title screen or world compatibility.

## Evidence and delivery

Final native receipt: native-launcher-build-1.94-v1.json. Pool/source receipt: fabric-resource-pool-1.94-v1.json; semantic reference: fabric-resource-pool-reference-1.94-v1.json. Final Fabric reference: native-fabric-combined-reference-1.94-v3.json. Fabric-only gate/hash/preservation binding: fabric-resource-integration-1.94-v1.json. Auth/boot/bindings/preservation review receipts are v3. All receipts live under artifacts/. Source under native/launcher-v194/; modified public JDK source and GPL/Classpath notices accompany the package. Genuine upstream mod bytes and configuration remain unchanged.

Native titlePSJV00004; final remote /data/pkg/OrbisCraft-Launcher-1.94.pkg. Package receipt-v2 and full-readback delivery receipt-v1 establish exact bytes when present. No install, PS4 launching or controller use is automated. Standalone rescuePSJV00003 and existing instances/worlds remain untouched. Historical whole-runtime reproducibility/public release readiness are not claimed.

Physical test: install only1.94, keep the working account, select the existing Fabric instance and turn Safe Mode OFF. Press Play. Report the furthest stage or precise error. If title appears, open an existing/copied world without resetting it, check controls/audio and Save and Quit. Keep FTP enabled; preserve any failure before launching another build. Actual Fabric gameplay and controller results are pending; do not infer them from this document's PC checks.
