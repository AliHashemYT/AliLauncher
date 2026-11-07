# AliLauncher Mega Dev2.50 — integrated development candidate

AliLauncher — created and maintained by AliHashemYT.

Native Orbis, base jailbroken PS4 firmware11.00. This is a private development
build, not a completed public alpha. Physical acceptance is pending. No current
chunk speedup, Java21/25 installation or adjustable graphics cap is claimed.

## The actual2.49 failure

The user reported USB detection failed on the PS4. Read-only FTP collection
preserved33 bounded native/frontend logs and separately18 recent `usb.list`
job results outside Git. Every collected USB job returned success with zero
rows. The old code queried only `/mnt/usb0..7` and swallowed individual mount
exceptions. Consequently `/usb0` could never be discovered and the recorded
results cannot reveal the missing native error codes. Mounted application
metadata was unavailable during collection; no installation/version claim is
inferred from FTP directory names.

2.50 checks all16 paths (`/usb0..7` and `/mnt/usb0..7`) through genuine
`sceKernelOpen`, `sceKernelGetdents` and `sceKernelClose`, using public SDK
declarations, explicit no-follow directory flags, bounded interruption retries,
dirent validation and guarded buffers. The JNI bridge registers before account
startup. Rescan performs the checks again; Diagnostics displays each path and
open/read/close error. Fixed mount names and codes are saved in
`/data/ps4java/launcher/v1/usb-native-2.50.jsonl`, without account data or user
filenames. FTP-service access is not treated as application-sandbox proof.

This uses filesystems the PS4 already exposes; it does not format drives,
install a filesystem driver or claim NTFS support. FAT32/exFAT access still
depends on a readable mounted device. The actual native scan must run on PS4
before USB detection can be marked fixed on hardware.

## Implemented file manager and content workflows

- **Two real panes:** USB on the left; the selected instance's `game/` on the
  right. Both navigate nested folders. The right pane cannot reach launcher
  accounts, shared libraries, another instance or system directories.
- **Manual copying:** any regular file type and bounded complete directory
  trees, preserving names, UTF-8 and structure. `.toml`, `.json`, `.properties`,
  `.txt`, JARs and archives are copied verbatim, not extracted or converted.
  Compatibility remains the user's responsibility in manual mode.
- **Actions:** multi-select, Copy/Paste in either direction, Rename, New folder,
  confirmed Delete to recoverable Trash, Backups and verified Restore. Existing
  targets require explicit overwrite confirmation and a verified recoverable
  backup. Drive roots and parent navigation entries cannot be selected for
  mutation. Minecraft must be closed before mutations.
- **Progress/errors:** chunked copy progress, cancellation, checksum checks,
  source-change detection, stale-device errors and rollback on ordinary failure.
  Available filesystem space is shown as unknown when no genuine native query
  is implemented; desktop free-space values are never passed off as PS4 data.
- **Safety bounds:**128 selections,20,000 entries,64 directory levels,512MiB
  per file and2GiB total per operation. No-follow checks, same-file/alias
  rejection, case/name collision checks and exclusive staging protect originals.
  This is not an unlimited whole-disk file manager.
  A combined folder listing above2048 entries is rejected with a clear error
  rather than silently omitting files. Organize large directories into subfolders.
- **Guided imports remain:** version-checked world folders/ZIPs, metadata-audited
  mods, resource/data/shader packs, custom icons and isolated `.mrpack` imports.
  The existing modpack installer currently targets1.20.1 Fabric and explicitly
  reports matching loader preparation where still required.
- **Existing content tabs remain:** Mods, Worlds, Shaders, Resource Packs, Data
  Packs and Logs use the selected instance's real content. Manual FM complements
  their guided actions; it does not pretend arbitrary copied mods are verified.
- **Input:** existing touchpad/mouse cursor, keyboard search/editing and DS4
  navigation are retained. In Files, R1 changes panes, Square selects, Triangle
  copies, Options pastes and L1 focuses actions. Ctrl+C/V, Delete and F2 are
  supported. On-screen actions provide pointer access to the same operations.

## Crash reporting, downloads and runtime status

The Logs workflow adds a bounded sanitized preview and an explicitly confirmed
local report export. It removes recognized credential/chat/identity/network
patterns and requires the reviewed content hash. Nothing uploads automatically.
Sanitization is best effort: inspect the report before sharing. Original logs
remain unchanged. See [runtime/recovery detail](alilauncher-runtime-recovery250.md).

