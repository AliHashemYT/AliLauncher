# AliLauncher Dev 2.46 — callable registry repair

AliLauncher — created and maintained by AliHashemYT. Private native Orbis
development for base PS4 firmware 11.00; not a public alpha or a verified
Minecraft 26.3 release.

## Physical 2.45 failure

The matching native run `j25-3097672521` identifies build
`alilauncher-minecraft263-v245-db60d0c9b6c44d1b`, native version 0.25. It
initializes SceNet successfully, creates pool 3000 and configures application
DNS. At 7.664654 seconds, `register-java25-JNI` returns 22. The pool is released,
the worker joins and the process records exit 22 at 8.075222 seconds. Its
summary explicitly records `vmCreated=false`, `javaInvoked=false` and no timeout.
There are zero presentations and empty Java, VM and native-fault logs.

This is a controlled pre-JVM validation failure. It is not evidence of a TLS,
ownership, graphics or Java exception. No DNS lookup or HTTPS request executed.
Collection receipts and selected sanitized evidence are recorded in
[the result](evidence/minecraft263-dev245-result.json). Raw console logs remain
outside Git.

The generated 2.45 registry incorrectly included `JNI_OnLoad_dynamic_net`, a
internal initializer body for static builds emitted by upstream OpenJDK's JNI macro. The
unchanged production validator deliberately permits exact real initializers
and Java JNI exports; it rejects that helper with EINVAL/22 before publishing
the table. The genuine `JNI_OnLoad_net` must remain registered.

## Focused change and PC evidence

`native/minecraft-263/game246/components.py` derives the callable inventory from
the frozen 2.45 archive, excluding exactly that internal helper. `build.py` rebuilds
the 2,685-entry table and the affected native identity objects and relinks both
executables. Application DNS, the Java25 image, boot JAR, classpath, renderer,
account integration and game arguments remain unchanged. All 2,622 entries from 2.44 remain available; all 64 callable
network exports point to their actual implementations. The production validator
and its allowlist are not weakened.

The host test compiles the exact, SHA-bound production registry source as a
separate translation unit. Controlled callable addresses are injected for this
test and never invoked: it tests validation and lookup, not Java or networking.
It reproduces the complete 2.45 rejection, then runs fresh processes for the
old accepted 2.44 table (5,267 checks) and corrected table (5,393 checks). It
checks every lookup, duplicate/order/null/size/unknown-initializer rejection,
immutable publication and internal-helper absence. These are PC results only.

The related initializer audit also found that the 2.45 adapter calls OpenJDK's
static wrapper, which always returns JNI 1.8, then incorrectly requires JNI 1.2.
This would reject even successful network initialization. The corrected adapter
calls the real `JNI_OnLoad_dynamic_net` body, validates its actual JNI 1.2 result
and pending exceptions, then reports JNI 1.8 to the static VM. The internal
helper remains linked and used; only its public registry entry is omitted.

A separate PC reference compiles and executes the exact upstream initializer
body and macro with controlled JNI/platform boundaries. It reproduces the old
adapter's rejection and checks successful initialization, IPv4 policy, platform
failure, missing JNI environment and pending exceptions. This proves the adapter
logic, not PS4 sockets. Only `net_util.o` is rebuilt in the network closure;
the other ten network objects remain hash-identical. Upstream implementation
bodies and notices are preserved.

The native/package checks additionally inspect the actual ELF name/function
pairs and execute the production early file-hash contract against every one
of the 61 inputs in the extracted package. The 15 stable Java17 inputs and
SaveData keystone must also match. Corresponding upstream notices and original
integration sources accompany the private package; proprietary Minecraft game
content remains outside the package and Git.

## Next physical acceptance

After complete FTP upload/readback verification, install only Dev 2.46 as an
AliLauncher upgrade. Play the existing isolated Minecraft 26.3 Vanilla profile.
No world load, reset or older-version retest is needed. Report Mojang/title,
exact error, PS4 error screen or black after three minutes. Leave a stalled
application open with FTP enabled for build-matched evidence collection.

Passing this registry check does not establish PS4 DNS/TCP/TLS success or the
Minecraft title. All remain pending until actual console evidence is collected.
Existing 1.8.9/1.20.1 worlds, settings, accounts and rescue packages are preserved.
