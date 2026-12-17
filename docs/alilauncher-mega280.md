# AliLauncher 2.80

AliLauncher, created and maintained by AliHashemYT.

## 26.4 closed while loading in 2.79

The first start of 26.4 with 2.79 on a PS4 ended after 17 seconds, while the mods were loading, and left no Java crash report. The new Java of
2.79 (with the optimizing compiler C2) is the part that changed there. Why it fails is not known. Its automatic way back was wrong too: it tried the new
compiler again after every good start, so every other start could have failed.

- 26.3 and newer use the Java, the start options and the memory settings of 2.78 again. 2.78 ran 26.4 with Iris and shaders for 13 minutes on a PS4 and
  closed normally. Nothing of the new Java is in this version.
- 26.x stays at 1920x1080 (1600x900 with shaders on). 2.79 never got as far as a picture there, so there is a way back: when a start ends before 900 pictures,
  the next one uses 1280x720 (`screen-state.ini` next to the game logs). A size in `/data/ps4java/alilauncher-screen.ini` always wins.

## Kept from 2.79

1080p for Java 17 games, the start of packs that name another Fabric Loader, Iris with BSL, and the removed log line for every picture. 2.79 ran Fabulously
Optimized (1.20.1) in 1920x1080 on a PS4, and it closed normally.

## Checks

On the PC: the launcher suites, the rules of the way back, the memory test for all four programs, and a comparison of the linked parts of both 26.x programs
with 2.78: only start, window and picture log differ. Not yet run on a PS4: 2.80 itself, above all 26.x in 1920x1080.
