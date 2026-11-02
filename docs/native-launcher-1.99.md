# OrbisCraft Launcher 1.99 — Fabulously Optimized startup repair candidate

This is a native PS4 candidate for the existing base PS4 on firmware 11.00. It is not a confirmed Fabric gameplay release. The working standalone rescue application PSJV00003 and existing instances/worlds are unchanged. Launcher title ID remains PSJV00004.

## Physical 1.98 evidence

All whitelisted diagnostic sessions were fetched separately, read-only, under `H:/PS4-Java-Builds/native-launcher-console-1.98/all-20261023T175312615915Z`. The collection receipt binds sizes, SHA-256 and whether each file was stable during retrieval. No account/vault/SaveData/device-code payload was collected.

FO run **1792777803187181** failed before Mojang. The first underlying exception is `FileInputStream.open0` opening the instance's existing `config/citresewn.json`: **No file descriptors available**. CIT Resewn's Mixin plugin initialization fails, which is wrapped as ARRP's `preLaunch` failure. It is not evidence that ARRP's renderer, Controlify or the GPU crashed. The saved native fault record is empty; Java VM destruction returned 0. The bridge reports code 92 after the Java exception. The game worker completed at process time 22.195 seconds, the temporary loading display closed successfully at 22.230 seconds, and the existing native error screen continued presenting until a shell exit request at 42.172 seconds. The earlier YOSBR `UnixCopyFile.copyFile` EINVAL is absent from this failure.

The pre-Knot census was 98 descriptors (highest 97), with reported soft/hard limit 13952 and a 4096-slot scan. **There was no census at the failing open. This does not establish the exact exhausted layer, a leak, or a kernel limit.** The precise file-open failure is established; the deeper capacity diagnosis remains incomplete.

Separate run **1792777870187062** loaded Vanilla resources and observed a stable title screen at native 1920×1080. It is not an FO pass. Its captured log does not establish a final normal exit. See `artifacts/native-launcher-1.98-outcome-v1.json` for exact bindings and limitations.

## Changes

* A read-only descriptor pool now backs `ZipFile.Source` for the Fabric game process. Fabric's archive indexes, entry parsing, compression, entry streams, resource identities and signed-JAR verification remain upstream. Idle read descriptors are limited to eight and reopened as needed; the earlier separate eight-channel ZipFS resource pool is retained. Merely bounding ZipFS did not bound these independently retained `RandomAccessFile` handles.
* Borrow, seek and read share one lock, preventing eviction during an active read. Reopened archives must retain regular-file status, size, modification time and file identity; mutation fails rather than mixing indexes with changed bytes. The selected instance stays locked against installation changes while running. OS-close failure stops the pool; OPEN_DELETE follows the original upstream implementation. Archive counts contain no filenames or account data.
* Only Fabric game startup merges the new `java.base` patch with the existing ProcessBuilder/loader-policy patch. Account services and Vanilla retain their original classes. Every new class is size/SHA-256 checked before VM creation. All 49 original FO mod JARs, including authentic Controlify 1.6.0+1.20, remain enabled and unchanged; there is no custom controller substitute.
* The existing native I/O profiling wrapper now passes a defined mode argument through every open. Its underlying orbis-compat path interposer unconditionally consumes a variadic mode when the SDK defines O_TMPFILE as zero. Supplying mode 0 for non-creation calls removes that undefined argument read. This source defect is confirmed; it is not established as the sole cause of the physical EMFILE report.
* On an absolute-path open returning EMFILE, the wrapper makes one checked-kernel-backend attempt. A genuine kernel failure remains an error, with exact errno retained. No descriptor is closed to force admission and no OS limit is raised. Numeric stage/error/census records are bounded to eight events, exclude paths/content, and preserve errno through logging. Existing read/write/close accounting and save durability calls are unchanged.
* A failed Knot initialization now captures a descriptor census and archive counts before propagating the original failure. The native loading display, elapsed/stage indicators and persistent error UI from 1.98 remain. Animation does not imply worker progress, and stages are not fabricated percentages.

The Java 17 C1 archive, boot module image, AMD Mesa/Zink/RADV archives, audio and networking archives are unchanged from the audited 1.98 dependencies. The 2 GiB heap and Fabric metadata limits 64/192 MiB remain; no memory increase or worldgen rewrite is included.

