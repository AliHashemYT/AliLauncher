# Native launcher services, 1.86

These are actual file/network/install services for the Orbis Java 17 service JVM. They do not use WinHTTP, a PC web server, or a browser. `Json.java` is a strict bounded codec, so the service worker requires no Gson or game JAR on its classpath. The native launcher owns UI input, a background worker thread, and JNI lifecycle. It must enter the game through a fresh process rather than trying to recreate HotSpot.

## Entry point and files

Call `org.ps4java.services.LauncherServicesWorker.run(String root, String requestPath, String responsePath) -> int`.

Production root: `/data/ps4java/launcher/v1`. Each request and response must share one direct child of `root/jobs/`, for example `root/jobs/j-42/request.json` and `root/jobs/j-42/result.json`. Create that job directory first. The worker accepts `schema:1` requests and writes `schema:1,ok:true,result:{...}` or `schema:1,ok:false,error:{code,message}`. Result JSON contains no authentication tokens. A native-readable `display.ini` is also written on success:

```ini
schema=1
title=OrbisCraft online services
message=Repository results - PS4 compatibility is separate
count=20
total=152
offset=0
row.0.id=uXXizFIs
row.0.title=FerriteCore
row.0.description=Memory usage optimizations
row.0.version=
row.0.status=Experimental
row.0.enabled=1
row.0.actionId=uXXizFIs
```

Rows are bounded to 2048. Text values are flattened to bounded ASCII for the native font/INI parser; authoritative UTF-8 descriptions and IDs remain in JSON. Versions and project search IDs are different: selecting a project requires `modrinth.versions` before installing a chosen version ID.

`progress.json` is updated at most four times per second. Create `pause.flag` or `cancel.flag` inside the job to stop between stream chunks and operations. A paused/cancelled download retains its cache partial; retry from a new job, or remove the flag before retrying the existing job. No new instance or modified mods directory is committed on pause/cancel. Native UI may continue rendering while the worker performs I/O.

`root/service.lock` serializes service jobs. If the worker process is forcibly killed, it remains fail-closed. The native launcher may clear a stale lock only after establishing that no service worker/game process remains. File-journal recovery is performed on the next mods transaction. Do not remove an active lock to start concurrent mutations.

## Implemented actions

| Action | Request fields | Actual behavior |
|---|---|---|
| `catalog` | `query`, `type=all/release/snapshot/old_alpha/old_beta`, `sort=newest/oldest/name`, `offset`, `limit<=2048`, `requireRefresh` | Retrieves the entire official manifest, filters/pages it, and records a cached fallback explicitly as stale. Only the current native 1.20.1 port is launch-enabled. |
| `catalog.metadata` | `version` | Finds the exact official manifest entry and verifies the fetched version metadata against its SHA-1. |
| `modrinth.search` | `query`, `type=mod/modpack`, `category`, `version`, `sort`, `offset`, `limit<=50` | Live API search using AND facets for selected version, Fabric, project type, and category. All results remain Experimental/Unsupported rather than PS4 verified. |
| `modrinth.details` | `projectId` | Retrieves actual project description, gallery and metadata. Native image presentation is separate. |
| `modrinth.versions` | `projectId`, `version` | Retrieves exact compatible Fabric release metadata. |
| `mods.list` | `instanceId` | Lists managed mods plus inspected actual local/preset JARs. Local files are never silently marked PS4 verified. |
| `mods.install` | `instanceId`, `versionId` | Resolves required dependencies, verifies SHA-512, audits JAR metadata/native payloads, and stages an atomic mods-directory replacement. |
| `mods.update` | `instanceId`, `projectId`, optional `versionId` | Selects a compatible release when not pinned and executes the same dependency/transaction checks. |
| `mods.toggle` | `instanceId`, `projectId`, `enabled` | Renames only the selected instance's JAR to/from `.disabled`; refuses dependency-breaking changes and known desktop native payloads. |
| `mods.uninstall` | `instanceId`, `projectId` | Removes the selected managed/local JAR in a staged transaction; refuses to break required managed dependencies. |
| `imports.list` | none | Lists at most 128 regular `.mrpack` files directly under `root/imports`, with safe paths/action IDs. |
| `pack.install` | new `instanceId`, `name`, `versionId` | Downloads an actual `.mrpack` repository release, validates it and creates a new isolated instance. |
| `pack.import` | new `instanceId`, `name`, `archivePath` under imports | Same parser/installer for a local pack. Existing instance IDs are rejected. |
| `instance.backup` / `instance.export` | `instanceId` | Creates a bounded archive under `root/exports` including saves and instance metadata, without changing source files. |
| `instance.import` | new `instanceId`, `name`, `archivePath` under imports/exports | Validates an OrbisCraft export and copies it to a new isolated instance. Original instance/save files are not overwritten. |

