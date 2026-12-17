# AliLauncher 2.77

AliLauncher, created and maintained by AliHashemYT.

## Shader crash in 26.4

Iris with Complementary Reimagined closed the game while it compiled shaders. Two faults were found:

- **Memory.** A large request of the graphics driver's compiler failed, and the compiler does not check for that. When large requests are
  made to fail on the PC, the same step fails at the same address as in the PS4's crash report. The PS4's log did not record how much
  memory was left, so the shortage itself is concluded, not measured.
  Native memory came in blocks of 128 MiB only, so what was left below that size was lost. Now smaller blocks are tried, down to 2 MiB,
  and a request waits up to 3 seconds for memory that another thread gives back. If there is really none left, it still fails.
  `/data/ps4java/port25/native-memory.log` now records the numbers.
- **A missing Java library.** The shadow code of Iris needs `jdk.management`. It is there now.

`native/mega277/memory`, `native/mega277/shader`

## Speed in 26.4

- Java sees 6 processors again instead of 4, so Sodium builds chunks on two threads instead of one. 2.66 had lowered this after
  "unable to create native thread"; the cause, thread pools without a limit, was fixed in 2.67.
- The Java heap has its full size from the start, and more of it is for new objects. It was reserved anyway.
- Java's compiler joins more small methods together.

How much this gives on the PS4 has not been measured. The largest step left is Java's second compiler for 26.x, which the Java 17 games
have already: `docs/java25-c2-study.md`.

## More Java libraries

| Games | New |
| --- | --- |
| 26.3, 26.4 and newer | `java.instrument`, `java.xml.crypto`, `jdk.management`, `javax.sound`, `java.awt.Desktop` |
| Java 17 games | `java.beans` as a whole, `BufferedImage`, `java.util.prefs`, `java.awt.datatransfer`, `javax.sound`, `java.lang.instrument`, `com.sun.management`, `com.sun.net.httpserver` |

- `javax.sound` reports no devices: mods that ask for a microphone get "none" instead of a crash. `Desktop` reports that it is not supported.
- 1.8.9 keeps the desktop classes it had.
- Still missing: `jdk.jfr`, `jdk.net`, and reading picture files with `ImageIO` in the Java 17 games.

`native/mega277/image`, `native/mega277/java17`

## Horizon

Horizon, the Minecraft version written in Rust, is **not** in this version. It needs a Rust compiler target for the PS4 and its own window,
sound and graphics layers there; none of that exists yet. The steps are in `docs/roadmap-all-versions-horizon.md`.

## Checks

On the PC:
- the memory code against a made-up PS4 with 300 MiB: every piece used, waiting, a clean failure, four threads at once
- 238 shaders of the pack through the PS4's shader compiler
- 26.4 with Iris and Complementary Reimagined in a world, with the new Java classes
- the new libraries of both Java versions, those of Java 17 with the modules and folders of the PS4
- the launcher suites of 2.76

Not yet run on a PS4: 2.77 itself.
