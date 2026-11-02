# Private PS4 development and public-alpha readiness

AliLauncher — created and maintained by AliHashemYT.

The creator explicitly resumed incremental FTP-delivered development builds.
Public-alpha gates must not block private console feature validation. Neither
track grants permission to publish a binary or mark untested results as passed.

Private Dev2.32 uses the frozen2.31 build/package and audited local providers.
The JVM/GPU/audio/LWJGL providers are inherited and hash-checked; the frontend,
own-registration defaults and immutable game preflight are rebuilt and linked.
The repaired Java bridge is source-built. All15 input hashes are checked against
the actual stage and extracted package. SELF/TLS/lifecycle, title, keystone,
cryptography and every extracted payload are verified before FTP transfer.

It is an upgrade under PSJV00004. The exact2.31 rollback PKG is copied and fully
hash-verified locally before build; the existing remote rollback is also fully
read back/hash-verified. It is never deleted or overwritten. World/profile/icon,
account SaveData/prefs and game-directory paths are unchanged. No console app is
installed/launched remotely. Never reset, automatically migrate or downgrade saves.

The unique final Dev2.32 remote filename is `AliLauncher-Dev-2.32.pkg`. Upload to
an exclusive temporary name, rename without replacing an existing final file,
then read back the COMPLETE final PKG and verify size/SHA-256. The immutable local
delivery receipt records native and packaging source commits/build ID, exact
PKG binding/path, transfer/readback results and limitations. A failure is reported
as failure; do not treat a partial upload as delivered.

Only after verified delivery ask the creator to install manually. A physical
result remains unverified until their report and correlated console logs are
collected. Retrieve only relevant project logs, preserving separate runs by
frontend build ID/run ID and timestamps. Some unchanged engine logging still
uses historical2.27 labels; correlate with new frontend lifecycle and package
identity, not the old label alone. Never read account vaults/SaveData/tokens.

Current own client:00000000-0000-0000-0000-000000000000. Device-code setup is
creator-reported; Minecraft Services approval is unverified. Old registration
tokens are not reused under this ID; unsuccessful new authentication does not
overwrite or erase mismatched saved credentials. Prism is disabled. Preserve
certificate/hostname validation, entitlement checks, sanitization and distinct
403 registration failures. No silent demo fallback or authorization spoofing.

Public alpha still requires full clean-clone provider builds, corresponding-source
and license review, registration approval, fresh-console/upgrade acceptance and
reviewed release artifacts. Keep Java25/26.3 on its separate experimental branch.
Private PKGs and raw build/delivery receipts remain outside Git and off the public
website. Sanitized candidate evidence is versioned in `release/dev232-candidate.json`.
