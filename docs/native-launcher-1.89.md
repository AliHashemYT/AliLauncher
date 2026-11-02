# OrbisCraft 1.89: account persistence, outbound networking and Fabric repairs

Native base PS4 firmware 11.00 candidate. The separately installed rescue app and all existing worlds remain untouched. This is a repair of working 1.88 Vanilla, not a new engine or renderer.

## Physical 1.88 evidence

Collected every available v188 run separately before changing source:

- `H:/PS4-Java-Builds/native-launcher-console-1.88/all-20261023T094329108939Z/receipt.json`
- `H:/PS4-Java-Builds/native-launcher-console-1.88/services-20261023T094559309957Z/receipt.json`
- Summarized with bound source hashes in `artifacts/native-launcher-1.88-outcome-v1.json`.

Producer UUID: `bad653c4-992e-449f-ba08-5b404af24f34`.

| Run | Actual evidence |
|---|---|
| 1792746316219656 | Licensed ownership marker, Vanilla gameplay and JVM exit-hook record. |
| 1792747020213192 | Licensed Vanilla gameplay; outgoing Server Connector failures at 09:25:09, 09:30:55 and 09:34:01 console-log time. |
| 1792748350289487 | Fabric Loader 0.16.14 discovers the upstream mods, then fails during Mixin configuration. Worker returns 92 after about 35 seconds; VM destruction returns, native fault record is empty, and shell exit is requested. No modded gameplay. |

Fabric's first causal exception is `NoClassDefFoundError: java/sql/Time` in Mixin's shaded Gson. The reference desktop JVM contained java.sql, hiding the stripped Orbis image defect.

The first outgoing connection exception is `NoClassDefFoundError: javax/naming/directory/DirContext` at vanilla `fgc.<clinit>` (server name/SRV resolution), before TCP connect. Later attempts see the same poisoned class initializer. This explains a connecting screen with a dead connector thread. It does **not** prove the native socket/selector path is otherwise correct, nor does it prove every server-list ping failure has the same cause.

The native harness routed the VM exit hook back to the launcher but routed a normally joined game worker directly to Home. This is why the caught Fabric error still looked like an immediate exit.

## Changes

### Runtime image and DNS

Added source-built `java.transaction.xa`, `java.sql`, `java.security.sasl`, `java.naming`, `jdk.naming.dns`, and `java.compiler`. The latter fixes a second failure reproduced with restricted modules: MixinExtras needed `javax.annotation.processing.Messager`. No desktop Java class files are copied into the Orbis image.

Sources are from pinned public OpenJDK BSD commit `4393b4c31a406bdf46aea1c092c1828846a5b962`. Existing classes/resources are compared byte for byte after jlink, excluding generated SystemModules metadata. Two independent image links match. Added source and licenses accompany the package.

The JNDI DNS factory honors the launcher's application-only router resolver `192.168.1.1`, with bounded initial timeout/retries. It does not modify system DNS/nanoDNS, certificates, HTTPS validation or Minecraft block/ownership checks. Native TCP, UDP, selector, hosting and multicast adapters remain unchanged. Explicit provider URLs with a server still take precedence. Vanilla's generic `dns:` provider URL is routed to the app resolver too; it must never invoke unavailable system resolver discovery.

### Saved login

`auth/platform_session.cpp` uses only public typed OpenOrbis SaveData APIs. Dedicated directory `ORBISACCOUNT1` belongs to the current PS4 user and this launcher title. It uses 96 SaveData blocks, short-lived mounts, checked mount paths, bounded files, full partial-write loops, fsync, atomic replacement and unmount. It never touches Minecraft save directories or another title's SaveData.

The first attempt checks a nonsecret write/unmount/remount/read round trip. On success, the Microsoft refresh credential is saved in that OS-managed encrypted save. Subsequent launcher starts attempt refresh, Xbox/XSTS, Minecraft authentication, entitlement and profile verification before displaying instances. Rotated refresh credentials are saved. A returning game capability can hydrate the saved refresh credential in the launcher without starting another browser flow.

The public file `/data/ps4java/launcher/v1/account-platform.ini` contains only a storage preference. No account token or decryption key is put beside it, in argv, environment, log receipts or the package. The short-lived Minecraft capability still crosses LoadExec via volatile kernel shared memory.

If SaveData cannot mount or pass the round-trip test, its numeric error stays visible on the QR screen. The launcher uses memory-only sign-in, or an already explicitly configured legacy password vault, rather than silently saving plaintext credentials. The existing vault is not automatically decrypted or migrated without its password.

Security limit: SaveData provides platform encryption at rest, not an isolated hardware keystore that resists a privileged attacker on this jailbroken console. Physical SaveData availability, encryption/container behavior and cold-start restore are **not yet verified**. No password-free persistence pass is claimed from host mocks.

Settings retains Remember Account and Sign Out. Disabling remembering removes saved credentials and stops later refresh rotation from resaving them. Sign Out targets only this app's credential file and legacy vault. Errors are retained rather than claiming deletion succeeded.

### Visible game errors