The existing shared verified cache, range/ETag downloads, partial-download
completion recovery, corrupt-cache repair and mod transaction recovery are
retained and tested. This does **not** add a complete Forge/NeoForge processor
installation recovery engine.

The runtime screen reports Java17 bundled, Java21 not ported and Java25 isolated
experimental. The stable launcher embeds HotSpot and JNI/native providers in
its executable. Cyrene's loadable PRX/libc-specific runtimes are not drop-in
replacements; downloading their files cannot activate them safely. There is no
fake Download button. On-demand installation requires a supported native runtime
loader, compatible versioned ABI/dependency inventories and approved artifacts.

The existing1536/2048MiB Java heap choices remain available per instance. The
graphics allocator stays automatic. Cyrene's3072MiB combined cap is not our
measured memory budget. No adjustable GPU cap, larger heap or change to the
verified demand-backed allocator is introduced without new memory evidence.

## Performance and experimental versions

The [pinned Cyrene comparison](cyrene-runtime-comparison.md) found C2 and
ParallelGC in its runtime versus our proven C1/Serial-only archive. These
components cannot be enabled with flags in the current binary. They need a
separate JVM build and generated-code/GC/safepoint tests. No matched physical
1.20.1 Vanilla seed/snapshot/route measurements exist; the user's Cyrene
observation was in its latest Vanilla. The strict benchmark parser rejects
different versions/settings and PC-versus-console comparisons.

Therefore2.50 preserves FPS/runtime behavior rather than claiming an invented
terrain improvement. A measured chunk optimization remains outstanding.
Java25/Minecraft26.3 source stays on `experimental/java25`;2.50 neither modifies
it nor promotes its unverified real-game title/gameplay milestones.

## Preservation and reproducibility

The verified Dev2.34 package is the explicit archive-backed base;2.49 and all
rescue PKGs remain available. All affected frontend units and the new native
bridge are compiled. The session body and game/auth/Fabric Java classes retain
their bytes. The real bridge hash regenerates all15 native input pins, which
are checked again against the fully extracted PKG. Same titleID `PSJV00004`,
keystone, account encryption and instance/game data paths are preserved.

No console world, account, icon, mod or profile is deleted/migrated by building
or uploading. Package installation/launch is manual. The existing private
authentication configuration remains private and is not authorization to
redistribute another application's registration. Upstream notices remain.

This is an incremental local development build with explicit archived
dependencies, not a clean-clone redistributable release. Main/stable stay
unchanged. No public repository or release is created.

## Limits of recovery

Normal errors/cancellation roll back. Forced process termination during a
multi-item commit may leave some completely copied items and separate stages;
prior overwritten content remains in recoverable backups. The whole selection
is not claimed atomic across power loss. Do not permanently remove hidden
staging/backup folders while investigating. Use the same selected USB alias
when restoring a backup; alias identity/cross-alias restore is not normalized.

Host symlink-creation fixtures are unavailable under the current Windows
privileges. Production guards reject links, but no physical symlink test is
claimed. The hard-link alias fixture did execute. Host/component checks do not
prove physical USB mount visibility, JNI I/O, input, gameplay or throughput.

## Build and first physical test

Run `python native/launcher-v250/verify_all.py`, commit the source, then
`build.py`, `package.py`, and `deliver.py --host 192.168.1.29 --port 2121` in that
directory. Only one consolidated PKG is delivered:
`/data/pkg/AliLauncher-Mega-Dev-2.50.pkg`. Delivery never overwrites a package and
verifies the entire remote file by SHA-256 readback.

Install as an upgrade. Start with a disposable instance and USB test folder:
open Files → Rescan; if missing, open Diagnostics and retain the screen. Browse
USB left and `config/` right, select files/folder, Copy/Paste. Change a disposable
file and confirm replacement, then restore its backup. Try Rename/New folder/
Trash/Restore and export the test copy to USB. Keep original worlds untouched.
Then verify one matching-version test world, audio/controller, Save and Quit and
launcher return. A guided world import is optional after manual copying works.
Never open a1.20.1 save in1.8.9. Leave any failure visible with FTP enabled.
