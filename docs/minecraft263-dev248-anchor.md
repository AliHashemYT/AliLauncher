# AliLauncher Dev 2.48 — use the existing path anchor

AliLauncher — created and maintained by AliHashemYT. Private native Orbis
development for base PS4 firmware 11.00; Minecraft 26.3's title is unverified.

## Confirmed 2.47 result

After the earlier version mismatch, run `j25-3027119508` genuinely identifies
`alilauncher-minecraft263-v247-3622f7c9c6a44bf6`, native version 0.27. Both early
hash checks and the full input-check loop complete before the new startup-path
helper returns 78 at 7.491760 seconds. The worker joins and the process records
exit 78 at 8.100466 seconds. The JVM was never created; Java, VM and native-fault
logs are empty. This is a controlled native rejection, not a game crash.

The 2.47 helper incorrectly requires an OS working directory. The bound
OpenOrbis `getcwd` implementation always returns null/ENOSYS (78) for a valid
buffer, as confirmed in the actual linked ELF. The aggregate console stage does
not distinguish whether `chdir` or `getcwd` returned first; either way the new
prerequisite cannot pass when `getcwd` is required. Earlier project metadata
code already documents this platform limitation. The previous PC test used
Windows directory semantics and therefore missed this target restriction.

See [physical evidence](evidence/minecraft263-dev247-result.json). The former
Java exception during discovery is still unresolved because this regression
stopped execution before its new reporter could run.

## Repair

The replacement keeps absolute, no-follow checks of the selected 26.3 instance
and its `game/logs` directory. It calls the already-linked public
`orbis_set_anchor_root` adapter before the first relative I/O, then verifies
that the actual `orbis::anchorPath("logs/latest.log")` resolves inside that
instance. A late setter pointing at another anchor fails with EBUSY rather
than silently using a different instance's directory. Stage-specific codes
are recorded without logging paths or account data.

This is application-relative path anchoring, not an implementation or fake
success result for OS `getcwd`/`chdir`. The new startup object must not import
either function or raw `lstat`; its imports must call the real linked anchor
functions and the established no-follow helper. Java's explicitly configured
`user.dir` remains the same selected instance directory.

The existing orbis-compat library is not rebuilt or changed. Its upstream MIT
copyright and license are retained. The Java25 image, boot JAR, all 61 input
files, JNI registry, network closure, 23 graphics boundaries and bounded Java
exception reporter remain unchanged. Both affected native identity objects and
the frontend are rebuilt/relinked for the new build IDs. The 15 stable Java17
inputs and saved-account keystone must match the extracted package.

## PC evidence and limits

The regression reference compiles the actual upstream setter/anchor body and
the production replacement helper. Controlled unavailable-directory functions
reproduce both the old `chdir` failure and the subsequent `getcwd` failure.
The replacement makes neither call. The reference writes a real host log
through the resolved path and verifies its save canary, absolute paths,
symlink/unknown-entry rejection and immutable late-anchor rejection. Platform
and typed-directory-entry boundaries are supplied explicitly for this host test.

The native check additionally verifies real ELF anchor symbols and the new
object's imports. This does not prove the anchor is accepted early enough on
PS4; its actual selection is checked and logged on the next console run.
Previously passing Java exception-redaction and public HTTPS checks are retained
as PC evidence, not relabeled as PS4 passes.

## Physical test

After complete FTP readback verification, close the old app manually, install
only Dev 2.48 and Play the existing isolated Minecraft 26.3 Vanilla profile.
Report Mojang/title, the exact error code, PS4 error, or black after three
minutes. Leave a failure open with FTP enabled. If the title appears, Quit Game
normally. No world loading, reset, sign-out or old-version retest is needed.

This fixes the confirmed unsupported startup prerequisite. It does not yet
establish PS4 networking, the underlying discovery exception, title rendering,
controls, audio or actual Minecraft 26.3 gameplay.
