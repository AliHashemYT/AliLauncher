# OrbisCraft 1.87 repair candidate

This is an integration candidate, not a completed launcher release. The native 1.83 game/rescue and frozen 1.85/1.86 sources remain preserved. New work lives in `native/launcher-v187/`. No console input, installation, account approval or gameplay has been automated.

## Collected physical 1.86 evidence

- Game/frontend archive: `H:/PS4-Java-Builds/native-launcher-console-1.86/all-20261023T060706763747Z/receipt.json`.
- Sanitized service/instance archive: `H:/PS4-Java-Builds/native-launcher-console-1.86/services-20261023T061159489238Z/receipt.json`. Account configuration, vaults, passwords, access/refresh tokens and device codes were excluded.
- There is one collected game run, `1792735097195829`. Additional runs must not be invented from a shared log. The user reports a black screen before the Mojang logo.
- That run logged `ORBIS_ACCOUNT_MODE Official Demo ownershipVerified=false`. Fabric discovered 61 mod IDs, including nested Fabric API modules, Lithium, FerriteCore and the former custom controller mod. Discovery is not successful initialization or gameplay.
- The game worker returned code 92 after a Java `RuntimeException`, then requested shell exit. No native fault record or presented game frame was captured. This is evidence of a caught Java startup failure, not evidence of a GPU/native crash.
- Log4j tried creating `/app0/runtime/logs` and failed because packaged application content is read-only. Configuration was applied **after** Knot initialization. This is a confirmed defect; the incomplete outer exception record does not prove it was the only cause of the final `RuntimeException`.
- Of 27 service jobs, 19 Modrinth search jobs failed with `InvalidAlgorithmParameterException: the trustAnchors parameter must be non-empty`; seven completed, including cached catalog and local-list actions; one mod toggle failed while copying `.orbiscraft-installed.json` into `mods.staging` with `Invalid argument`.
- The selected optimized metadata subsequently contained Minecraft `26.2`, marked unsupported. It is preserved rather than silently reset. A new 1.20.1 preset is created separately.

## Failure and verification matrix

| Feature | Observed 1.86 behavior | Cause or supported diagnosis | Changed source | PC result | Physical PS4 result | Remaining gate |
|---|---|---|---|---|---|---|
| Startup account flow | Sign-in belonged to a fresh game JVM; demo metadata could bypass it | Wrong lifecycle ownership | `core/platform.cpp`, `core/services.cpp`, `auth/LauncherAccount.java` | Protocol and native compilation checked | 1.87 pending | Actual account/device flow |
| HTTPS / Modrinth | 19 failed jobs | Packaged trust store absent | `services/TrustedHttps.java`, `services/prepare_trust.py`, build/package | Public endpoints tested using the exact public CA bundle | 1.86 failed; 1.87 pending | Orbis DNS/TLS/provider behavior |
| Fabric startup | Black before Mojang; Java failure | Logging configured too late; outer cause incompletely retained | `fabric/FabricBoot.java`, `build.py` | Genuine Knot/Mixin transformation tested | 1.86 failed; 1.87 pending | Real client initialization/title/world |
| Mod mutations | Toggle failed with EINVAL during a directory copy | Desktop `Files.copy` path is implicated; exact kernel suboperation not recorded | `services/LauncherServicesWorker.java` streaming copy | Actual installer/rollback fixtures | 1.86 failed; 1.87 pending | Native toggle/install/update/uninstall |
| Upstream controller mod | Former custom mod was installed | Incorrect substitute for requested Controlify | `fabric/seed_controlify.py`, `fabric/mods.lock.json` | Upstream Controlify/YACL resolve and game transforms pass | Not verified | Actual GLFW fallback, controls, hotplug |
| Native USB input | New frontend behavior not separately confirmed | Previous PC checks were insufficient physical evidence | `input/`, `core/r4_bridge.cpp`, auth cursor drawing | Actual core event/hit-test/editor checks | New launcher pending; prior game USB works | Physical mouse/typing/click/scroll/navigation |
| Mod details and result routing | Service errors; source also allowed stale rows/wrong action kind | Missing page ownership and details step | `core/catalog_ui.cpp`, `core/services.cpp`, `core/r4_bridge.cpp` | Core/service checks | Pending | Native search → details → versions → install |
| Version catalog | Cached catalog usable | Empty trust prevented successful refresh | Existing live manifest service plus trust repair | Live official catalog checks | Cached result only in 1.86 archive | Successful physical refresh |
| Modpacks | Browsing blocked by HTTPS; no physical install proof | Trust issue plus file-copy path | Existing safe pack transaction plus streaming repair | Traversal/link/hash/isolation/rollback fixtures | Not verified | Native pack selection/install/launch |
| Official game installation | Private PKG contained a derived Minecraft client | Private test staging was not a distributable installer | `services/OfficialGameInstall.java`, package audit | Exact installer/repair reference; see receipts | Not verified | Ownership first, then console download/repair |
| Instance isolation | Basic launcher/store existed | Earlier feature scope was overstated | Additive preset marker and isolated paths | Create/clone/rename/trash/restore core checks | Prior basic launcher observed; 1.87 pending | Current-world save/clone checks |
| Account handoff / repeated Play | 1.85 fresh-image lifecycle existed; no authenticated handoff | Tokens must survive image replacement safely | `auth/handoff.cpp`, `auth/LauncherAccount.java` | Compilation and Java capability checks | Not verified | Sce LoadExec descriptor inheritance |
| C1/account telemetry | Old wrapper method name and hardcoded demo flags | Fabric keeps original method identity; old fields were constants | Generated `game_status.cpp`, `session.cpp`, Java telemetry | Namespace adaptation/build checks | Baseline C1 preserved; new telemetry pending | Actual Fabric samples |
| Session evidence | Service logs reused run ID zero | Frontend did not have its own run identity | Native run-ID wrapper, lifecycle build/run IDs, per-run fatal path | Build/source checks | Pending | Next collected console archive |

