# OrbisCraft 1.86 native integration candidate

This is a physical-test candidate, **not a completed launcher release**. Firmware remains 11.00. The standalone working Minecraft rescue app, launcher1.85 package, native C1/GPU/audio/LAN engine and existing instance/world directories are preserved.

## What the 1.85 audit actually established

`artifacts/native-launcher-baseline-1.85-evidence-v1.json` binds the read-only FTP collections. Two game runs were found: `1792729421180439` reached a world; `1792729648179855` reached the title. The frontend lifecycle records a normal fresh launcher return between them, then a second consumed game ticket. Aggregate frontend records lack a cryptographic producer identity, so they complement rather than replace the strict game traces. The legacy collector did not certify final process exit for either game run.

All available live launcher files were archived separately in `H:/PS4-Java-Builds/launcher-preserved-1.85/run-20261023T044840092327Z/`: 83 files / 69,157,959 bytes, no transfer-size changes. Only `i-rescue-183` was listed in this console snapshot. That does not establish that other described instances were deleted or never existed. Nothing was renamed or removed on the console. The archive is read-only evidence; a live-world snapshot is not claimed crash-consistent.

1.85 really used `--demo`, an offline `PS4JavaDemo` UUID and an empty access token. Its shared client is the official1.20.1 client, SHA256 `56b71336d2b4fdffd197f56595b0da93e32a946f78f382a299b8f4b92758bb0f`, with verified libraries/assets. The full client files do not imply an entitlement. Demo restrictions were active.

## Implemented candidate

- Native CPU/VideoOut frontend, real DS4 plus USB HID input: same coordinates for cursor/hit tests, cards/Play/sidebar, right-click context actions, wheel, physical typing, caret/selection and keyboard navigation. Frontend output remains720p; input model1080p scaling passed a host fixture. Physical launcher USB operation is pending.
- Additive schema2 metadata reads old schema1 without silently replacing it. Each instance has its own `game/{saves,mods,config,resourcepacks,shaderpacks,screenshots,logs}` and `game/options.txt`. Shared verified assets/libraries remain common. Unsupported version Play is blocked.
- First new preset is `OrbisCraft Optimized`, Fabric0.16.14 / Minecraft1.20.1 /2048MiB. Its actual JARs are Fabric API0.92.12+1.20.1, Lithium0.11.4, FerriteCore6.0.1 and first-party Orbis controller0.1.0. They are **Experimental**, not PS4 verified. The controller uses the existing ScePad-backed GLFW gamepad adapter. Controlify's SDL/HID backend is not ported; in-game controller chat keyboard is not implemented.
- Genuine Fabric Knot/Mixin boot; parent JNI/LWJGL class identity is preserved. Original compatibility patches precede official→intermediary remapping. A real Fabric Screen API injection failure was fixed by inserting frame/transition hooks inline while retaining the original Minecraft method bodies. The original signed client stays untouched. Safe Mode uses an empty external mods folder without deleting user mods.
- Complete official version catalog (920 entries in the captured manifest), all four types, search/filter/sort and per-instance selection. Only native1.20.1 is enabled. Other entries remain unsupported; selecting one never substitutes the1.20.1 client silently.
- Native background service JVM, Modrinth search/version selection and transactional dependency install/update/toggle/uninstall, verified downloads, pause/cancel/retry, isolated new-instance `.mrpack` import/install, protected overrides and rollback. Repository compatibility is separate from PS4 compatibility. Only supported download hosts are allowed. Packs requesting a different Fabric Loader stay launch-blocked.
- The service backend implements instance backup/export/import, but their complete controller UI is not delivered in this candidate. Rich project thumbnails/details, persistent download-history UI and broader game-version runtime support also remain incomplete.
- One reused service JVM is destroyed before fresh-process game handoff. Each game has a fresh JVM. Normal launcher return follows the established1.85 self-exec strategy; no repeated HotSpot initialization in one process is attempted. Authentication cancellation has a separate fresh-launcher return path.

## Microsoft login and account storage

The native game process performs the supported Microsoft device-code flow, then Xbox, XSTS, Minecraft token, entitlement and profile checks. Only successful ownership+profile checks remove `--demo` and supply the authenticated username/UUID/MSA token. Explicit demo selection remains available. A cached name or a public client ID is never treated as ownership.

The Account page edits six **nonsecret** properties in `/data/ps4java/launcher/v1/account-public.ini`: `publicClientId`, `applicationName`, `privateDevelopment`, `provider`, `thirdPartyClientId`, `thirdPartyApplicationName`. Distributed defaults contain no borrowed GUID. The user separately authorized a private Prism registration override; it is deployed as an external private configuration, not embedded as the package default. The native warning requires confirmation before requesting a code. Microsoft's displayed registration name is still unverified. **Stop before approving Microsoft consent and report the exact application name; cancel a mismatch.** Public source confirmation of a GUID does not verify its current consent-screen name or grant permission to redistribute it.

The sign-in screen displays URL, device user code and a QR code containing only the validated Microsoft verification URL. Passwords are entered only on Microsoft's own page. Optional remembered sessions use a local vault password (not a Microsoft password), AES-256-GCM and PBKDF2-HMAC-SHA256600,000 iterations with random salt/nonce and client-ID binding. There is no hardcoded or device-derived encryption key. A memory-only session can be chosen explicitly. Unsupported crypto, bad passwords, tampering and registration rejection fail closed. Refresh repeats ownership/profile verification. Sign-out deletes local encrypted account storage; it does not claim server-side consent revocation.

