# OrbisCraft Launcher 1.92 — Fabric resource capacity and easier mod installs

Native base PS4/FW11.00 candidate. Preserve the physically working 1.91 boot,
licensed Vanilla runtime, standalone rescue, graphics/audio/network archives and
existing instances/worlds. This is not a declaration that Fabric gameplay or
automatic saved login now works on hardware.

## Actual 1.91 evidence

`artifacts/native-launcher-1.91-outcome-v1.json` binds separate archived sessions
and the service results. Microsoft authentication, Xbox Live, XSTS, Minecraft
Services and Java ownership/profile verification all passed on PS4. Native boot
recovery from 1.90 is physically confirmed. Licensed launch identity reached the
game. Vanilla reached its actual title; this collection does not add a new
gameplay/save/LAN acceptance claim.

Fabric runs `1792753554277754` and `1792753660232703` discovered 73 mods including
nested components: real Fabric API, Controlify 2.1.2, YACL, Lithium and FerriteCore.
Their terminating Java exception was `Failed to obtain root directory for mod
'fabric-renderer-api-v1'`: ZipFS could not open its processed JAR's FileChannel.
The subsequent crash-report write explicitly failed with **No file descriptors
available**. Minecraft called the JVM exit hook with **-2**; no native signal
record was produced. Do not classify that path as a proved native GPU fault.

The best-supported diagnosis is file-descriptor pressure during mod resource
initialization. The prior logs do not contain the actual soft/hard FD limits or
an inventory, and the first NIO error says only `Unknown error`. Therefore the
precise kernel limit and whether a handle leak contributes remain **unmeasured**.

Controlify's HID/JNA loading warning (`orbis-x86-64/libjnidispatch.so` missing)
was caught before the terminating exception. Keep real Controlify and its GLFW
fallback; do not substitute a controller mod or call controller input verified.
Lithium also failed to create its relative configuration parent. The process
still advertised `/app0/runtime` as user.dir rather than the selected game path.