## Account lifecycle and limits

Startup owns `INIT → RESTORE_SESSION → SIGN_IN_REQUIRED / ENTITLEMENT_CHECK → MAIN_LAUNCHER`. The native authentication display opens before the instance frontend. An invalid account cannot silently become a demo session. The game entry point consumes a verified launch capability; it does not call the device-code flow or read a refresh vault.

The launcher attempts in-memory refresh before expiry while its service JVM is alive. Refresh failures return to account setup. The access token, Java name and UUID cross a fresh image through a private anonymous pipe; the argument contains only a descriptor number. No account token is written to a ticket, environment variable, command line or plaintext file. Descriptor inheritance on Orbis is **unverified** and fails closed if unavailable. This is an explicit acceptance gate, not a proven platform capability.

An existing passphrase-encrypted vault supports refresh without repeating Microsoft's browser approval. A cold start still needs the **local vault password**: no usable Orbis secure keystore has been established, and an encryption key is not stored beside its ciphertext. Memory-only sessions deliberately do not persist refresh credentials. A normal game return can restore its still-valid Minecraft capability without another Microsoft login if the native handoff succeeds. No promise of unattended cold-start unlock is made.

Microsoft/Xbox/XSTS/Minecraft stages remain distinct. Minecraft Services HTTP 403 is classified as `Invalid app registration` only when that specific public error is returned; other 403s remain authorization failures. Remote response bodies and credentials are never echoed. The private Prism registration is external configuration, explicitly selected and confirmed, never a distributed default. The exact Microsoft-displayed application name remains unverified; the user must check it before approving consent.

## Content, defaults and preservation

- `artifacts/native-launcher-proprietary-audit-1.86-v1.json` identifies the actual 1.86 derived client and Authlib payload. No game asset object was found in that package.
- The new package excludes the Minecraft client/derived client and Authlib. Owned-account setup obtains the official manifest, SHA-verified version metadata, client, platform-neutral libraries and assets. Native LWJGL integrations remain the existing Orbis ports.
- Shared installation: `/data/ps4java/launcher/v1/shared/1.20.1/`; shared libraries: `shared/libraries/`; assets: `shared/assets/`; content-addressed resumable downloads: `cache/`.
- Exact-hash Orbis client adaptations are applied locally to the signed official client before Fabric remapping. A completed installation receipt binds the critical files and launch configuration. Corruption requires repair. Failed downloads retain resumable data and do not replace a good destination before verification.
- Every instance still uses `/data/ps4java/launcher/v1/instances/<id>/game/`, with separate saves, mods, config, resource packs, shader packs, screenshots, logs and options. Shared files contain no worlds. No existing instance/world is moved, reset, deleted or silently migrated.
- A new `preset-1.87.ini` marker distinguishes this preset from previous optimized test instances. New preset: Minecraft 1.20.1, Fabric 0.16.14, 2048 MiB, **five actual upstream JARs**: Fabric API 0.92.12, Controlify 2.1.2, YACL 3.6.6, Lithium 0.11.4 and FerriteCore 6.0.1. Exact URLs, hashes, licenses and dependency versions are pinned in `fabric/mods.lock.json`. None is labeled physically verified.
- Controlify's new-instance configuration declines desktop SDL natives and requests its upstream GLFW route. The existing native ScePad → GLFW gamepad adapter is retained, with six axes, mapped buttons, GUID, neutral trigger state and connection events. No additional Minecraft controller mod or gamepad-to-keyboard layer is added. Optional HID/SDL failure handling still needs actual console evidence.
- Sodium, ImmediatelyFast, ModernFix and Entity Culling are not activated by this repair candidate. Their console compatibility is still open. Their absence must not be represented as a completed optimized preset.
- 2 GiB remains the previous experimentally tested ceiling, not a promise for every modpack. No 3–4 GiB setting, GPU cap, renderer rewrite or speculative CPU scheduling change is added.

