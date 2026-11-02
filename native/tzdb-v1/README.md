# Source-built Java 17 timezone data

`build.py` builds `lib/tzdb.dat` from the pinned OpenJDK BSD source tree without copying the host JDK's timezone database. The component is runtime data; it does not rebuild a VM or modify a module image.

Run from the workspace root:

```powershell
python native/tzdb-v1/build.py
```

The default report is `artifacts/java-tzdb-build-v1.json`. The builder refuses to replace an existing report and creates a new timestamped output under `D:/PS4-Java-Builds/java-tzdb-build-v1`. For a subsequent audit, select a new report explicitly:

```powershell
python native/tzdb-v1/build.py --report D:/PS4-Java-Builds/java-tzdb-build-v1/new-audit.json
```

## Sources and build recipe

The source revision is `4393b4c31a406bdf46aea1c092c1828846a5b962` in `.deps/openjdk17-bsd`; its tzdata `VERSION` declares `2026b`. Every consumed source is verified against its Git blob, allowing checkout CRLF normalization. The source checkout is read only.

The builder follows `make/CopyInterimTZDB.gmk`: four `java.time.zone` source files are copied to the output tree with only their package declaration changed to `build.tools.tzdb`. Those files and the two original `build.tools.tzdb` sources are compiled with the host Java 17 compiler. It follows `make/modules/java.base/gendata/GendataTZDB.gmk` and supplies all eleven source files explicitly:

`africa antarctica asia australasia europe northamerica southamerica backward etcetera gmt jdk11_backward`

The compiler and database are built independently in `build-a` and `build-b`. Both compiler class trees and both database hashes must agree. The binary structure is checked through end of file, including every region/rule and alias index.

## Validation and limits

Separate host Java 17 processes run with a 32 MiB heap and isolated `java.home` fixtures. Each fixture contains the generated `lib/tzdb.dat` and a byte-identical copy of the existing **source-built** four-module `lib/modules`. The latter supports Java service resource discovery; the executing VM and timezone consumer classes are the host JDK's classes. No host timezone database or host classes are copied into the component.

The reference executes the real Java 17 `sun.util.calendar.ZoneInfoFile`, public `TimeZone`, and `ZoneRulesProvider`. It decodes all modern and legacy zone IDs, compares winter/summer offsets for every modern region, checks the embedded tzdata version, and verifies UTC and exact 2026 spring/autumn transitions for Europe/Rome and America/New_York. Separate absent-data fixtures verify both consumers reject the missing `tzdb.dat`. This validates data format and host behavior; it is not a PS4 execution result or a game compatibility claim.

The successful initial build contains 604 regions, 345 unique rules, and 251 aliases in 102,956 bytes. Its SHA-256 is `5906b44e25a8a730131d7ba1beb5d15af27043f6536f1a169ca8a5d8b8bed8f8`. The two complete present-data reference processes each pass 3,102 assertions.

## Outputs and notices

The report exposes `runtimeTzdb` and `independentBuildTzdb` file bindings (`path`, `bytes`, `sha256`), `sourceCommit`, `tzdataVersion`, `binarySummary`, host results, command logs, input hashes, legal-file bindings, and complete source snapshots.

`legal/` preserves the pinned OpenJDK `LICENSE`, `ASSEMBLY_EXCEPTION`, `ADDITIONAL_LICENSE_INFO`, and original timezone/compiler source preambles in `tzdb-source-notices.txt`. The complete original data/compiler inputs, with original copyright notices, are retained in `source-snapshot/`. Packaging should preserve the legal files and provenance; `gmt` and `jdk11_backward` include OpenJDK GPLv2 plus Classpath Exception headers alongside the upstream data's public-domain notices.
