# OrbisCraft 1.88: QR-first login and real 1.87 launch failure repair

This is a native PS4 FW 11.00 integration candidate, not a claim that Fabric gameplay now passes. The 1.87 source/package/evidence and standalone working game remain intact. New code lives in `native/launcher-v188/`.

## Exact physical 1.87 failure

Both game attempts (runs `1792742571371105` and `1792742933279875`, build `e2b53c92-e28c-4e39-a5f4-9526ceb51282`) joined their workers with code **92 / EPROTO** and requested normal shell exit. Each fault record was empty; there were no game frames. Neither attempt reached Fabric or Minecraft Main. Do not call these a proven native GPU crash or blame Controlify without a mod stack trace.

The immediate exit was `Minecraft input 13 preflight failed code 92`. Entry 13 still pinned the old launch configuration to **3,688 bytes**, SHA256 `6e6c97b161cc1b8206c5cf0d6a2354aa8083350c0ef2cdc6be68af87ec1d632e`. The official installer generated **4,869 bytes**, SHA256 `ee245542979e3137b9e5b194fa8d73a0c87bad320c6ce7a3b3e44993ade92f77`, exactly matching its installed receipt. The collector's local text copy is sanitized; use its recorded source bytes/hash rather than hashing redacted text. The native table must not compare a legitimate generated file against an unrelated historical constant.

There is also a separate confirmed account-transfer defect: both fresh game processes recorded `inherited_descriptor_fstat_failed`, errno **9 / EBADF**. The sender wrote 1,219 bytes to its pipe, but the descriptor did not survive Sce LoadExec. Fixing only the file comparison would encounter this second blocker.

Evidence: `artifacts/native-launcher-1.87-outcome-v1.json`; raw bounded archives are `H:/PS4-Java-Builds/native-launcher-console-1.87/all-20261023T082057980881Z/receipt.json` and `services-20261023T082110276942Z/receipt.json`. Account vaults, passwords and token files were excluded.

The native account startup returned success and an official client/library/3,575-asset inventory exists. Old code did not retain distinct sanitized HTTP success stages, so do not invent individual Microsoft/Xbox HTTP receipts. The user physically confirms the launcher and QR page. Twenty-three NEW native Modrinth search jobs succeeded after 1.87 began; older TLS/copy failures in the same jobs archive are historical.

## Repairs

| Feature | Change | PC evidence | Physical status |
|---|---|---|---|
| QR-first startup | Native registration callback now only sets a notice. Session policy selects memory-only automatically for a fresh install. No confirmation/session-choice dialog. | Exact bridge protocol and session-policy checks | 1.88 pending; previous QR page user-confirmed |
| App identity | QR page names the configured Microsoft app and private-development status. Borrowed registration remains externally selected, never a PKG default. Verify Microsoft's displayed name; cancel on mismatch. | Native strict build/source checks | Display/consent identity pending |
| Stored account | Existing encrypted vault is refreshed after local unlock. Settings offers explicit encrypted storage for the next sign-in, disable/deletion, and Sign Out. | Actual core store/actions and vault/refresh fixtures | PS4 vault creation/unlock pending |
| File preflight | Remove only the generated configuration's obsolete fixed hash/size entry. Immutable packaged input hashes remain. `OfficialGameInstall.verify` still validates the configuration/client/libraries against the installation receipt before game entry. | Final consumed-header assertions and exact unchanged installer helpers | Next console launch pending |
| Account handoff | Replace inherited pipe with a bounded one-use named kernel shared-memory record. Check creation, private owner/mode, size, mapping and independent reopening before the launcher stops. Synchronize publish/consume/prepare. | Actual protocol fixture and strict imports/link | Orbis namespace survival across LoadExec pending |
| Visible failure | Preparation failure leaves the current launcher open. Failed receive gets a native error screen. Caught game-worker errors return to a fresh launcher with a retained error code and logs. No demo fallback. | Exact generated main/source assertions, native compile | Physical recovery/input pending; fatal unhandled native faults remain outside this catch path |
| Fabric/Controlify | Preserve the real upstream Controlify/YACL/Fabric API/Lithium/FerriteCore preset and existing game bridges. No substitute controller mod. | Genuine Knot/Mixin and Safe Mode host reference | Actual mod initialization/title/world/controller pending |
| Runtime/saves | Retain C1, GPU, OpenAL, LAN, process compatibility, 2 GiB ceiling and instance isolation. | Native archive/payload preservation receipt | Prior game baseline proven; new candidate needs regression test |

