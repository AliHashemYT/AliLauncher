# AliLauncher Dev 2.47 — startup paths and preserved Java failures

AliLauncher — created and maintained by AliHashemYT. Private native Orbis
development, base PS4 firmware 11.00. Minecraft 26.3's title remains unverified.

## What actually happened in 2.46

The console run `j25-3037248122` identifies
`alilauncher-minecraft263-v246-998886fef2784bc7`, native version 0.26. Its early
image and boot-JAR hashes pass. Registry registration returns zero at 7.347734
seconds, and JNI_CreateJavaVM returns zero at 9.525542 seconds. The former
registry rejection is physically resolved for this run.

At 12.676559 seconds, the direct public-discovery call has a pending Java
exception. The native `checkException` clears it without describing it and
returns Orbis EPROTO (92). Minecraft's main entry has not run. DestroyJavaVM
returns zero, the network pool is released and the worker joins. Process exit
92 is recorded at 13.105181 seconds, with no presented frames. This code 92
does not identify a file-hash failure.

The exact fatal throwable is absent from the preserved output. Earlier Java
records show Log4j failing to open relative `logs/latest.log`; that error is
observed, but is not established as the fatal throwable. The discovery check
initializes logging before the native working directory is explicitly set for
the selected instance. One signal-11 observation also exists during VM startup; the VM
subsequently starts and destroys normally. That record alone does not establish
a fatal native crash. See [sanitized evidence](evidence/minecraft263-dev246-result.json).

## Changes

The new startup helper runs after the existing isolated 26.3 transaction and
input checks, before VM creation. It uses the established no-follow directory
helper, creates or verifies only the selected instance's `game/logs` directory,
sets the native working directory to that instance's game directory and checks
the actual result. It fails on a symlink, unknown entry type, wrong file type
or real I/O error. It never moves or writes worlds or account storage.

The JNI exception boundary retains the original pending throwable, clears the
JNI exception state and passes the throwable to a preloaded metadata reporter.
The original EPROTO failure result is preserved. Reports contain bounded cause
types and class/method/line/native stack metadata, without general exception
messages, file names, account data or launch arguments. Strictly shaped JDK or
LWJGL missing-native method signatures are permitted so an unresolved JNI method
can be identified. A failure of the reporter is itself recorded safely.

The public-discovery check now records real DNS lookup, default JSSE context
initialization and client initialization separately from the HTTP call. It
logs address counts, never returned addresses, and reports fatal Errors before
rethrowing them. Ordinary network
exceptions retain the prior defer behavior and upstream Authlib fallback;
neither game readiness nor authentication results are fabricated. TLS trust,
hostname verification and legitimate ownership checks remain enabled.

The 2.46 callable registry, genuine network implementation, Java25 image, native
renderer, 23 graphics boundaries, account handoff and game arguments remain
unchanged. Only two original Java classes are added to the boot JAR; all previous
entries remain byte-identical. Both native identity objects and the complete
61-row preflight contract are regenerated for the new boot JAR. The 15 stable
Java17 input hashes must match the extracted package.

## PC checks and physical limits

A genuine host JVM loads a native DLL compiled from the production exception
boundary. It throws real pending JNI exceptions, including an initializer Error
with an unresolved-native cause, and checks the preserved failure behavior,
bounded reporting and omission of synthetic private messages/paths. Thirteen
checks pass. A second reference runs the actual startup-path helper and existing
no-follow implementation with typed directory-entry fixtures; sixteen checks
cover relative log creation, existing directories, rejected links/unknown types
and a preserved save canary. Directory and log I/O are real host operations.

The actual new public-discovery class successfully obtains online metadata over
HTTPS on the PC with default certificate validation. No account/token is used.
These checks do not prove PS4 DNS, TCP, TLS, or the exact 2.46 fatal exception.

## Physical test

Install only the fully FTP-readback-verified Dev 2.47 package as an upgrade.
Play the existing isolated Minecraft 26.3 Vanilla instance. Report Mojang/title,
exact launcher code, PS4 error or black after three minutes. Leave a stalled
application open with FTP enabled. No world load, reset or previous-version
retest is needed. If the title appears, Quit Game normally.

This candidate fixes the confirmed working-directory/log-path defect and the
lost-exception evidence. It is not a claim that the remaining fatal startup
exception or the earlier Authlib readiness stall has been fixed.
