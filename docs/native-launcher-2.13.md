# OrbisCraft Launcher 2.13 — RADV guard mapping repair

Native base PS4, firmware 11.00. Private development candidate. No PS4 Linux.

## Physical 2.12 failure

Archive: `G:/OrbisCraft-Builds/native-launcher-console-2.12/all-20261024T102035861529Z/receipt.json` (574 stable whitelisted files, zero errors). Additional six stable 2.12 frontend logs: `G:/OrbisCraft-Builds/native-launcher-console-2.12/frontend212-20261024T103147391942Z/receipt.json`. No account/vault/token/SaveData payloads retrieved.

Run 1792837127463907, build f538468c-8e1d-4d03-8e58-1d67ffbcf9de, enabled the demand allocator. The 2GiB virtual reservation and single-view CPU ONION/GARLIC replacement/protection tests passed on PS4. This corrects 2.11, whose three runs all used the legacy fallback.

2.12 stopped while creating the OpenGL window: zero GPU submissions, no initialized window, two rejected 2MiB Vulkan allocations, requested Java exit -1, empty native fault file. Direct pool capacity 4,831,838,208 bytes; tracked physical peak 2,345,091,072 bytes; zero recorded physical allocation failures. Exit free memory 2,488,778,752 bytes is after partial cleanup, not gameplay headroom. No world entered. The Java error callback additionally failed loading optional TinyFileDialogs, masking the underlying GLFW initialization error; OSHI's unsupported-OS warning is not the primary diagnosis.

## Confirmed source defect and correction

The retained RADV create function maps each padded buffer, then maps its first physical page again at the immediately following address with read-only flags. 2.12's one-mapping-per-owner demand policy rejects this second mapping as unsupported before a kernel call. RADV reports that as VK_ERROR_OUT_OF_DEVICE_MEMORY. The host reference executes the exact RADV mapping sequence, flag translation and production demand-map branch: 2.12 reproduces this rejection with zero physical OOM; 2.13 succeeds. Because 2.12 lacked per-BO rejection logging, the exact failed BO in that console run is not proven.

2.13 permits only this validated, adjacent, single-page, offset-zero, read-only alias. It maps the same physical offset, never a dummy padding allocation. Primary address, size and physical ownership remain unchanged. Unknown aliases and live overlap remain errors. The alias consumes another virtual view, not another physical allocation.

Startup now exercises genuine coherent read-only aliases for sequential ONION and GARLIC pages: write two different sentinels through the primary mapping, read each through the alias, check CPU protections, revoke both views, then release backing. Success is explicitly CPU evidence, not GPU proof. If the kernel refuses aliasing, initialization stops with its real stage/raw error, without silent legacy fallback or false success. No unverified new kernel export is assumed.

On destruction, the latest GPU submission must be complete before revocation. Alias and primary must both become inaccessible before shared physical memory can be freed. Failed cleanup retains ownership and VA; uncertain FIXED returns quarantine backing; queue overflow never frees early. Retry cases include successful alias revoke followed by failed primary revoke or failed physical release. New bounded per-BO errors include requested size, alignment, guard state and raw error; aggregate diagnostics retain the ten-second rate limit.

## Scope and preservation

Only RADV's ac_orbis_drm.c.o differs from delivered 2.12. Its old object is reproduced byte-for-byte before replacement. All remaining RADV members and other linked native archives are checked. The existing 2GiB physically backed Java reservation, C1, CPU count, audio/networking, Controlify polling/FPS fix, genuine FO49 JARs, 208 aligned mesh transactions, 206 framebuffer/resolution handling and 64MiB temporary upload ring are preserved. Java helper bodies and critical compiled helper classes remain identical beyond version strings.

No heap increase, GPU cap, render-distance reduction, worker rewrite, world reset, shader setting change or instance replacement. Existing progressed Bench204 saves, original worlds and rescue PSJV00003 remain untouched. Do not run prepare_benchmark_copies.py.

## Checks and limitations

Host checks include 26 bootstrap failure points; broken FIXED contracts; partial alias/primary revocation; physical release failure; duplicate guards; live overlaps; no additional guard backing; exact production unmap/drain including guards, pending GPU, full queues and balanced locks. These use strict kernel doubles, not physical GPU execution. Genuine FO49/Knot/Mixin, graphics/mesh/ring/screenshot, input/UI, authentication/TLS, installer/archive and preservation checks are required before packaging. Package validation requires cryptography, extraction, own keystone, all payload hashes, then full FTP SHA256 readback.

Build source: native/launcher-v213/build.py. Native adapter: build_demand_memory.py; references: verify_guard_alias.py and verify_demand_memory.py. Recipes and hashes are in artifacts/native-launcher-build-2.13-v1.json and launcher-gpu-demand-2.13-v1.json. Historical whole-engine public-clean-build provenance remains partial; no public-redistribution claim.

Physical 2.13 startup, rendering, gameplay, memory saving, shaders and FPS are UNVERIFIED until the user tests this candidate. No speedup is claimed.

## Manual candidate test (after delivery verification)

Install only /data/pkg/OrbisCraft-Launcher-2.13.pkg. Existing Bench204 Fabric Smooth, 16 chunks, shaders OFF, same resolution/graphics. Check the title, then explore 3–5 minutes if it opens, controller/audio/terrain, Save and Quit and reopen once if stable. No new world, reset, screenshot or resolution exercise. If failure, leave it visible with FTP 192.168.1.18:2121 and do not launch another build. First inspect the coherent-alias gate, then actual GPU submissions and first error. Shader workload follows ordinary stability.
