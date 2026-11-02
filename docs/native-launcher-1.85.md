# OrbisCraft native launcher 1.85

Phase 1 candidate for a base jailbroken PS4 on firmware 11.00. Physical frontend,
launcher/game handoff and return tests are pending. This is not the completed
Fabric/modpack product. It is a real OpenOrbis native executable, not a PC web app.

## What this build implements

- Native 1280x720 VideoOut interface, dark theme, original instance artwork,
  large text, PlayStation button prompts and DualShock navigation.
- Native on-screen naming keyboard; no browser, mouse or PC service for the UI.
- Instance selector, create, clone, rename, recoverable delete and Play.
- Per-instance 1536 MiB baseline or experimental 2048 MiB maximum. Larger values
  are rejected. The copied 1.83 instance keeps its 2048 MiB setting.
- Clone runs on a bounded-stack worker, with progress displayed. Failed clones
  remain unlisted staging directories; original data is untouched.
- Native launcher pages for Mods, Modpacks, Downloads and Settings. The online
  catalog actions and Fabric templates are explicitly locked, not simulated.
- One JVM per fresh game process. Quit Game requests a fresh launcher image.
  The self-relaunch operation still requires physical Orbis verification.

L1/R1 changes pages; D-pad/stick selects. Cross selects/plays; Circle goes back;
Square clones the selected instance; Options exits. In the on-screen keyboard,
Cross types, Square erases, Triangle commits, Circle cancels. Names currently use
the Latin letters, numbers, spaces and punctuation shown on the keyboard.

## Preserved engine and entitlement scope

The game baseline is physical 1.83, not the untested 1.84 mesh optimization.
All 568 C1 VM archive members and native GPU, display, audio, LAN, screenshots
and input adapters remain unchanged. Of existing Java bridge classes, only
RealMinecraftStart changes: it selects the instance directory, tees run logs,
and leaves the heavy heap stress test behind the developer option.
The new InstanceSelection class validates the selected directory and metadata.
All 61 shared-game input guards remain; only the launch JAR hash changes.

The launch remains the legitimate official Minecraft 1.20.1 demo, using the
existing locally obtained files and normal demo restrictions. It does not grant
ownership, add an offline full-game mode, or bypass online checks. Native
Microsoft device login/entitlement integration is a later milestone; existing
desktop service implementation is reference code, not a native implementation.
No TLS, firmware, account or system-DNS settings are changed.

Keyboard/mouse gameplay remains the tested input baseline. Native controller
navigation works in the frontend implementation; full controller gameplay and
Controlify are not physically validated by this build.

1.83 verified an actual 2048 MiB MaxHeapSize and one approximately 237-second
saved gameplay interval, with only 265.875 MiB minimum direct-memory headroom.
That is not unlimited stability or sufficient headroom for 2560 MiB or more.
1536 MiB uses Xms768m; 2048 MiB uses Xms1024m. Java still reports four processors
within six permitted cores. No new scheduling or rendering optimization.

## Storage and isolation

The data root is /data/ps4java/launcher/v1.

    instances/<id>/instance.ini
    instances/<id>/game/saves/
    instances/<id>/game/mods/
    instances/<id>/game/config/
    instances/<id>/game/resourcepacks/
    instances/<id>/game/shaderpacks/
    instances/<id>/game/options.txt
    instances/<id>/game/screenshots/
    instances/<id>/game/logs/

Shared signed 1.20.1 client/libraries/assets continue using the existing verified
paths referenced by the frozen launch.properties. These are not copied per
instance. Runtime/native libraries are packaged once within the launcher title.
An existing-instance template is read only for shared launch inputs; the selected
instance supplies gameDir. It cannot replace classpath, native libraries, game
version, credentials or JVM options.

Seed instance i-rescue-183 is a separate copy of the archived 1.83 saved world.
The original and progressed 1.83/1.84 directories remain untouched.
New instances have independent game directories. Clone copies regular files,
rejects links/special files/unsafe names, skips session.lock, bounds depth/files/
bytes and publishes only after completing file writes and metadata.
There are at most 32 listed instances. This first implementation serializes
mutations; active-game lock prevents editing/cloning/deleting while selected.
Deletes rename into root/trash/<id>, without recursive deletion.

Metadata writes use exclusive pending files, file fsync, previous metadata and
rename. These are staged rollback primitives; no claim of fully transactional
cross-file filesystem snapshots or hardware power-loss certification.

## Process lifecycle

Play records selected.ini, active.lock and a one-use launch.ticket, closes native
frontend VideoOut and Pad handles, and requests
sceSystemServiceLoadExec("/app0/eboot.bin", ...).
Fresh entry consumes the ticket before creating HotSpot and requires ticket,
selection, lease and listed vanilla metadata to agree. It starts that instance
with its RAM selection. No process starts a second JVM.