## Verification and limits

| Check | Result |
|---|---|
| 1.98 FO first exception and separate Vanilla run | Physical PS4 logs archived |
| Actual patched ZipFile with 96 open archives | PC: stock retained 96 source descriptors, pooled retained 8 |
| Six concurrent readers, retained streams across eviction, exact contents/comments/Unicode names | PC passed |
| Changed archive rejection, closed files, cleanup, OPEN_DELETE behavior | PC passed |
| Actual native open wrapper, normal/missing/relative paths, creation modes and exclusive flags | PC firmware doubles passed |
| Kernel EMFILE/EACCES/EEXIST propagation and errno through diagnostics | PC passed; no simulated success on real failure |
| Linked executable FileInputStream call chain reaches new wrapper | Machine-code inspection passed |
| Genuine FO49 Knot, preLaunch, Mixin, resource reads and entrypoint class resolution with new pool | PC passed; stops before Game Main |
| Native UI/store, input, account protocol, strict TLS, metadata limits, engine preservation, loading ownership/handoff | PC checks; separate receipts |
| FO title, renderer/client initializers, controller setup, world, audio, save/reload on 1.99 | **Physical PS4 test pending** |
| Exact failing descriptor count/layer on 1.98 | Unmeasured; do not claim a measured kernel ceiling |
| New PS4 FPS or loading-time improvement | Not measured or claimed |

Some component PC fixtures use firmware doubles. A package, successful HTTP call, resolved mod class or passing preLaunch is not a PS4 gameplay pass. No mods were silently removed to get a reference test to pass. A full signed-JAR trust model is not replaced by the read-descriptor pool.

## Build and delivery

Additive source: `native/launcher-v199/`. Delivered 1.98 is frozen. Final native build receipt: `artifacts/native-launcher-build-1.99-v4.json`. New pool: `launcher-archive-pool-1.99-v2.json`; machine-code/native-wrapper integration: `launcher-archive-integration-1.99-v2.json`. Immutable dependencies remain VM policy 1.97, filesystem-copy 1.98, external HTTP/module policy 1.95, resource pool 1.94 and FO seed 1.96.

Build order: archive pool builder (final v2), native `build.py v4`, metadata/UI/directory/loading/preservation/boot/auth/HTTP and final review checks, genuine combined Fabric reference, then resource-integration check. The resource-integration check depends on the completed combined reference. Run the standalone input/shared-account/platform-storage/keystone checks, package, full package crypto/extraction verification, and full-file FTP SHA-256 readback. Scripts refuse to overwrite existing receipts or packages; a new revision is required for a rebuild. Historical copied generators and earlier local v3 receipts are not final delivery authorities.

Package/delivery authority: `native-launcher-package-1.99-v4.json` and `native-launcher-delivery-1.99-v1.json`. Intended final remote path **`/data/pkg/OrbisCraft-Launcher-1.99.pkg`**. Those receipts must exist and match before describing it as delivered. It contains no proprietary Minecraft game JAR/assets. Official downloads, entitlement verification, strict TLS, account handling and the app's existing SaveData keystone are preserved. Public whole-runtime provenance remains partial; no public redistribution readiness claim.

Manual hardware gate: install only 1.99, select Fabulously Optimized, Safe Mode OFF, Play. Report native loading stage/elapsed time and the furthest Mojang/title/Controlify/test-world stage or exact error. If title opens, use a disposable/test world without resetting or moving original saves, briefly check controls/audio, and Save and Quit normally. Keep FTP enabled; leave any failure available for collection. The agent performs no remote console control or automatic installation.

## Completed delivery

Final package uploaded to `/data/pkg/OrbisCraft-Launcher-1.99.pkg`, 820510720 bytes. Full-file FTP readback SHA-256 **8d25e2ad9c5ea8efd77fdffe58bab6f5cbd7cceb92f5d6f46af56a3d7105c806**. All 1802 packaged payloads match extraction, crypto validation passed, and the unchanged own-app SaveData keystone and all 49 FO JARs were checked. No installation or launch was performed by the agent. The final build ID is **fe955591-26c7-411a-82d4-8f7b9abc1c41**. Physical1.99 results remain pending.