## Isolation and transaction rules

Instances are rooted at `root/instances/<i-id>/game/`. Mutation is blocked while `root/active.lock` exists. Repository mods are installed only into that instance's `mods/`. The manifest is inside the same directory, `.orbiscraft-installed.json`, so directory commit includes both files and metadata. `mods.previous` retains the last committed directory until the next transaction. An interrupted rename is restored from the journal/previous directory before another mutation.

Pack content is first written to a new `<id>.pack-staging` directory. An existing destination or incomplete unrelated stage is never overwritten. Allowed pack content is `mods/`, `config/`, `resourcepacks/`, `shaderpacks/` and `options.txt`; archives cannot replace saves, logs, executable runtime files or launcher-managed metadata. Both `overrides/` and `client-overrides/` are applied. Client-unsupported files are skipped; optional client files are currently included. Failed/paused imports remove only their newly created stage; verified download objects/partials remain available for retry.

Every pack requires exact Minecraft 1.20.1/Fabric metadata and both SHA-1/SHA-512 for indexed downloads. **Installing content is not the same as preparing Fabric Loader or proving that a pack works.** The result explicitly returns `requiresLoaderPreparation:true`, `readyToLaunch:false`; the native Fabric integration must prepare/validate the pinned loader before Play. Imported packs default to an experimental 2048 MiB preset, with an explicit workload/native-memory warning. Larger heaps are rejected.

ZIP checks inspect the central directory and reject encrypted, split/ZIP64, symbolic/special/reparse entries, duplicate case-insensitive destinations, parent/absolute/drive paths, excessive entries, size and expansion ratios. Extraction uses normal files/directories only. Instance export/import is limited to 512 MiB compressed / 4 GiB expanded; oversized operations fail explicitly rather than partially replacing an instance.

## HTTPS and download policy

Production `HttpsURLConnection` uses the platform's existing DNS policy and Java trust store. It does **not** replace the trust manager or hostname verifier. The native launcher must initialize the application's existing router-DNS policy, without changing PS4 system DNS. Connections and read waits are bounded; redirects are manually followed only to approved repository hosts. Current hosts are Mojang metadata/assets/libraries, Modrinth API/CDN and Fabric metadata/Maven. Packs whose only downloads use other hosts fail with an explicit approved-host error; there is no insecure HTTP fallback.

Downloads use a shared content-addressed cache under `root/cache/objects`. `.part` files resume with Range/If-Range when possible. A server ignoring Range causes a fresh write, not append. Final byte count and digest are always verified before promotion. Hash mismatches are deleted/rejected. No cache result or API declaration implies game ownership.

## Evidence and limits

`artifacts/native-launcher-services-reference-1.86-v3.json` binds exact sources/JARs and logs. It passed actual sparse-runtime compilation and 67 host fixture checks. Live HTTPS tests retrieved **920 official versions**, historical/snapshot filters, SHA-1-verified 1.20.1 metadata, Modrinth search, compatible version metadata and an actual **FerriteCore 6.0.1** download/isolated install with verified SHA-512.

These are **PC-only service tests**, not proof of physical Orbis network behavior, native UI clicks or PS4 mod execution. No mod is marked physically verified. Fabric's real dependency/Mixin/runtime checks remain authoritative at game boot; API dependency declarations alone do not prove mod compatibility. Embedded/direct native payloads are detected and disabled, but dynamic native downloads, nested loader behavior and future platform calls still require actual Orbis auditing/testing. No Sodium, Controlify or performance improvement is claimed by this service receipt.

Primary specifications consulted:

- [Mojang official version manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
- [Modrinth search API](https://docs.modrinth.com/api/operations/searchprojects/)
- [Modrinth version API](https://docs.modrinth.com/api/operations/getversion/)
- [Modrinth pack format](https://support.modrinth.com/en/articles/8802351-modrinth-modpack-format-mrpack)

