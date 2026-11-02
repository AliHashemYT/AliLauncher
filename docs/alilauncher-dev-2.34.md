# AliLauncher Dev2.34 — remembered private login

AliLauncher — created and maintained by AliHashemYT.

This personal private development candidate fixes2.33's deliberate memory-only
login. The first2.34 sign-in still needs QR because2.33 saved no private refresh
credential. After successful authentication, a client-bound refresh credential
is saved inside the app/current-PS4-user **encrypted SaveData**, then restored and
refreshed on later cold starts. Ownership/profile checks remain required; a saved
grant is not treated as proof of current entitlement.

## Storage separation

The preserved encrypted app slot is `ORBISACCOUNT1`. The legacy
`/refresh-session` file is unchanged and is not read/migrated by the private
provider. New filenames are `/refresh-client-` followed by the selected public
client ID's32 lowercase hexadecimal digits. Each client has its own `.pending`
transaction file and `.health` probe file. No credential is written to the shared
`/data/ps4java` tree, packaged configuration or logs. Filenames contain public
registration IDs only, not account IDs or secrets.

Only strict nonzero GUIDs can select a client file. Native validation rejects
paths, separators and malformed values before mounting SaveData. Writes use
fsync, replacement rename and SaveData unmount. A failed mount/write is reported;
the current entitled session may continue in memory, with no plaintext fallback.
Sign Out deletes only the selected registration's refresh/pending files and
clears volatile state. An in-flight stale refresh cannot recreate a signed-out
client file in that process. Other client slots, the old account file and worlds
remain intact. Corrupt/mismatched credentials fail closed rather than silently
deleting another account. Explicit Microsoft `invalid_grant` clears only the
selected scoped credential and starts legitimate QR sign-in again.

PS4 SaveData provides OS-managed encryption at rest and app/user scoping. It is
**not a hardware keystore protected against privileged code, malicious mods or
administrators on a jailbroken console**. No password-free solution is claimed
to remove those platform limitations. A cold PS4 restart still needs physical
validation for this new per-client implementation.

## Authentication and preservation

This remains the creator-selected, non-distributable Prism private test. QR and
Microsoft consent must identify **Prism Launcher**; stop if the app differs.
AliLauncher's own registration remains the permanent configured solution while
Minecraft Services review is pending. Production registration policy is unchanged;
no third-party redistribution permission or approval is claimed. TLS validation,
Microsoft/Xbox/XSTS/Minecraft Services flow and Java ownership checks remain.

Native titlePSJV00004, keystone, instance/world/account paths and the proven2.31
Java17/C1/GPU/audio/network providers are preserved. The frontend, account storage
integration and all15 game-preflight hashes are rebuilt. Do not reset or move
worlds.2.31 and the physically working2.33 rollback PKGs remain available.

## Verification and console test

PC fixtures execute the real authorization/refresh logic with injected HTTP and
client stores: first sign-in, restart without device code, token rotation,
ownership recheck, wrong-client rejection,403 preservation, explicit revocation,
scoped sign-out and unavailable/full storage. Real native transaction code runs
against injected mount calls and regular PC files, including legacy/own-slot
preservation, invalid-path rejection, replacement writes and stale-write refusal.
These tests do not prove PS4 encryption, Orbis filesystem semantics or persistence.

Install the delivered2.34 package as an upgrade. Sign in once if QR appears;
verify Microsoft's app identity. Quit/reopen AliLauncher without Sign Out: it
should restore the account and reach instances without QR. Repeat after a normal
PS4 restart when convenient. Report any SaveData error or repeated QR. Briefly
launch an existing matching-version world, Save and Quit, then Quit Game to
check account continuity. No reset/new world is needed. Use Sign Out only if
explicitly testing it; it should require QR again for this provider only.

Physical2.34 persistence/gameplay is pending. This private incremental package
inherits recorded local providers; it is not a fresh-clone/public-alpha claim.

## Verified delivery

`/data/pkg/AliLauncher-Dev-2.34.pkg` — 976355328 bytes. Complete remote
readback matched SHA-256
`66d686f8fe6a8cadcfc6e6e88f7e92892e8bfe06ee03cfce876c67cd061324a7`.

Source `dc99e370a71d6a35478b93a60b05c3aec8b9434b` on `dev/private-2.34`; build
`alilauncher-dev234-f091180abd1046c8`. All3,594 extracted payload hashes and15 native
preflight inputs matched; account keystone and game paths were preserved.
PC session tests passed61 assertions, capsule parser rejected40 malformed
configurations, existing165 auth/41 failure assertions passed, and native
transactions/sign-out isolation tests passed with injected OS/storage providers.
Physical persistence, cold restart and2.34 gameplay remain pending.

[Sanitized candidate receipt](../release/dev234-candidate.json). Raw logs,
account data, generated PKGs and local build trees remain outside Git.
