# AliLauncher Dev 2.49 — USB content and Cyrene comparison

AliLauncher — created and maintained by AliHashemYT.

This is a private development candidate for native Orbis, base PS4 firmware
11.00. It is not a public alpha or a demonstrated chunk-performance improvement.
The source comparison is in [cyrene-runtime-comparison.md](cyrene-runtime-comparison.md).

## Implemented candidate

- Native instance Content actions open a real USB browser for mounted
  `/mnt/usb0` through `/mnt/usb7`, including nested directories and search.
- Controller Cross opens a folder; Square selects an import. Mouse/touchpad
  buttons use the same actions; keyboard text search and existing navigation
  remain available. The confirmation dialog identifies the destination instance.
- Worlds import as a new folder from an existing folder or a ZIP. Import checks
  bounded `level.dat` NBT and the selected game version; no world is opened or
  upgraded automatically. Existing names are refused, never overwritten.
- Local Fabric/legacy Forge JAR imports inspect metadata, selected loader,
  Minecraft version and desktop-native payloads. Uncertain versions or native
  dependencies remain disabled/experimental, not PS4-verified. Dependencies are
  not automatically inferred for arbitrary local JARs.
- Resource/data packs validate `pack.mcmeta`; shader ZIPs validate their
  layout. Data packs require choosing a specific existing world. PNG/JPEG
  icons use per-instance artwork and preserve existing artwork files.
- `.mrpack` imports use the existing verified-download installer, create a
  separate instance, and currently accept its supported 1.20.1 Fabric path.
  Unsupported Forge/NeoForge modpacks receive an error rather than a false pass.
- Selected worlds, mods and packs can be exported as verified copies into a
  USB destination. Exports never overwrite existing files. Logs and account
  stores are excluded from this content-sharing path.
- Staging, hash verification, no-follow paths, archive path/link checks,
  expanded-size/count/CRC bounds, cancellation and rollback protect originals.
  Limits are 512 MiB per file and 2 GiB expanded per content operation.
- Instance memory selection clearly offers the existing 1536/2048 MiB Java
  presets. GPU memory remains automatic. There is no fake adjustable cap or
  claim that Cyrene's combined 3072 MiB limit applies to our allocator.

## Preservation and build

The archived, physically accepted Dev 2.34 Java17 frontend/runtime package is
the explicit base. Every frontend translation unit is rebuilt against the same
merged headers. Only the USB service/worker classes change in the bridge;
account, Fabric, game and runtime classes retain their exact bytes. The native
session body is unchanged and all fifteen input hashes are regenerated from
the actual payloads, then rechecked after complete package extraction.

The Java17 VM, C1, Mesa/Zink/RADV, audio, networking, saved-account encryption,
game paths and bundled working profiles remain unchanged. The rollback PKG is
retained. No console world, account or profile is read or migrated by the build.
Java25/26.3 remains a separate experimental track; this candidate does not ship
a new Java25 runtime or claim its title screen works.

This private build inherits local archived dependencies. It is not a clean-clone
reproducible release. The temporary, explicitly selected private authentication
configuration is preserved; permission to redistribute the borrowed registration
is unverified. The permanent AliLauncher registration remains the release goal.

Build: `python native/launcher-v249/build.py`; package:
`python native/launcher-v249/package.py`; deliver:
`python native/launcher-v249/deliver.py --host 192.168.1.29 --port 2121`.
Delivery refuses an existing filename and reads back the entire remote file.
Receipts under ignored `artifacts/` bind source commit, actual executable,
retained providers, payload hashes, rollback and delivery status.

## Verification boundary

Host tests execute production service and UI bodies with fixture/platform
boundaries stated in their receipts. They cover archive rejection, no-overwrite,
copy/hash integrity, isolated modpacks, active-game rejection, cancellation,
controller/pointer actions, confirmation and nonoverlapping hit regions. They
do not prove physical USB mounts, console I/O/JNI, controller input or gameplay.

PS4 acceptance is pending: USB browse/import/export, the new memory dialog,
retained login, game launch, audio/controller, save/reload and return. Until
performed, these are PC/native-build checks only. No matched Cyrene1.20.1
benchmark exists. The user's Cyrene observation was in its latest Vanilla.

## First physical test

Install only the delivered Dev2.49 upgrade. On a USB drive, place a disposable
Minecraft1.20.1 world copy (folder or ZIP) and an optional PNG/JPEG. Select a
matching disposable instance, open Content → Worlds → USB import, browse the
drive, select the world and confirm its version. A second import of the same
name must refuse to overwrite it. Export the imported copy to a new USB
destination; optionally change that instance's cover from USB. Launch only the
new matching-version world, briefly check controls/audio, Save and Quit, then
Quit Game. Do not move original worlds or open1.20.1 saves in1.8.9.

Keep FTP enabled after a failure. `collect.py` only retrieves bounded recent
native logs into unique directories outside Git and never requests account
stores, job request bodies or worlds. Report the first failing action/error.

## Remaining work

- Matched physical1.20.1 Vanilla chunk/FPS benchmark and a separately validated
  C2/ParallelGC experiment; no renderer replacement or unmeasured speedup.
- Native-compatible runtime21/25 release inventories and authorized on-demand
  downloads. Desktop Java archives are not usable Orbis runtimes.
- Broader non-mod Modrinth content browsing, modern Forge/NeoForge installer
  recovery, runtime manifests, optional sanitized log sharing and GPU-budget
  controls require additional implementation/physical testing. Existing shared
  caches, resume/hash checks, crash preview and account management are retained.
- Public alpha licensing/authentication approval/fresh-install acceptance.