## Physical acceptance: all still require the new candidate's evidence

1. Fresh startup opens account setup before instances.
2. A returning valid account avoids another Microsoft browser login; distinguish local vault unlock from Microsoft sign-in.
3. Actual ownership/profile verification enables licensed launch; failures remain explicit.
4. Initial official download/repair completes with progress and verified content.
5. The new selected preset invokes genuine Fabric.
6. Actual upstream Controlify uses the native GLFW gamepad and remains usable after reconnect.
7. USB mouse and keyboard work on each native screen.
8. DS4 frontend navigation continues working.
9. Native Modrinth search/details/versions/install/toggle/uninstall succeeds.
10. A compatible pack installs into a new isolated instance.
11. Real client initialization logs exact mod IDs/versions and reaches a world.
12. Play uses the selected version/loader/directory/heap/owned profile; unsupported runtimes remain blocked.
13. Save/Quit returns to a fresh launcher; a second Play works without repeated Microsoft login.
14. Prior saves/rescue, GPU, 1080p fallback, audio, LAN and the 2 GiB workload remain intact.

PC compilation, a hash-verified package, mod discovery and public HTTPS reachability do not satisfy these physical tests. The first user-assisted gate is the actual registered application name on Microsoft's consent page. Do not approve an unexpected name. Never send a password, access/refresh token or device code in chat.

## Still incomplete native workflows

This candidate repairs the existing workflows; it does not satisfy the entire requested launcher scope. Backup/import/export/restore service operations do not all have native UI controls. The Downloads page is an active-operation status display, not a complete historical queue with pause/reorder controls. Thumbnails, rich mod descriptions and a built-in archive file picker remain incomplete. Password-vault unlock is local and manual on cold start. Only Minecraft 1.20.1 has an implemented native runtime path; the complete catalog must not imply other versions are playable. No new physical pass is claimed for any of these features.

## Final PC evidence (not console passes)

- Native strict link: `artifacts/native-launcher-build-1.87-v12.json`.
- Authentication protocol, encrypted-vault, redaction, handoff validation, installer/pack rollback: `artifacts/native-launcher-review-1.87-v3.json`.
- Full official install/repair: `H:/PS4-Java-Builds/launcher-integration-1.87/run-20261023T070645575613Z/official-install-state/reference-result.json`. Client, 38 libraries and 3,575 unique asset objects were installed on the PC fixture; deliberate corruption was repaired and a save marker preserved. The final review explicitly checks byte-identical installer/helper classes before reusing this expensive reference, except for one reviewed UI completion message.
- Nine public HTTPS hosts validated with the exact 118-root store: the same run's `network.json`. Public GET responses are not Microsoft login, Xbox or ownership verification.
- Genuine Fabric/Controlify/YACL/Mixin and Safe Mode resolution: `artifacts/native-fabric-combined-reference-1.87-v6.json`. Actual game Main, GPU rendering and controller initialization were not exercised by this host reference.
- Actual native input adapter with firmware fixtures: `artifacts/native-launcher-input-reference-1.87-v3.json`.
- Core UI/store actions: `H:/PS4-Java-Builds/launcher-core-reference-1.87/run-20261023T073007094180Z/receipt.json`.
- Retained C1/audio/CRT/native archive inputs: `artifacts/native-launcher-preservation-1.87-v1.json`. The consumed CRT disassembly confirms argc/argv forwarding; descriptor inheritance is still unverified on Orbis.

Package and FTP receipts, once produced, are `artifacts/native-launcher-package-1.87-v1.json` and `artifacts/native-launcher-delivery-1.87-v1.json`. Neither is evidence of installation or a physical acceptance pass.
