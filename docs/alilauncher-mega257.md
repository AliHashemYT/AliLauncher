# AliLauncher Mega Dev 2.57

AliLauncher — created and maintained by AliHashemYT.

## Why 2.57 exists

2.56 was delivered but has no physical result yet. Instead of waiting for the next
crash, 2.57 adds a predictive check and fixes the one blocking gap it found, so a
single PS4 test covers both.

## Predicted failure fixed

Minecraft 26.3's sound engine builds `javax.sound.sampled.AudioFormat` for every
sound it opens (`JOrbisAudioStream`), and reads it in `SoundBuffer`, `Channel` and
`OpenAlUtil`. The Java 17 runtime received this class in build 1.41. The Java 25
image never did. Title music or the first button click would raise
`NoClassDefFoundError: javax/sound/sampled/AudioFormat`.

2.57 compiles `AudioFormat` and `AudioFormat.Encoding` from the pinned OpenJDK 25
source into the existing `java.desktop` subset. The class reads only the compile-time
constant `AudioSystem.NOT_SPECIFIED` (-1), which javac inlines. A one-constant stub
is used at compile time and is not packaged. The build disassembles both classes to
confirm that no instruction refers to `AudioSystem`. No native audio code is added.

New image SHA-256: `9d51f38e9ae1eceadef5e5ccab9ebdcdb722b295b9ec1d33f56d46b8af2bac83`. The image adds only these two classes. Every class
2.56 shipped in `java.desktop` is byte-identical.

## Host checks (PC, not PS4)

- `SoundFormatTest`: Minecraft's own `OpenAlUtil.audioFormatToOpenAl` maps the
  source-built formats to mono16, stereo16 and mono8.
- `MenuTextTest` from 2.56 still passes.
- `verify_menu_deps.py` is now a whole-game gate. Every JDK class named in any
  `client.jar` constant pool must be in the image. Tolerated exceptions, each
  for a stated reason:
  - the dedicated-server Swing console, which the client never constructs;
  - JSR-305 annotations, which the VM ignores when absent;
  - `net/minecraft/util/profiling/jfr`, which `JvmProfiler` selects only when
    `jdk.jfr` exists. The gate asserts the module is absent.
  
  Client-route library packages (ICU text, Authlib, Netty channels, Log4j
  config/layout) are gated the same way. Other library references are recorded
  but not gated: JNA Windows/macOS code, Log4j mail/JMS and annotation processors,
  MSAL browser login, OSHI window drivers, and Netty's guarded JFR probes.

## Unchanged from 2.56

The C2 executable (`game-c2.bin`) and the frontend are carried over byte for byte.
The 2.56 C2 `stat` fix and the 26.3 menu-text classes are included.

## Physical test

Same as 2.56. Start Minecraft 26.3 Vanilla, continue through accessibility to the
title, listen for title music, click a button, then quit normally. Then start
Vanilla 1.20.1 - C2 Parallel GC and report its furthest screen. Leave any freeze or
PS4 error visible with FTP enabled. Rollback: /data/pkg/AliLauncher-Mega-Dev-2.56.pkg.
