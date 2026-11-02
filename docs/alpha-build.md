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

For the creator-requested **local private test only**:

```powershell
python scripts/prepare-alpha-config.py --config config/account-prism-private-test.example.ini --private-test --output build/alpha-account-defaults
```

That produces nonsecret package defaults identifying Prism Launcher and records
`distributionAuthorized=false`. It does not sign in, grant rights to the
registration, enable a release, read installed accounts, or bypass ownership.
For a distributable alpha use a reviewed authorized registration and complete
the registration gate. Do not edit installed testers' credentials manually.

## Source verification (explicit retained dependency)

```powershell
python native/alpha/verify.py --dependency-bridge PATH_TO_RETAINED_ps4-real-minecraft-launch.jar --output build/alpha-source-check
python -m unittest discover -s tests -p auth_policy_tests.py
python -m unittest discover -s tests -p alpha_release_tests.py
```

`--jdk`, `--compiler` and `--toolchain` accept explicit paths. The bridge argument
is an openly declared **remaining build dependency**, not something a fresh
tester must obtain. The test produces actual new class files and Orbis objects
but uses unchanged classes from a retained build. Therefore `freshCloneBuildProven`
and `pkgBuilt` are false. Never send that bridge-only result as an alpha.

## Remaining complete-build closure

1. Rebuild all31 static archive arguments and56 objects in the baseline audit
   with source/pins, target flags, generated headers and licenses. Remove old
   drive paths, receipt lookups and binary-only provider assumptions. Important
   providers include active C1 metadata VM, patched Java image/native libraries,
   LWJGL2/3, OpenAL AudioOut, orbis-compat, Mesa Gallium/Zink and RADV.
2. Rebuild the full bridge, Orbis Java module image, headless/zipfs patches and
   legacy backends from pinned public dependencies. Apply alpha replacements
   and preserve all prior runtime fixes. Regenerate exact native hash contracts;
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
