# OrbisCraft 2.10 — reduce the persistent upload-ring reservation

Native base PS4, FW 11.00. This is a focused stability candidate, **not a verified console fix**. Final build/package revision v2. The 2.09 native driver, C1, 2 GiB heap, controller FPS repair, mesh alignment, fullscreen adapter, genuine FO49/Controlify, audio/networking and existing saves remain.

## Physical 2.09 evidence

`artifacts/native-launcher-2.09-outcome-v2.json` binds two separate completed sessions and a later startup snapshot. The first collection archived 405 whitelisted files with no errors. The refreshed collection archived 425 stable files; its two errors are expected absent 2.10 frontend files before installation. No account/vault/SaveData payload was fetched. Both completed games bind build **860cea33-d01c-40cc-9b3b-d3ea727860d6**, request Java exit **-1**, and record all dimensions saved. Native fault records are empty; neither shows Java heap `OutOfMemoryError`. Neither is an automatic gameplay deadline.

| Run | First failure / terminal path | Memory evidence |
|---|---|---|
| 1792827961512646 | 07:53:30 checked GPU buffer allocation, minimum **33,384,960 bytes** actual 0; Sodium arena growth → pending chunk uploads. Saves complete 07:53:56. | First preferred VA reservation **37,273,600 bytes**, arena **1,040,171,008**, live **930,897,648**, free **109,273,360**, largest gap **28,770,304**, retired 0. Physical allocation failures 0. |
| 1792828916420139 | 08:06:03 enabling **MakeUp-UltraFast-9.6.zip**: HDR/depth texture OOM; later Sodium's 16 MiB staging map fails during Iris renderer reload. Report is “Ticking current controller” because the controller invoked Apply, not proof the controller FPS fix regressed. | Both VA exhaustion and physical exhaustion. Recorded direct allocation refusals **2 × 8,355,840 bytes**, raw code **-2147352541**. Exit census free **13,893,632**, largest physical span **5,718,016**, pool **4,831,838,208**. Exit values are not an independent steady-gameplay budget. |

The two-ended 2.09 placement warning is present in the first run. It did not solve the ordinary crash. Native syncobj wait-expiry warnings are retained; wrapped Vulkan fence-timeout counters are zero, a different measurement. A third startup has no exit in the snapshot and is not classified as a pass.

## Actual change

The authentic installed **ImmediatelyFast 1.2.1** defaults `fast_buffer_upload_size_mb` to **256** and permanently creates a persistent mapped ring of that size at window initialization. The crash layout contains one **268,468,224-byte** reservation, consistent with that 256 MiB store plus driver guards. Its attribution is inferred from the exact size and upstream construction path; no full allocation-stack trace was captured.

The exact upstream `ImmediatelyFast` class hash is checked before adding **one hook** to the ring-size read in `windowInit`. `UploadRingPolicy` requests at most **64 MiB** for this temporary upload ring, retaining smaller valid user requests. That reduces its default requested storage by **192 MiB**. It does **not** cap live geometry, textures, total GPU memory or Java memory. It does not change user configuration files or render distance.

The real mod's persistent upload/copy code, eight synchronization sections, fence waits, barriers and oversized-upload fallback remain unchanged. The 2.02 Controlify/ImmediatelyFast batching repair is byte-identical. No mods are removed, disabled or replaced. The mesh-growth/alignment helpers and framebuffer guard remain byte-identical to the retained working versions. **All linked native archives match 2.09 exactly.**

The GPU address arena's physical ONION backing stays allocated. A smaller GL request is not proof that 192 MiB of physical RAM becomes free. In particular, shader physical-memory exhaustion remains an unresolved limit; there is no promise MakeUp shaders fit with the 2 GiB JVM. No larger heap or GPU arena is requested.

## PC verification

The final bridge's transform is exercised through genuine FO49/Knot/Mixin. A separate CPU fixture executes the genuine upstream ring constructor, repeated wraparound uploads and fence paths with checked copy bounds and byte sentinels. It verifies exactly one size hook, all unrelated upstream instructions unchanged, unknown class hashes untouched, and the upstream large-upload path retained. Fixtures are excluded from the game payload.

The captured first-crash layout counterfactual has a **201,424,896-byte** gap if only that 256 MiB reservation becomes 64 MiB; the original largest gap is 28,770,304. This is a static layout calculation, **not** a replay of allocations or a predicted physical PS4 result. Mesh transactions/alignment, signed Vanilla, framebuffer rollback, controller/API batching, native UI/input, authentication/TLS, storage and install safety checks remain bound to this candidate. No console FPS gain or stability pass is claimed.

Host build/package output is under **G:/OrbisCraft-Builds/** because H: lacks space for another preserved package. Source stays **H:/JAVA PS4/native/launcher-v210**. No historical output was deleted. Whole historical engine clean public-build provenance remains partial.

## Manual test after verified delivery

Use **Bench 204 Fabric Smooth**, existing world, same resolution/distance and ordinary graphics settings. For this stability comparison leave Iris shaders **OFF**, matching the first crash workload; no shader setting is changed remotely. Walk around for 3–5 minutes, check terrain, DS4 response and audio, then Save and Quit/reopen if stable. No reset, new world, F9 or resolution exercise is required. Preserve any error with FTP enabled. Shader tests can follow after ordinary stability is established.

Package crypto, extracted payload comparisons, own keystone, fixture exclusion and full FTP SHA-256 readback must all pass before a manual install request. Delivery details will be appended only after those checks.

Internal 2.10-v1 was superseded before any installation request: final review found stale209 launcher labels and frontend log filenames. Final210-v2 (build a21029f9-e9e0-4d27-89dd-22547d5e7476) corrects only those identity strings, in addition to the upload-ring fix. Only `OrbisCraft-Launcher-2.10-final.pkg` may be installed; the plain2.10 package is superseded.

## Final package validation

Final build **a21029f9-e9e0-4d27-89dd-22547d5e7476**, revision **v2**. Own keystone, crypto/signature validation and **1,948** extracted-payload comparisons pass. All **49** upstream mod JARs are identical to delivered209. No non-source runtime payload is added or removed; only executable, bridge, SFO and three build/readme manifests change. Fixture classes are absent. All consumed source bindings still match. Reference receipts use `2.10-v2`; internalv1 is superseded.

Local package: `G:/OrbisCraft-Builds/native-launcher-package-2.10/run-20261024T082633771985Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`. **832,438,272 bytes**, SHA-256 **7ec9f4528ca76af15c1a154c788565247321ba0302748dcef6ce47b4c997b6e3**. Full-file FTP readback now matches the exact size and SHA-256 at `/data/pkg/OrbisCraft-Launcher-2.10-final.pkg` (`artifacts/native-launcher-delivery-2.10-v2.json`). No installation, game launch or input was performed. Physical2.10 stability remains pending.

Delivery is confirmed only for **2.10-final**, final revisionv2. The plain2.10 filename is a superseded internal candidate; do not install it. Current source/evidence frozen by `native-launcher-handoff-2.10-v2.json` after delivery. Post-package host verifiers/collectors/documentation do not change the compiled runtime.