## What remembering an account actually means

No verified Orbis secure keystore or unattended unlock mechanism exists in this implementation. Saving a decrypting key beside an encrypted token would not solve that. Consequently **automatic secure cold-start login is not claimed**. Default QR sign-in retains refresh credentials in the live launcher JVM only; idle refresh remains automatic there. A successful still-valid game capability can return through shared memory without a second Microsoft login if the new kernel handoff works.

Optional Settings **Remember next sign-in (local unlock)** writes only a nonsecret preference. On the next Account / Switch account sign-in, a user-chosen local password encrypts the refresh token. Later cold starts ask for that local vault password, then refresh without another Microsoft browser consent where possible. No Microsoft password is handled. Turning remembering off deletes the persisted vault while the active memory session can continue. Sign Out clears the memory capability, encrypted vault and preference. No claim that the default memory session survives closing the application or restarting the console.

## Kernel handoff safety and limits

The record is a 16 KiB named `shm_open` object, not a token file. Names contain 128 random bits from `/dev/urandom`; creation is exclusive with mode 0600. Owner, permissions and exact size are checked before mapping via `sceKernelMmap`. Payload is bounded to 4 KiB; transfer lifetime is 120 seconds; the Minecraft capability has its own independently checked expiry. The receiver unlinks before consumption and wipes the mapping. A nonsecret pending-locator file permits cleanup after interruption. No account token is placed in argv, launch tickets or environment variables. Only the locator crosses LoadExec. This is volatile protected process-account memory, not a durable account key store or a defense against privileged jailbreak/debug access.

The linked import table contains the actual OpenOrbis kernel `shm_open`, `shm_unlink`, `sceKernelFtruncate` and `sceKernelMmap` entries. Host fixtures exercise the actual protocol under a simulated descriptor-closing boundary; they do **not** prove the PS4 kernel namespace survives its title transition. If the API is unsupported, precheck must report its code and retain the launcher. If the new process cannot reopen the record, a native visible error replaces silent return home.

## Verification and delivery

- Final build: `artifacts/native-launcher-build-1.88-v4.json`.
- Protocol/vault/refresh/redaction/installer/pack fixtures and final guards: `artifacts/native-launcher-review-1.88-v1.json`.
- Shared-record fixtures: `artifacts/native-account-shared-reference-1.88-v1.json`.
- Actual native input adapter fixtures: `artifacts/native-launcher-input-reference-1.88-v1.json`.
- Genuine Fabric/Mixin/Controlify/YACL and Safe Mode host checks: `artifacts/native-fabric-combined-reference-1.88-v6.json`. Game Main/controller initialization are not a host pass.
- C1/audio/CRT/native archive and payload preservation: `artifacts/native-launcher-preservation-1.88-v1.json`.
- Official installer/helper bytecode remains identical to the previously executed full install/repair reference; that evidence is explicitly reused after equivalence checks, not presented as a new PS4 installation test.
- Package/delivery receipts, once completed: `artifacts/native-launcher-package-1.88-v1.json` and `artifacts/native-launcher-delivery-1.88-v1.json`.

The distributed PKG still excludes proprietary Minecraft client/Authlib/assets. Owned account setup installs/repairs official content. Existing worlds and rescue PSJV00003 stay untouched; launcher remains PSJV00004. Five authentic preset JARs remain experimental; Sodium and the other unvalidated renderer mods are not enabled. No performance speedup or successful Fabric gameplay is claimed.

Manual test: install only the uploaded 1.88 candidate, open it, check direct QR login with the configured app notice (or local unlock if an existing encrypted vault is present), complete Microsoft's normal sign-in only if its registration matches. Enter the existing launcher, select the genuine 1.20.1 Fabric preset with Safe Mode off, and press Play. Report the furthest stage and any on-screen error code. If the title/world works, save normally, Quit Game and test whether the launcher returns without another browser login. Keep FTP enabled. No reset, fresh world, resolution exercise or proprietary credential upload is requested.
