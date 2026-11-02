# OrbisCraft Launcher 1.91: startup recovery candidate

This repairs the startup regression reported on physical PS4 for 1.90. It is
not a claim that saved login, outgoing Minecraft joins or Fabric gameplay have
passed on the console. Preserve 1.88, the standalone rescue app and all saves.

## Physical evidence first

`artifacts/native-launcher-1.90-outcome-v1.json` binds the package, both collected
runs and the supplemental frontend collection. Console: base PS4, FW 11.00,
FTP 192.168.1.18:2121. No controller/console UI automation was performed.

Runs `1792752062230008` and `1792752082851842` both accepted the expanded
37,080,716-byte image and entered `JNI_CreateJavaVM`. Both reached VM milestone
158, the call to `System.initPhase2` (module-system boot), and never reached
milestone 160 or returned from JVM creation. Their final allocator trace is 1009.
Neither account startup nor SaveData was reached. No per-run HotSpot fatal report
was saved. No controlled exit or expired watchdog is established by these logs.

The exact fault instruction/signal is **unknown**. The supported diagnosis is an
initialization regression with the expanded boot image, before authentication.
The complete old/new native primitives disassembly differs only at the six image
size immediates; the rest of the instructions and relocations match. Do not blame
Microsoft, SaveData or C1 method generation without additional evidence.

The game-only fault handler was installed after the frontend branch in `main.c`,
so it did not cover these failures. 1.91 installs the existing checked native
handler before starting the frontend JVM. A fault record's `mainAddress` is the
**serviceThread anchor** for this path, as recorded in the bootstrap log; use that
symbol and the exact ELF/link map when resolving addresses.

## Implementation

- Restore the **exact** boot image and VM archive from working 1.88. The image is
  35,736,145 bytes, SHA256
  `e71deae2b5836c5d093f0f441493934a800d6858dc03e13ebd444b60652d4fde`.
  The existing compiled guard and outer SHA/size check agree again.
- Keep added source-built `java.transaction.xa`, `java.sql`, `java.security.sasl`,
  `java.naming`, `jdk.naming.dns` and `java.compiler` in separate deterministic
  modular JARs at `/app0/runtime/launcher-modules/`. Do not regenerate the boot
  image. The `java.sql.Time` Fabric and JNDI resolver repairs are retained.
- Extend only the generated **platform-loader module-name set**, through the
  existing java.base patch directory. Existing bootstrap assignments stay intact.
  Otherwise the small Orbis image's loader map would assign added modules to the
  application loader, which correctly rejects `java.*` packages. No module access,
  prohibited-package or boot-layer check is disabled.
- Check every added JAR and the loader policy class by size and SHA256 before
  JVM creation. Preserve native JNI registrations and their corrected counts.
- Fix the collector whitelist so actual 1.90/1.91 frontend handoff/auth-stage logs
  are included. Exclude credential/vault/configuration payloads and pending token
  locators. Each runtime session stays separate.

No C1, graphics, audio, world-generation, heap-policy or gameplay-control rewrite.
2 GiB remains per-instance where configured. Existing instances/worlds, rescue
PSJV00003 and system nanoDNS settings are not modified by delivery.

## Validation and limits

| Area | PC result | Physical PS4 result for 1.91 |
|---|---|---|
| Boot image/archive preservation | Exact working 1.88 bytes and original archive paths | Pending |
| Separate Java modules | Source class bytes retained; interpreter and host C1 execute all six from file locations, not stock host modules | Pending |
| Minecraft resolver/Netty | Actual vanilla resolver initialization, TCP exchange/refusal, bounded DNS failure pass with the external modules | Pending; no server-join claim |
| Authentication | Protocol, expiry, guards, vault/session fixtures pass | QR/sign-in startup pending |
| SaveData | Actual adapter with host OS/API doubles passes | Availability, encryption and refresh persistence pending |
| JNI bindings | Actual compiled Java signatures match native tables/counts | Pending |
| Fabric | Genuine upstream mod discovery/Knot/Mixin and empty-mod Safe Mode pass on PC | No title/world/controller claim |
| Input | Host behavior plus Orbis adapter compilation pass | No new physical claim |
| PKG | Strict link, ELF/SELF/TLS/import checks, crypto and extraction byte checks required before delivery | Manual install required |

The module execution reference creates a **host-only** Java image lacking the six
added APIs, removes its desktop sibling-module hash attribute, and applies the
actual Orbis loader-name policy. It omits desktop AWT modules with no Orbis
counterpart. All six tested module locations must be file JARs. This fixture is
never packaged, does not execute Orbis native code and does not prove PS4 boot.
The Orbis base descriptor has no such desktop hash attribute; its bytes stay
unchanged. Full desktop Fabric reference remains separately scoped to discovery
and transforms, not executing Minecraft Main or mod gameplay initializers.

## Reproduction and evidence

Use `native/launcher-v191/` from the Windows workspace. No Sony SDK required by
these new changes. Historical whole-runtime provenance remains partial, so this
is not advertised as a clean public build of every inherited dependency.

1. `python native/launcher-v191/build_modulepath.py v2`
2. `python native/launcher-v191/verify_modulepath.py`
3. `python native/launcher-v191/build.py v2`
4. `verify_boot_integration.py`, `verify_auth_bindings.py`, `verify_final.py`,
   `verify_preservation.py`, `fabric/combined_reference.py`, `auth/verify_shared.py`,
   `auth/verify_platform.py`, `input/verify.py`
5. `package.py`, then `deliver.py`, then `finalize.py`.

Scripts reject overwriting receipts. `v1` native/module-policy candidates were
local only and are superseded by `native-launcher-build-1.91-v2.json` and
`launcher-modulepath-1.91-v2.json`. Copied legacy image-contract builder/verifier
scripts are not part of the 1.91 recipe; do not run them.

Final package: `/data/pkg/OrbisCraft-Launcher-1.91.pkg`, title **OrbisCraft Launcher**,
PSJV00004. The package/delivery receipts hold the exact local path, hash and full
FTP readback result. No proprietary Minecraft client, Authlib or game assets are
distributed in this package. Official downloads remain ownership-gated and TLS
validation remains enabled. No custom substitute controller mod is added.

First physical test: install only 1.91 and check QR/returning-session startup.
No world reset or gameplay exercise is needed. Report the exact visible stage or
error and keep FTP available. Saved-login and game tests follow only after this
gate succeeds. Never send passwords, refresh/access tokens or device codes.
