# Native runtime inventory and reviewed crash reports

AliLauncher — created and maintained by AliHashemYT.

This addition belongs to the isolated2.50 candidate. It does not change Java17, C1, graphics, audio, networking, accounts or saves.

## Implemented service paths

`runtime.catalog` and `runtime.inspect` show the real support boundary: bundled native Java17; Java21 not integrated; Java25 as a separate experimental executable. There is no misleading Download/Install action.

The current native launcher statically links HotSpot and registered JNI providers into its executable. Cyrene's downloadable Orbis runtime packages are PRX exports tied to its native loader and libc hash. They cannot replace that executable or satisfy AliLauncher's input contract just by being extracted into a directory. Ordinary desktop Java packages cannot run on native Orbis either. On-demand installation therefore remains **blocked by native loader/ABI integration and compatible approved artifacts**. It needs a separate validated loader, dependency inventory, provenance/license checks, download pins and rollback; this revision does not fake that work with an archive download.

`logs.sanitizedPreview` opens only a regular `.log` or `.txt` directly inside the selected instance's `game/logs/` or `game/crash-reports/`. Without a specific file it prefers the newest crash report, then a normal log. It reads at most128KiB from a source capped at8MiB, keeps at most200 lines and bounds individual lines. It removes known credential-bearing/account/chat lines and redacts JWT-like tokens, long opaque identifiers, email, IP addresses, player UUIDs and local paths. Exceptions and stack methods remain useful. This is a best-effort filter; the user must review it before sharing.

`logs.sanitizedExport` requires explicit confirmation and the SHA256 digest of the reviewed text. If the log changed after review, export is refused. It saves only the sanitized report to:

```text
/data/ps4java/launcher/v1/shared-reports/alilauncher-sanitized-<digest-prefix>.txt
```

The original log is never edited. Existing different reports are never overwritten. Identical exports are idempotent. Files are staged, flushed and committed locally. No external sharing service or network upload is called; no credentials are included intentionally. A future upload action must show the exact sanitized text and destination and require separate user authorization.

## Verification

`native/launcher-v250/services/verify_runtime_recovery.py` runs the real helper code against a host filesystem fixture and compiles it against the actual sparse Java17 image. It checks redaction, retained exception details, rejected traversal, bounded line/tail handling, confirmation and digest checks, original-log preservation, idempotent exports, optional symlink rejection, no network calls and rejection of unverified runtime installation. The receipt is `artifacts/alilauncher-runtime-recovery250-reference-v1.json`.

These are **PC reference/build checks**, not a physical PS4 pass. The native UI, mounted storage, Java filesystem bindings, export behavior and runtime-information screens still need the2.50 console test. No chunk/FPS gain is claimed. The strict paired benchmark script and prior runtime comparison remain the basis for a later controlled same-version PS4 comparison.
