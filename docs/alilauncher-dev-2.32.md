# AliLauncher Dev2.32

AliLauncher — created and maintained by AliHashemYT.

Private incremental test over the working2.31 native C1/Mesa/RADV/LWJGL/audio
engine. This is NOT an independently reproducible or distributable alpha.
Java25/26.3 is separate. Old worlds/profiles/custom icons and account-storage
paths are unchanged. No world migration/reset, new mod preset or CPU/GPU rewrite.

Changes: full source-built launch bridge; official-download cache recovery,
complete partial recovery and asset-integrity repair; own configurable Microsoft
registration defaults. Recompiled native frontend and all15 game-preflight
hashes bind the new bridge; integrity verification is not disabled.

The supplied AliLauncher client ID is
`00000000-0000-0000-0000-000000000000`. Personal-account/device-code configuration
is creator-reported. Minecraft Services AppID approval is NOT verified. The QR
must identify AliLauncher. A403 Invalid app registration is an authentication
approval failure, not proof of missing ownership or a networking problem.
Prism is disabled. A legacy Prism selection uses the packaged own registration
in memory; old configuration/account files are not erased or overwritten.
Refresh tokens are bound to their originating client ID. They are not reused
with the new registration; a new QR consent may be required. Existing encrypted
storage is replaced only following successful legitimate authentication.
No password/client secret is requested, no tokens logged, no demo fallback.

This upgrade uses the existing PSJV00004 title ID/keystone and the same
`/data/ps4java/launcher/v1` profile/account root. A full-hash-verified2.31 rollback
PKG is preserved separately before build; its remote package is not overwritten.
Do not remove the existing app or reset data. Install the upgrade manually.
If new registration approval blocks play, stop at the visible error and report it;
rollback2.31 remains available for the previously working development runtime.

Console test: open the launcher and report saved-session/QR/registration result.
If sign-in succeeds, use an existing matching-version test instance, check title,
brief gameplay/audio/controller, Save and Quit→Quit Game→launcher. Do not reset
worlds, switch game versions or sign out merely to exercise a failure.
Asset verification can add startup I/O; no startup/performance improvement claimed.
Physical results and official-download recovery remain unverified in this build.

The working developer-router DNS is deliberately retained for this private
console test. Public alpha networking/clean-install/provider/license gates remain
independent and incomplete. This build is not published on the public website.
