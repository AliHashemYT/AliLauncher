# Launcher services

`LauncherServices` is the portable C++17 application layer. Supply an `HttpClient`
and a data directory. HTTP/TLS, SHA-1/SHA-256/SHA-512 and archive decompression come
from platform adapters. The desktop server serializes service operations and
exports progress through `set_progress_callback`; do not call service methods
concurrently. It serves cached status while an installation job is running.

Profiles always retain `target: ps4`, firmware `11.00`, Java `17` and Minecraft
`1.20.1`. Creating a profile starts with vanilla to verify the base installation
before installing Fabric. Each profile has its own `instances/<id>/game` with
saves, mods, resource packs, configuration and logs. Hash-addressed downloads and
the Minecraft asset store live in `shared/`. Loader pins are stored separately
from runtime capability results.

## JSON operations

Call `dispatch(action, params)`. Successful calls return JSON; failures throw a
sanitized exception. The server turns exceptions into failed jobs. Unknown or
invalid inputs do not silently fall back to another Minecraft version or loader.

| Action | Parameters | Behavior |
| --- | --- | --- |
| `status`, `profile.list` | None | Profiles, account summary and install progress. |
| `profile.create` | `id`, optional `name`, `memory_mb` | Isolated vanilla profile; memory defaults to 1536 MiB. |
| `profile.rename`, `profile.settings` | `id`, optional `name`, `memory_mb`, `sensitivity`, `invert_y` | Update profile and controller settings. |
| `profile.delete` | `id` | Delete that profile and its content. |
| `minecraft.install`, `minecraft.repair` | `id`, optional `desktop_natives`, `assets` | Verify official client, Java libraries and assets. Repair also verifies the pinned Fabric libraries and managed mods. |
| `fabric.versions` | None | Available Fabric Loader versions for 1.20.1. |
| `fabric.install` | `id`, `version` | Install exactly that available Fabric version. |
| `auth.begin` | Optional `client_id` | Begin Microsoft device authorization. Returns visible user code and verification URI. |
| `auth.poll` | None | Respect the server interval and complete Microsoft → Xbox → XSTS → Minecraft authentication. |
| `auth.refresh`, `auth.logout` | None | Renew the in-memory session or erase credentials. |
| `modrinth.search` | `query`, optional `type` (`mod` or `modpack`), `limit` | Search filtered to 1.20.1/Fabric. |
| `modrinth.versions` | `project_id` | Compatible project versions. |
| `modrinth.install` | `id`, `version_id` | Install the selected mod plus required compatible dependencies. |
| `modrinth.pack.install` | `id`, `version_id` | Download a verified `.mrpack` release and import it. |
| `modrinth.installed`, `modrinth.remove` | `id`; removal also `project_id` | List managed mods or remove an unneeded project. |
| `modpack.import` | `id`, `path` | Import a local `.mrpack` into an installed Minecraft profile. |

`minecraft.install` downloads assets by default. Set `assets: false` only for
download diagnostics; launching a profile without installed assets is rejected.
Setting `desktop_natives: true` installs and extracts **Windows x86_64** natives
under `desktop-natives` for PC testing. Those DLLs never satisfy PS4 capabilities.
PS4 native Play remains dependent on genuine console Java/LWJGL/OpenGL ports.

## Authentication

Configure a Microsoft Entra **public-client** application owned by this project,
supporting personal Microsoft accounts and device authorization. Pass its GUID
to the constructor or `auth.begin`. The desktop executable also accepts
`PS4JAVA_CLIENT_ID` or `--client-id`. No borrowed launcher client ID is embedded.
Minecraft Services access for that application must be available; registration
and service approval are external requirements.

The device flow requests `XboxLive.signin offline_access`. Polling handles
`authorization_pending`, `slow_down`, denial and expiration. Xbox authorization
uses Minecraft's relying party. Authentication succeeds only after a Minecraft
Java entitlement and Java account profile are retrieved. All access, refresh and
device tokens stay in memory; status, progress, profile JSON and provider errors
exclude them. Closing the launcher requires signing in again next time.

`launch_details(id)` is an **in-memory-only** handoff to the runtime adapter. It
returns `main_class`, `classpath`, `jvm_args`, `game_args`, complete Java
`arguments`, `game_directory`, `natives_directory`, `java_major`, `target`,
`desktop_natives_installed`, account summary and `sensitive_values`. The latter
contains the access token for runtime output redaction. Never serialize this
object to status, job results, telemetry or disk. The runtime must redact both
live output and exceptions before returning a result.

## File integrity and recovery

The installer reads Mojang's version manifest and verifies the selected version
JSON against its advertised SHA-1. Every official artifact and asset is verified
by size and hash before entering the shared object cache. Fabric Maven SHA-1
sidecars are used when its metadata omits hashes. Modrinth JARs use SHA-512;
modpack files require both SHA-1 and SHA-512. Re-running an interrupted job reuses
verified cached downloads and fetches damaged or missing objects.

Profile changes are built in a sibling stage directory. The complete stage is
swapped into place only after all downloads and configuration succeed. Failed
mod or pack operations preserve the live profile and worlds. An interrupted
directory swap restores the previous profile on startup. This approach copies
profile data and therefore needs additional free disk space during modification.

`safe_profile_path` and the archive adapter reject absolute paths, parent
traversal, alternate data streams, device names, filesystem links, NTFS junctions and unsupported
archive entries. ZIP extraction bounds total expansion, per-file size and entry
count. `.mrpack` imports accept format 1, Minecraft 1.20.1 and Fabric Loader only;
skip client-unsupported files, apply common overrides then client overrides, and
prevent packs from replacing worlds or logs. Optional client files are included
by default. Import replaces the profile's mods set, keeping its worlds.

Mark gameplay with `set_profile_running(id, true)` and clear the mark when the
game exits. All profile mutation methods reject changes while it is running.
`profile_game_directory(id)` and `safe_profile_path` are the file manager's
validated access points. LAN pairing and allowed content roots are implemented
by the server; this service never starts a network listener.

When the PS4Java Fabric controller mod is installed, controller settings are also
stored in `game/config/ps4java-controller.json`. Updating profile sensitivity or
Y inversion updates those two config fields and the profile in one transaction,
preserving all other mod configuration. A malformed config prevents the entire
settings update. A rename or memory-only change does not parse or rewrite the
controller config. Installing the controller mod initially copies the profile's
settings into that config through the desktop server's `controller.install` action.

## Verification

`services-tests` runs deterministic mocked HTTP and real stored-ZIP fixtures.
It checks isolated profiles, running-profile locks, hash failures, repair,
architecture-specific native extraction, Fabric pins, required dependencies,
mod compatibility, transactional failure, pack traversal/overrides/world safety,
the complete authentication exchange, poll intervals, ownership denial, expiration,
launch arguments, token nonpersistence, dependency-update conflicts, repair of
managed mods, transaction recovery and real NTFS junction confinement. These are PC application tests, not evidence of native console
gameplay or real Microsoft account authorization.

Primary protocol references:

- [Mojang version manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
- [Fabric Meta endpoints](https://github.com/FabricMC/fabric-meta/blob/master/README.md)
- [Microsoft device authorization](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code)
- [Modrinth API](https://docs.modrinth.com/api/)
- [Modrinth modpack format](https://support.modrinth.com/en/articles/8802351-modrinth-modpack-format-mrpack)
