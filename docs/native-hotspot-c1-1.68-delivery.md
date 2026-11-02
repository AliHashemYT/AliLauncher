# Native signal-code correction and unchanged expanded C1 suite: 1.68

1.67's run 1825369 passed the post-warmup integer cases and the long/float/double
phase, then failed at the compiled `19 / 0` instruction. Its fatal report records
SIGFPE with raw native `si_code=2`. The shared SDK header assigns Linux integer
FPE values (INTDIV=1, INTOVF=2), whereas the native BSD ordering and console
evidence use INTDIV=2 and INTOVF=1. This distinction is recorded in
`artifacts/hotspot-c1-orbis-fpe-v9.json` with exact source/object provenance.
Do not interpret the old fatal report's symbolic FPE_INTOVF label as a confirmed
CPU arithmetic-overflow condition; the instruction and operands show division
by zero.

The next package uses the unchanged final-v8 Java/JNI validation suite. Its seven
phases still require real installed/in-use C1 methods, warmed edge cases,
exceptions, objects, actual generation/GC counters, Java-only compiled worker
loops, TLS identity and same-VM matched interpreted/C1 timings. The code-cache,
heap, GC policy, compiler options and three-minute deadline remain unchanged.
The targeted native signal correction is the only VM behavior change. Firmware,
accounts, system DNS, HTTPS validation, Minecraft files and saves are unchanged.

## Build and package evidence

The strictly linked build is `c1-standalone-build-1.68-v1.json`, ID
`165da5a4-0415-4061-8f22-849ac3717243`. It consumes
`artifacts/hotspot-c1-orbis-fpe-v9.json` and the exact
`artifacts/hotspot-c1-validation-v8.json` JAR/native objects. It does not edit any
earlier artifact or dependency.

`prepare_package.py` writes new package/runtime/upload scripts without executing
them. `package-with-runtime.py` uses OpenOrbis/.NET, validates ELF/SELF/TLS and
package cryptography, extracts and compares every payload. The new native fix
sources and receipt are included alongside consumed policy/output sources.

The package validated 564 extracted payloads. Its SHA256 is
`85db738b619dbf6dd6d93b255831e4e1b291e5374f7e4814542b089d35ae708c`.
Final build/package/delivery identities and hashes are authoritative in the
new `c1-standalone-*-1.68-v1.json` receipts. Delivery is verified only after the
full FTP readback matches this hash; this document does not claim a hardware
pass. Historical whole-binary source-provenance qualifications remain; private
development only.

## Manual test after verified delivery

Manually install `/data/pkg/PS4-Java-C1-Test-1.68.pkg` and launch **PS4 Java C1
Test** once. Let it finish for up to three minutes. No Minecraft loading,
keyboard or mouse exercise is needed. Report returned home, crash or black
beyond three minutes, and keep FTP enabled at `192.168.1.18:2121`.

After the user's result, run `python native/c1-session-v168/collect.py`. The
receiver reuses the final-v8 strict rules with only version/path identity updated
to 1.68. Offline fixtures verify the new identity and reject the old identity,
missing/contradictory phases, malformed statuses, masked young-GC evidence and
TLS errors. They do not fabricate a console result or open FTP.

Preserve raw partial output and the first real blocker if another phase fails.
Return home alone is not success. World gameplay, full-game C1 compatibility and
Minecraft performance remain unverified; do not infer them from a microbenchmark.
The original Zero game runtime and prior working menu/GPU/input fixes remain
preserved.
