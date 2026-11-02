# OrbisCraft Launcher 2.15 — standard 1.20.1 Fabric profile

Native base PS4, firmware 11.00. This is a launcher preference/template change. The linked native engine archives, 2.14 segmented GPU backing repair, Java helper bodies beyond version identifiers, genuine FO49/Controlify JARs, C1, physically backed 2048 MiB heap, graphics, audio and networking are retained. Keep 2.14 and the standalone rescue application available.

## Physical baseline

The user reports Bench 204 Fabric Smooth works great in 2.14. Targeted read-only collection: `G:/OrbisCraft-Builds/native-launcher-console-2.14/current-20261025T050425900045Z/receipt.json`. All 31 files are stable, zero errors. Run 1792841737419993 binds delivered build 1b5d0c02-3d37-4bfa-8625-bc7edcf69e71, exit 0, empty native fault log, two world entries and completed dimension saves. Spawn preparation was 41.755 s then 24.776 s. This is a successful tested workload, not proof all settings or shaders are stable.

There were 99,344 GPU submissions, six successful segmented recoveries, six unrecovered attempts and 67 raw direct allocation refusals. Mapping-ledger overflow was zero. Tracked direct peak was 4,824,956,928 bytes of a 4,831,838,208-byte pool. Exit cleanup figures are not gameplay headroom. The memory-pressure limits remain; this release does not increase heap or change rendering distance. `artifacts/native-launcher-2.14-outcome-v1.json` binds the separate evidence.

An earlier interrupted broad collection retained 565 stable files but historic frontend transfer errors; it is not described as an error-free collection. The targeted collection above is authoritative for this completed game run.

## Existing profile

Select exact ID `i-bench204-fo`, Minecraft 1.20.1/Fabric, first on each frontend startup. Do not match by displayed name or modify its instance metadata, options, mods, worlds or player data. Other instances remain selectable. The preference is written atomically to `/data/ps4java/launcher/v1/default-profile.ini`. The implementation uses the configured store root, not a second independent installation path.

This preference is separate from `selected.ini`, `active.lock` and the launch ticket. Starting another instance still launches that chosen ID; a fresh game process reading the store cannot redirect it to the default. Merely opening the launcher does not launch Minecraft. Valid persisted preferences survive new OS processes; a physical PS4 restart is still a manual verification item. No write is made when the correct preference already exists.

## New installations and new Fabric Optimized instances

Create a new generated instance ID named **OrbisCraft Optimized**, Fabric Loader 0.16.14, Minecraft 1.20.1, 2048 MiB, using the same 49 authentic upstream mod JAR hashes. Apply only packaged allowlisted graphics, streaming, audio and keyboard settings from the physically tested profile. A second Create Instance → Fabric Optimized action creates another independent directory with the same clean template. The existing benchmark profile is never used as a live tree-copy source.

Read-only source snapshot: `G:/OrbisCraft-Builds/standard-profile-source/snapshot-20261025T050337742226Z/receipt.json`. All 49 live mod JARs match the original FO seed. `prepare_standard_template.py` filters options and generates a 17-file configuration-only overlay plus a fixed C++ whitelist. It excludes benchmark saves, player files, server history, logs, screenshots, account credentials, controller IDs/calibration and the selected external shader-pack filename. Genuine Controlify defaults/native integration are retained. Existing user instances are not migrated or overwritten. Failed preparation stays unpublished in staging.

The new instance has empty saves, screenshots and logs. Shared verified game libraries/assets remain shared; mods/config/options remain per instance. Licensed account verification and official downloads are unchanged. The template does not grant ownership or copy account state. New copies remain honestly marked experimental until tested on the physical PS4.

## Verification and delivery

`verify_standard_default.py` executes actual production store code with synthetic world/player sentinels. It tests exact-ID priority, unchanged existing trees, separate-process persistence, no repeated preference write, active Play ticket isolation, clean FO49 creation, another clean instance, invalid preferences and failed-template rollback. The UI reference exercises the actual native render/input/store paths. Existing Fabric Knot/Mixin, input, auth/TLS, graphics, mesh, upload-ring, archive, screenshot and package checks remain required.

`verify_candidate_delta.py` checks all linked archives match 2.14, critical compiled helper classes are identical and no Java method body changes beyond version strings occur. `verify_package_preservation.py` allows only the 17 configuration overlay additions and expected frontend/version payload changes; all 49 mod hashes are identical. Package conversion, cryptographic extraction, keystone preservation and complete FTP SHA-256 readback precede installation.

Build: `python -X utf8 native/launcher-v215/build.py`; run the retained `verify_*.py` references and `fabric/combined_reference.py`, then `package.py`, `verify_keystone.py`, `verify_package_preservation.py`, `deliver.py`, `finalize.py`. Do not run the copied GPU archive builder: use the retained 2.14 policy receipts. Never run prepare_benchmark_copies.py or reset/move existing saves.

Manual check after delivery: install only `/data/pkg/OrbisCraft-Launcher-2.15.pkg`; confirm Bench 204 Fabric Smooth is selected, quit/reopen and confirm it again. Optionally create a separately named Fabric Optimized instance and confirm the clean world list. Verify full-restart selection at the next normal PS4 restart. No repeated long gameplay or performance exercise is required for this frontend-only change. Physical 2.15 selection/template/reboot results remain pending until reported by the user.

Private development build; historical whole-engine clean public-build provenance remains partial. This is not a public redistribution claim.