Saved credentials were not persisted: five account storage attempts returned
`0x809f0008`. The old `mount_failed` marker covered module loading, initialization,
user selection and mount, so it did **not** identify which API returned it.
The independently implemented [shadPS4 error definitions](https://github.com/shadps4-emu/shadPS4/blob/main/src/core/libraries/save_data/savedata_error.h)
name this NOT_FOUND; that is not proof of its console cause. The extracted 1.91
PKG already contains an automatically generated 96-byte `sce_sys/keystone`, so
this repair does not assume that file is missing or copy another app's key.

Modrinth search, project details and version listing succeeded physically.
Job `j-6adb40b2-4` then sent project ID `YL57xq9U` as a **version** ID and received
HTTP404. `LauncherServicesWorker.display` preferred `project_id` over `id` for
version rows. This is a confirmed UI-to-service identifier defect, not a TLS or
download-host failure. Older archived jobs with empty trust anchors belong to
older runs and are not attributed to this 1.91 request.

## Changes

- Correct version-row IDs. Add a real **Install** button on search results and
  controller **Square** for the same action. Cross still opens details.
- Resolve the selected instance's Minecraft/Fabric release automatically,
  preferring a release over beta; verify project/version identity, file hashes
  and required dependencies through existing transaction/rollback code.
- After successful one-click mod installation, show Installed Mods. Keep PS4
  compatibility explicitly Experimental/Unsupported, never infer a hardware pass
  from repository metadata. Modpack Install creates a separate instance.
- Adopt an identical local/bundled upstream JAR only after its SHA512 matches.
  Reject different enabled versions with the same actual Fabric mod ID, preserving
  files and saves. Disable/uninstall is available through Installed Mods.
- Synchronize controller-entered search text with the visible field. Back from
  mod details/version pages returns to search rather than jumping Home.
- Set the actual native cwd to the checked selected instance game directory
  before JVM initialization, then derive `-Duser.dir` from getcwd. This aligns
  java.io.File and NIO relative configuration/resource paths.
- Add a guarded native FD policy before JVM creation. Use **BSD resource8**,
  documented in [FreeBSD resource.h](https://github.com/freebsd/freebsd-src/blob/releng/9.0/sys/sys/resource.h),
  rather than the compatibility header's Linux resource7. Validate written
  output/canaries and readback. Raise only the soft limit to min(1024, existing
  hard limit), never lower a higher limit, never request a hard-limit increase.
  Query/set failures remain visible, not fabricated successes.
- Preopen bounded FD telemetry and record counts at JVM admission, pre/post Knot,
  before game Main and on its return/failure. Scans are capped at4096 and marked
  incomplete when applicable. No per-frame scan or filenames/credentials logged.
- Preserve secure SaveData storage. Record individual module/init/user/mount API
  results, with no user ID or secret content. If CREATE2 specifically returns
  NOT_FOUND, retry explicit CREATE once for **ORBISACCOUNT1 only**; if it already
  exists, retry RDWR. Never alter another app/user's saves. Existing roundtrip,
  atomic write, encrypted OS storage and memory-only failure fallback remain.

The creation API pattern is consistent with the public
[Apollo SaveData implementation](https://github.com/bucanero/apollo-ps4/blob/main/source/settings.c).
Whether the bounded retry resolves this console's storage failure is **pending**.
There is no plaintext refresh-token fallback, embedded key, password requirement
added or claim of a jailbreak-proof keystore.

## Validation matrix

| Feature | Physical 1.91 | 1.92 PC verification | 1.92 physical |
|---|---|---|---|
| QR/auth/ownership | Passed | Protocol/expiry/guard fixtures pass | Pending regression |
| Saved login | Failed0x809f0008 | Actual adapter first-create/existing/remount/write-failure fixtures pass | Pending; not claimed fixed |
| Fabric | Resource initialization failed | Upstream discovery/Knot/Mixin/Safe Mode reference passes | Title/world/controller pending |
| Mod browser | Search/details/versions passed; install404 | Actual native click/Square dispatch, distinct version IDs, recommended release/dependencies, duplicate-ID protection and rollback pass | Install/download/load pending |
| FD capacity | Exhaustion reported; limit unmeasured | Actual admission functions reject unwritten/corrupt/failed APIs and preserve hard limit | Real limits/counts pending |
| Game directory | Relative config creation warning | Checked chdir/getcwd launch path bound in final build | Config writes pending |
| Engine/data preservation | Working baseline retained | Exact boot image, VM/graphics/audio archives preserved | No new gameplay stability claim |

Tests do not execute Minecraft Main or controller hardware on PC. Input fixtures
test behavior and Orbis compilation; the separate current-core reference executes
the actual native launcher UI/action handlers. No fabricated full-game/mod passes.

## Reproduction and delivery

Final native build receipt: `artifacts/native-launcher-build-1.92-v5.json`.
Local v1/v2/v3/v4 candidates are superseded and were not uploaded. Reuse the exact
`launcher-modulepath-1.91-v2.json` policy; do not regenerate the boot image or run
copied legacy runtime-contract builders. Historical whole-runtime reproducibility
and public redistribution readiness remain unclaimed.

Run `build.py v5`, `verify_file_budget.py`, `verify_core.py`,
`auth/verify_platform.py`, `verify_final.py`, `verify_auth_bindings.py`,
`verify_preservation.py`, `verify_boot_integration.py`,
`fabric/combined_reference.py`, `auth/verify_shared.py`, `input/verify.py`,
then `package.py`, `deliver.py`, `finalize.py`. Scripts reject receipt overwrites.

Remote package: `/data/pkg/OrbisCraft-Launcher-1.92.pkg`, PSJV00004.
Package/delivery receipts contain the exact local path, SHA256 and full FTP
readback. No automatic PS4 install/launch or remote control. No proprietary
Minecraft client/Authlib/assets or replacement controller mod in the package.

Physical test: check account restore after closing/reopening the app; report any
storage code. Select a Fabric instance, browse/search a mod and use Install or
Square. Then launch Fabric with Safe Mode OFF and report title/world or its
visible failure. Keep FTP enabled. No world reset, resolution exercise or token/
password/device-code sharing. Only claim passes once the console evidence exists.
