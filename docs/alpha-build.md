# Reproducible alpha build work

AliLauncher — created and maintained by AliHashemYT.

**There is currently no complete clean-clone native release build command.**
The historical `native/launcher-v231/build_ali.py` and `package_ali.py` are frozen
provenance, not the release entry point. They require ignored prior receipts and
compiled archives. Do not copy a retained binary and call it a reproducible build.

## Portable preparation now implemented

Use Windows x86-64, Python3.12, Git, and certificate-validating curl. Tool inputs
include OpenOrbis0.5.4/LLVM18, llvm-mingw20250709, Temurin17.0.16+8,
CMake3.31.8 and Ninja1.13.1. Exact URLs/SHA-256 and component-license notes are in
`release/dependencies.lock.json`; old `native/ps4/dependencies.lock.json` contains
research defaults and does not describe the current C1/RADV engine completely.

```powershell
git clone --branch alpha/readiness https://github.com/AliHashemYT/AliLauncher.git
cd AliLauncher
python scripts/alpha-fetch.py --list
python scripts/alpha-fetch.py --only libffi --only mozilla-ca
python scripts/alpha-fetch.py --source lwjgl3
python scripts/build-alpha-trust.py --pem .deps/alpha-downloads/cacert-2026-10-20.pem --output build/alpha-inputs/runtime/lib/security/cacerts
```

The fetcher stores only public inputs, verifies existing caches too, rejects
bad checksums, and permits only HTTPS redirects. Failed partial files are
retained with an actionable error; they never become accepted dependencies.
It does not extract arbitrary archives or import account/game files. The source
fetch mode verifies the exact Git commit/tree and rejects dirty existing caches;
port-specific patches and
generated headers remain part of the missing complete runtime recipe.

Install pinned Windows/Python3.12 branding dependencies into an isolated venv
using `release/python-windows312.lock` and `pip --require-hashes`.
`scripts/build-branding-assets.py --output build/alpha-branding` reproduces the
original creator icon/covers/font without any private workstation image path.
Keep Barlow's OFL and project/upstream attribution. Icon.png is AliHashemYT's
supplied artwork; CurseForge assets are not used.

For the creator's own **development registration** (Minecraft Services approval
still unverified):

```powershell
python scripts/prepare-alpha-config.py --config config/account-alilauncher-development.ini --output build/alpha-account-defaults
```

That produces nonsecret package defaults identifying AliLauncher and records
`distributionAuthorized=false` until the separate review gates pass. It does not
sign in, enable a release, read installed accounts, or bypass ownership. Prism's
old private-test exception is disabled; permission has not been verified.
For a distributable alpha use a reviewed authorized registration and complete
the registration gate. Do not edit installed testers' credentials manually.

## Complete bridge and native frontend component builds

The full Java bridge no longer needs an inherited compiled JAR. Its source lock
binds tracked sources, four preserved generated integration sources, actual
legacy adapter source used for compile APIs, and pinned public Fabric/ASM/LWJGL/
DataFixerUpper/Guava APIs. No Minecraft client or assets are compile inputs.

```powershell
python native/alpha/build_bridge.py --fetch --output build/alpha-bridge
python native/alpha/verify.py --fetch --output build/alpha-source-check
python native/alpha/build_frontend.py --fetch --output build/alpha-frontend
```

`build_bridge.py --variant baseline` reproduces all177 class files of the
effective2.31 bridge byte-for-byte. It first compiles the original source set,
then the2.28 service hotfix sources: javac previously inlined the older User-Agent
constant into NetworkDiagnostics, so compiling every file against the new
constant would introduce an unintended difference. The alpha pass then compiles
the five explicit repair sources, producing179 classes. Compile-only legacy API
classes and dependency classes are not bundled into the bridge.

JAR timestamps/attributes are fixed, with stored entries for platform-independent
serialization. JAR bytes therefore differ from the old compressed archive even
when class bytes are identical. Repeated alpha builds produce identical JARs.
Do not ship the new JAR under the old native hash contract.

The native frontend builder compiles26 Orbis units into an archive using public
OpenOrbis/orbis-compat/JNI headers, records197 transitive compile inputs, checks
the64-bit JNI ABI/ELF target, and maps debug paths to canonical prefixes. Repeated
builds match byte-for-byte. It does not link the game engine/JVM/GPU providers.
Both component builds also passed in the separate checkout with freshly fetched
tools/dependencies and no historical receipts, producing the same hashes across
checkout paths; see `release/fresh-components-check.json`.
The archive must replace the corresponding old frontend units, never be appended
alongside duplicate definitions. Its DNS wrapper still requires the stated link
option and native per-user settings/recovery UI work before physical verification.

`scripts/alpha-input-contract.py` generates and verifies all15 immutable runtime
input hashes from actual staged files. It rejects missing/linked inputs and stale
headers. Regenerate and verify this table before compiling the game session and
again against the extracted final package, retaining the2.31 error92 fix.

## Source verification

```powershell
python native/alpha/verify.py --fetch --output build/alpha-source-check
python -m unittest discover -s tests -p auth_policy_tests.py
python -m unittest discover -s tests -p alpha_release_tests.py
```

`--jdk`, `--compiler`, `--toolchain` and `--cache` accept explicit paths. The
optional `--dependency-bridge` remains for a clearly labeled comparison/legacy
test override; the default builds the complete bridge from source. The test
produces actual new class files and Orbis objects. `freshCloneBuildProven` refers
to the whole native runtime and remains false, as does `pkgBuilt`.

## Remaining complete-build closure

1. Rebuild all31 static archive arguments and147 directly linked objects in the baseline audit
   with source/pins, target flags, generated headers and licenses. Remove old
   drive paths, receipt lookups and binary-only provider assumptions. Important
   providers include active C1 metadata VM, patched Java image/native libraries,
   LWJGL2/3, OpenAL AudioOut, orbis-compat, Mesa Gallium/Zink and RADV.
2. The bridge and frontend component source builds are now available above.
   Rebuild the Orbis Java module image, headless/zipfs patches and actual legacy
   runtime backends from pinned public dependencies. Preserve prior runtime
   fixes. Regenerate exact native hash contracts;
   never disable them to accept a changed bridge (the earlier error92 repair).
3. Link the DNS wrapper and package explicit first-run defaults. Complete the
   native per-user resolver/retry UI without changing firmware DNS settings.
4. Stage from an explicit allowlisted redistributable manifest rather than
   copying a previous package tree. No client/authlib/assets/OptiFine/worlds or
   account files. Review all49 mods and nested licenses/source obligations.
5. Preserve TITLE_ID/keystone upgrade compatibility only where reviewed. Use a
   supported empty-install test scenario without touching the creator's live
   saves/accounts. Validate SELF/TLS/lifecycle, GP4/SFO/icon, package cryptography,
   extraction hashes and preflight contract against the actual final bytes.
6. Rebuild in a clean clone, record compiler/tool/source manifest and package
   checksum, then run the real-console matrix. A second repeat build must
   distinguish intentional version/build-ID metadata from runtime byte changes.

No alpha PKG is built by these preparation scripts; release generation remains
blocked until that closure and authorization are established.