Normal original-game exit0 saves native evidence, releases the instance lease,
and requests the same executable with no game ticket. Fresh entry opens the
frontend. A returned self-exec error is recorded; the checked old shell-exit
fallback remains. Native launch tickets are never repeatedly auto-retried.

Unexpected shutdown leaves a lease; next launcher entry offers Safe Mode and
does not automatically restart the game. Vanilla already ignores mods. Genuine
Fabric safe-mode mod filtering is gated on the Fabric milestone, not claimed
implemented here. Forced PS4 Close Application safety is still unresolved; no
guarantee of a save after uncatchable termination.

Read lifecycle.jsonl for native frontend, handle-release, ticket consumption,
self-exec return/error and game-return evidence. Old run logs remain separately
archived under gpu-probe/v185-<run> plus instance game/logs/orbis-<run>. UI boot,
game boot and normal return must all be observed on PS4 before marking this
lifecycle supported on firmware 11.00.

## Fabric and catalog work

Pinned research: Fabric Loader 0.16.14 and exact current Fabric/1.20.1 candidate
metadata for Fabric API, Controlify, Lithium, FerriteCore, Sodium, ImmediatelyFast,
ModernFix and Entity Culling, in native-launcher-candidates-1.85-v1.json.
No candidate is installed, enabled by default or marked PS4 Verified.

Fabric's real Knot classloader/Mixin transformations must coexist with this
port's signed-class/native compatibility patches. Those patches currently target
vanilla obfuscated names; downloading a loader does not establish integration.
Phase 2 must prove mapping/transform order, initialization, JNI/resources and
saving on the console before unlocking Fabric templates.

Controlify's desktop SDL/JNA/HID dependencies cannot be treated as Orbis natives.
The existing original GLFW Fabric controller bridge is also only a compiled
reference until actual Fabric/controller tests pass. Sodium and the remaining
mods require individual tests, exact dependency records, then combination tests.
No C2ME or terrain/thread algorithm changes are bundled.

Modrinth dependency/pack/download/auth logic exists in the desktop services.
Its WinHTTP/filesystem assumptions must be ported to native interfaces before
unlocking catalog/install actions. Native .mrpack import, resumable download UI,
native authentication and a physically validated default mod preset are pending.
There is no CurseForge download scraping or proprietary application dependency.

## Evidence and next physical gate

Final build: artifacts/native-launcher-build-1.85-v4.json.
Final PC reference: artifacts/native-launcher-reference-1.85-v3.json.
Native link is strict. Actual store/UI code passes create/clone/file independence,
RAM bounds, naming, lock, trash and controller keyboard checks. The actual Java
boundary verifies independent gameDir/log copies and rejects escape IDs, wrong
versions and unverified Fabric. Original bridge class byte comparison and input
guard checks pass. Native launch/return remains hardware pending.

Font: Barlow, SIL OFL1.1; original copyright/license retained with its baked atlas.
Artwork and frontend are original project code. No Bandit/CurseForge code copied.
Inherited runtime whole-binary provenance remains partial; this is a private
development PKG, not a public redistribution release.

New title ID PSJV00004 (OrbisCraft Launcher), separate from rescue PSJV00003.
Manual package: /data/pkg/OrbisCraft-Launcher-1.85-final.pkg.
Check the package/delivery receipts for completed validation/readback.

Physical gate: open controller frontend; create/name a vanilla instance; clone
the prepared world; Play the copied world, check gameplay/audio/save, Quit Game
and verify return to the frontend; select/play again to prove a fresh process.
No performance benchmark, resolution exercise or mod compatibility claim.


## Final filesystem audit correction

The plain 1.85 package is superseded; install only 1.85-final.pkg.
Inspection of the linked orbis-compat archive confirmed its lstat is an alias
to following stat. The final native frontend scopes a separate no-follow
adapter to launcher files only: it uses the directory-entry type to reject links,
accepts only regular files/directories, and fails closed on unknown type.
It never changes the global stat/lstat used by the working game.
Exact adapter fixtures prove links never reach following stat and unknown type
returns an explicit error. Physical directory replies still require console
testing. Target ABI is the public OpenOrbis dirent layout; no proprietary SDK
definition was introduced.

The corrected package has its own v2 validation/readback receipt, final native
build v4 and reference v3. The superseded package and first copied seed remain
preserved. The final upload does not reset or overwrite that copied seed.

Primary references for later integration: [OpenOrbis public SystemService API](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/master/include/orbis/SystemService.h),
[Fabric Loader and Knot](https://wiki.fabricmc.net/documentation:fabric_loader),
[Controlify SDL/JNA bindings](https://github.com/isXander/libsdl4j-controlify),
and [Barlow SIL OFL](https://github.com/google/fonts/blob/main/ofl/barlow/OFL.txt).
These references are not hardware validation of this port.
