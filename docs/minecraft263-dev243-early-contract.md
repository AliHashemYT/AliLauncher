# AliLauncher Dev 2.43: repair the confirmed early boot hash rejection

AliLauncher — created and maintained by AliHashemYT.

## Physical 2.42 result

The creator reports code 92. The read-only FTP capture identifies the installed
game build `alilauncher-minecraft263-v242-554356a93c9b457f`, run `j25-2997917197`.
The Java25 image check passes at 1.596544 seconds. The early boot-JAR hash check
returns 92 at 1.598588 seconds. The process deliberately returns 92 at
2.060085 seconds. No JVM was created, Java was not invoked, the watchdog did not
expire and zero presentation acknowledgments were recorded. This is a verified
pre-JVM contract rejection; it does not reproduce or resolve the 2.41 stall.

The packaged observer boot JAR is 14,844 bytes, SHA256
`1fdcf312f999823c58a6d0bd5558b28846953bb2c1355ec7794e18a3512354eb`.
Its full 61-row native input table correctly names these boot-JAR values. However, a
separate early check still expected the old 13,130-byte boot JAR and SHA256
`eb395c1d1d2530d6886d25afc11afbbf73817bf89f0fd20c40216d7136e3f76a`.
The prior package checks compared every row and payload, but missed that second
set of constants. The 2.42 summary records the stale digest, corroborating the
actual check that ran. Console logs remain outside Git.

The compiled host regression also exposes an additional source defect: changing
the diagnostic label using a global `0.21` to `0.22` replacement altered the
DataFixerUpper dependency path from `10.0.21` to nonexistent `10.0.22` in both
the generated native table and main classpath. The receipt still names the
correct dependency. This second defect was not reached in the physical run.

## Repair and regression checks

The early image and boot macros now reference their entries in `game_inputs`
directly. They no longer maintain independent hash/size values. Hash validation
remains enabled and the original bounded file-hash implementation is unchanged.
Both native executables are rebuilt/relinked for the new identity. The native
table and classpath are regenerated from the pinned receipt. Only the explicit
diagnostic JSON version field changes; dependency versions are never globally
replaced. The boot JAR, all 61 intended experimental input values and all 15
stable Java17 inputs are preserved.

A host executable compiles the actual generated header and production native
file-hash implementation. It reproduces the old early failure and the table's
one altered dependency path, then tests the corrected early checks and all 61
table entries on the same
payloads. A same-size corrupted boot copy must still fail. Finally the corrected
compiled early and table checks run on the fully extracted new PKG, rather than
only its manifest. These are PC checks, not physical PS4 acceptance.

The bounded native-call markers, CPU observations and four thread snapshots from
2.42 remain intact. No speculative driver/JVM rewrite, timer, skipped check,
world migration, account change or fabricated success is added. The original
2.41 stall still needs the console's instrumented startup evidence.

## Manual physical test after verified delivery

Install only `/data/pkg/AliLauncher-Dev-2.43.pkg` as an AliLauncher upgrade.
Play the existing Minecraft 26.3 Vanilla profile. Report whether code 92 is gone
and whether Mojang/title, another error or continued black appears. Allow three
minutes; if still black, leave it open with FTP enabled for prompt collection.
No world loading/reset or input exercise is required. Stable/rescue packages,
worlds, accounts and old-version instances remain preserved. This is a private
development build; the actual 26.3 title remains unverified.
