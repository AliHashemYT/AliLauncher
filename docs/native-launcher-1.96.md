# OrbisCraft Launcher 1.96: Fabric memory and usable native profiles

This is a native PS4 candidate for firmware 11.00. It repairs the measured 1.95 Fabric failure, replaces difficult navigation with explicit profile/content actions, and adds a new isolated Fabulously Optimized 5.2.8 profile for Minecraft 1.20.1. It is not a claim that the entire pack is PS4-compatible.

## Physical 1.95 diagnosis

Run `1792769334395509` is preserved separately under `H:/PS4-Java-Builds/native-launcher-console-1.95/all-20261023T154529985591Z`. The sanitized summary is `artifacts/native-launcher-1.95-outcome-v1.json`.

The first captured fatal condition is **15:36:46, Server thread: `java.lang.OutOfMemoryError: Compressed class space`**. The render thread also fails class definition at 15:36:49; repeated fatal logging follows at 15:37:21 and a crash report at 15:37:24. The JVM requests exit -1. Native fault output is empty and no watchdog or termination signal was recorded. A player joined at 15:36:28 and world/player telemetry appears at 15:36:30; this was not merely a stuck100% screen.

The Java heap limit was 2048 MiB; maximum sampled heap usage was 779,275,184 bytes. The separate compressed-class limit was only16MiB, within a128MiB metaspace cap. Last sampled combined metaspace commitment was109,314,048bytes. Raising Java Xmx does not address this failure.

The last direct-pool snapshot reported capacity4,831,838,208bytes and largest free span264,241,152bytes; flexible available276,824,064bytes. These are sampled pool values, not aggregate unused RAM or a measured total graphics budget. The candidate does not impose a GPU cap or enlarge the Java heap.

First frame:78,309ms; first title:137,125ms. Physical1.95 reached a Fabric world but did not demonstrate sustained gameplay/save-reload or a performance improvement. Genuine Controlify GLFW discovery progressed; full controller gameplay is not independently confirmed.

## Changes

- `core/metadata_policy.h` and generated bootstrap: Fabric game processes use64MiB compressed class space and192MiB maximum metaspace. Admission requires112MiB additional native allowance, conservatively counting the larger reservation as well as committed-cap growth. Vanilla/frontend limits remain16/128MiB. Xmx stays2048MiB; insufficient admission must stop rather than consume GPU headroom blindly.
- Generated game status reports separate class metadata used/committed/reserved/limit bytes and combined metaspace limit. The C1 VM archive/image is unchanged; this is policy/telemetry integration, not a compiler rewrite.
- `core/ui.cpp`, `core/ui_layout.*`, `core/r4_bridge.cpp`: native My Modpacks library with six visible profile cards, explicit profile toolbar (Play, Content, Add Content, Settings, Versions, Clone), search and installed-mod Enable/Disable/Update/Remove buttons. Cards open profiles rather than immediately launching. Rendering and mouse hit regions share a layout definition. Options opens Settings; exit is explicit and confirmed. Controller, physical keyboard and mouse remain active. The PC instance-capacity macro conflict was fixed by renaming the local enum to LC_INSTANCE_LIMIT; native capacity remains32.
- `core/store.cpp`, `core/platform.cpp`: creates the FO default in its own new instance after authenticated frontend startup, with asynchronous copy progress. Existing instances/worlds are not replaced. Each instance retains separate game/mod/config/resource/screenshot/log/save directories and shared official assets/libraries remain cached. The new profile is selected first, marked experimental, and its mod count comes from actual files.
- `prepare_fo.py` / real Java installer: upstream mrpack `LpdvzsNf` from project `1KVo5zza`, version5.2.8, contains52 indexed files (49mod JARs and3resource packs) plus upstream overrides. SHA512/size validation and actual HTTPS/hash/path/transaction checks passed. The existing Orbis loader0.16.14 is used in place of upstream0.14.22; this adaptation is recorded in `orbis-pack.json`. Upstream mod bytes are unchanged, including Controlify1.6.0+1.20 and Sodium0.4.10. No substitute controller mod or proprietary Minecraft client/assets are added. The old optimized profile and its mods remain available.
- `services/LauncherServicesWorker.java`: allowlisted official GitHub release hosts required by this exact pack; TLS, download hashes, redirect checks and path validation remain enforced. No certificate bypass.

The user requested observing the open CurseForge window. Computer Use found it, but both permitted capture attempts timed out; the window was **not visually inspected**. The native redesign follows the documented profile → Content/Add Content → search → Install workflow rather than claiming a pixel-exact copy. Reference: [CurseForge getting started](https://support.curseforge.com/support/solutions/articles/9000196904-minecraft-getting-started). Upstream pack: [Fabulously Optimized versions](https://modrinth.com/modpack/fabulously-optimized/versions).

## Verification and limits

| Feature | PC result | Physical PS4 result |
|---|---|---|
| 1.95 failure | Correlated preserved run/logs and exact compiled limit | Confirmed class-space OOM after world/player observation |
| New class-space policy | Actual HotSpot held-class stress reproduces old failure;64MiB passes38,000 held classes; exact final native policy bound | Pending1.96 |
| Native profile/content UI | Actual native store/UI/layout/input action tests and rendered images; create/clone/trash/restore/pagination/search/install/toggle/update/remove/Play/save isolation | Pending1.96; not a physical HID pass |
| FO install | Actual52-file HTTPS importer/hash/transaction completed;49upstream mod JARs retained | Pending1.96 |
| FO runtime compatibility | Genuine Fabric/Knot/Mixin configuration, resources and entrypoint-class resolution pass with final bridge | Full game initialization/rendering/worlds/controllers unverified |
| Accounts, HTTP, source modules | Protocol/storage/handoff, TLS rejection, synchronous/async HTTP, rollback and source bindings pass | Prior working login/Vanilla/servers baseline preserved; current changes not a new physical pass |
| Engine preservation | Exact VM/image and linked GPU/audio/network archive bindings preserved | Prior vanilla/rescue evidence remains baseline;1.96 regression test pending |

Final native build: `artifacts/native-launcher-build-1.96-v3.json`. Metadata stress/reference-v2; native UI/core-v3; combined Fabric-v5; review/boot/auth-v4; preservation/directory-v3; resource/HTTP/input/shared/storage integration-v1. Package receipt `native-launcher-package-1.96-v3.json`, delivery/handoff-v1 must exist and match before treating the candidate as delivered. Receipts include command outputs, exact hashes and test boundaries. No PS4 FPS improvement is claimed.

## Manual console gate

Install ONLY `/data/pkg/OrbisCraft-Launcher-1.96.pkg`, titlePSJV00004. Keep the existing rescuePSJV00003 and all worlds. Check My Modpacks → profile → Content/Add Content with native inputs. With Safe Mode OFF, first test the previously failing Fabric instance/world without resetting; Save and Quit if it works. Then try the new isolated FO profile and report title/world/control/audio or its first exact error. Do not move original saves into the new pack automatically. Keep FTP192.168.1.18:2121 enabled and leave a failure available for separate session collection. No remote PS4 input is used.

The account SaveData keystone must match the existing own-app96-byte key after extraction. No account data, refresh/access tokens, device codes or vault contents are collected. The package excludes Minecraft client JARs/assets; licensed downloads remain ownership-gated. This remains a private development candidate: historical whole-runtime source provenance is partial, so no complete clean-public-build or redistribution-readiness claim is made.