The joined-worker return now uses the same fresh-launcher path as the JVM exit hook. Nonzero return codes produce an error banner and release the active instance lock. A separate public error receipt stores only an exception class name. Guarded stack traces remain in per-run and per-instance logs. This does not catch arbitrary fatal native faults or guarantee recovery when VideoOut cannot open.

## Verification matrix

| Feature | 1.88 observation / root cause | Files | PC result | New physical PS4 result |
|---|---|---|---|---|
| Licensed Vanilla | Works; ownership marker and gameplay | Existing runtime retained | Archive/hash preservation passes | User confirmed 1.88; 1.89 pending |
| Saved account | Memory-only default; no automatic persistent credential | `auth/platform_session.*`, `PlatformSession.java`, `AccountSession.java`, `LauncherAccount.java`, native account settings | Actual adapter with host OS doubles passes remount, partial write, ENOSPC preserving old data, bounds, deletion and descriptor cleanup; codec/registration checks and auth refresh fixtures pass | Pending cold close/reopen and actual SaveData error/result |
| Outgoing server join | Missing JNDI API before TCP | `build_modules*.py`, `build.py` | Actual Minecraft resolver initializer, real Netty outbound/read/refusal and bounded DNS failure pass with restricted modules | Pending PC LAN direct IP and compatible public server |
| Fabric | Missing SQL API; restricted test also exposed compiler API | Same module files; existing genuine Knot path retained | Bare Fabric and upstream API/Lithium/FerriteCore/Controlify/YACL resolution, Mixin transformations and Controlify config pass under restricted modules | Pending bare Fabric title/world first, then individual authentic mods |
| Error return | Joined worker called shell exit | Generated `main.c` from `build.py`, `core/platform.cpp`, `auth/LauncherAccount.java` | Routing/source checks and native link pass | Pending physical worker failure/normal return |
| Native UI input | Existing DS4/USB adapters | Existing `input/`, core UI | Actual input model and firmware-reader fixtures pass | Prior launcher evidence; no new physical pass |
| Worlds, sound, GPU, LAN hosting, C1, 2 GiB | Working baseline | Unchanged native archives and instance directories | Preservation receipt binds exact archives and retained payloads | Regression check pending; no new performance claim |

Fixtures do not execute Minecraft Main or Controlify's real client initializer. Mod discovery is not modded gameplay. No Sodium/ImmediatelyFast/ModernFix/Entity Culling activation or custom controller replacement is introduced here.

## One-package acceptance sequence

1. Install only the new 1.89 package. Sign in if needed, then close/reopen the launcher to test automatic restore. Report the exact storage error if shown; never send credentials, tokens or device codes.
2. In Vanilla, connect to the PC's 1.20.1 LAN world using its actual IP and LAN port. Then test a compatible public server. Record whether failure is DNS, ping, connect, Minecraft login or play.
3. Use Fabric Safe Mode ON first: a genuinely empty user-mod folder, while all installed JARs remain untouched. If title/world works, test individual authentic mods through installed-mod enable/disable controls before combinations. Keep required dependencies with Controlify. No new PKG per mod is needed.
4. Save normally, Quit Game, verify return to launcher, and leave FTP enabled for separate-run collection. Keep any error/freeze visible.

No remote PS4 control or installation is performed. No original or progressed world is copied, reset or overwritten by this repair. All instance game directories remain `/data/ps4java/launcher/v1/instances/<id>/game/`; cache content remains shared, worlds and mods remain per instance.

Build scripts reject existing receipt outputs. Current candidate paths are explicit in source. Historical whole-runtime provenance is still partial; this remains a private development package, not a claim of complete public redistribution readiness.

Public API/source references: [OpenOrbis SaveData declarations](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/master/include/orbis/SaveData.h), [OpenJDK BSD source](https://github.com/battleblow/jdk17u/tree/bsd-port). Local binding receipts, not upstream HEAD, identify the actual consumed code.

## Validated package

Final native UUID: `27e6b59a-47c5-43e0-bfb4-949d93d3a221`.
Package receipt: `artifacts/native-launcher-package-1.89-v2.json`.
Local package: `H:/PS4-Java-Builds/native-launcher-package-1.89/run-20261023T101303109908Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`.
Size: 767,361,024 bytes; 1,425 extracted payload files verified byte for byte.
SHA256: `eff615ca1294ff6b87ef0997d3cacd89e191a3f0343bb460c836f02c5dd58b51`.
Native imports are checked against exactly the prior eleven modules plus `libSceSaveData`;
cryptographic package validation, SELF/TLS/lifecycle checks and extraction pass.
No proprietary game classes, Authlib or game asset objects are packaged.

FTP destination: `/data/pkg/OrbisCraft-Launcher-1.89.pkg`. Only
`artifacts/native-launcher-delivery-1.89-v1.json` confirms the completed full-file
readback. This document's package validation does not establish upload or installation.
The earlier local package receipt v1 is superseded and was never delivered.

FTP full-file readback completed: 767361024 bytes, SHA256 matches the package above. No installation or console control performed. Delivery receipt: `artifacts/native-launcher-delivery-1.89-v1.json`.