Access/refresh tokens never enter launch tickets, service jobs, environment variables or loadexec arguments. Application output is token-filtered; mutable sensitive buffers are cleared where controlled. Normal JVM strings/OS memory cannot be promised forensic erasure. Account vaults and ciphertext temporary files are excluded from diagnostic/world collectors.

Primary references: [Microsoft device authorization](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code), [Prism's public client-ID configuration](https://github.com/PrismLauncher/PrismLauncher/blob/develop/CMakeLists.txt), [official Mojang manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json), [Fabric metadata](https://meta.fabricmc.net/), [Modrinth API](https://docs.modrinth.com/api/), [Modrinth pack format](https://support.modrinth.com/en/articles/8802351-modrinth-modpack-format-mrpack). Nayuki QR source/its MIT notice are pinned in `native/launcher-v186/auth/qrcodegen/`.

## Acceptance A–P

“Passed on PC only” below identifies the tested scope, not a console result. The1.86 physical column is pending until installation and hardware logs exist.

| Test | Classification | Evidence and limit |
|---|---|---|
| A Default Optimized selected | Passed on PC only | Actual seed/metadata, native compiled selection; physical startup pending. |
| B Genuine Fabric | Passed on PC only | `native-fabric-combined-reference-1.86-v3.json`: real Knot/Mixin, not a renamed Vanilla instance. |
| C Controller/performance mods working | Passed on PC only | Four real JARs; actual resolution/Mixin/controller initialization; no physical gameplay/performance claim. Remaining requested mods not implemented. |
| D Physical launcher mouse | Passed on PC only | Actual UI/store hit-test fixtures and target HID compilation; physical clicks/wheel pending. |
| E Physical launcher keyboard | Passed on PC only | Actual editor/native-model fixtures and target compilation; physical typing pending. |
| F DS4 navigation | Passed on physical PS4 for1.85;1.86 pending | User report and archived1.85 lifecycle. Existing DS4 path retained. |
| G Complete official catalog | Passed on PC only | `native-launcher-services-reference-1.86-v3.json`,920 entries, filters/search; native2,048-row bound. |
| H Different instance versions | Passed on PC only | Actual schema2 store version/launch-gate reference; physical selection pending. |
| I Runtime compatibility | Passed on physical PS4 for prior Vanilla1.20.1;1.86 Fabric pending | Unsupported selected versions fail rather than launch another version. Other runtimes not implemented. |
| J Modrinth install | Passed on PC only | Actual validated-HTTPS FerriteCore download/install plus dependency/rollback fixtures; native UI/network pending. |
| K New-instance modpack | Passed on PC only | Actual worker fixture with hashes/ZIP protection/new-instance isolation; physical pack test pending. |
| L Instance isolation | Passed on PC only | Actual store clone/trash/restore and service import/export/world fixtures; console archive preserved separately. |
| M Licensed auth/ownership | Passed on PC only | Protocol/vault/token-redaction fixtures, sparse-runtime/native compilation; actual Microsoft consent/PS4 ownership/full launch unverified. |
| N Game/return/second Play | Passed on physical PS4 for1.85 path;1.86 pending | Lifecycle return and second game ticket. New Fabric/account path requires hardware test. |
| O Engine/audio/LAN/1080p/2GiB | Passed on physical PS4 for retained baseline;1.86 combination pending | Physical1.83/1.75 evidence and user reports; no new performance or mod-stability claims. |
| P Honest evidence/results | Passed on PC only | Bound receipts, private-source notes and this matrix. It does not certify unperformed physical tests. |

Exact component reports: `artifacts/native-launcher-input-reference-1.86-v2.json`, `native-launcher-auth-reference-1.86-v4.json`, `native-launcher-services-reference-1.86-v3.json`, `native-fabric-seed-1.86-v2.json`, `native-fabric-combined-reference-1.86-v3.json`. Integration/build/package/delivery receipts identify the actual final output and upload independently.

## Runtime compatibility roadmap

1. Validate1.20.1 Fabric and the four-mod combination on hardware, then individual Sodium/ImmediatelyFast/ModernFix/EntityCulling and Controlify/native adaptation. No speedup or compatibility is assumed.
2. Extend within Java17/LWJGL3 versions only after exact manifests, mappings, class transformation hooks, natives and game/world tests are ported per version.
3. Older Java8/LWJGL2 and newer Java21+ versions need separate runtime/native adapters; catalog visibility is not support. No delivery date or playable performance is claimed for them.

## Reproduction and physical test

All changes are additive under `native/launcher-v186/`. The build recipe consumes SHA-bound inherited native archives and the preserved working engine. Strict target link, SELF/TLS validation, PKG cryptographic validation, extraction and full FTP readback are required. Historical engine source/archive divergence is inherited and documented; this is not claimed a complete clean-machine public release.

The first console test should verify native input/default preset, then show the Microsoft code and QR. Leave Microsoft consent **unapproved**, report the exact registered app name and stop if it differs. After confirmation/ownership verification, test actual Fabric mod logs, a new isolated world, controller/USB input, audio, save/reload, LAN and normal Quit→launcher→second Play. Do not use original saves for the first experimental mod combination. Capture each game run separately. Physical FPS/mod compatibility and vault usability remain unverified until those tests finish.
