# AliLauncher 2.75

AliLauncher, created and maintained by AliHashemYT. A repair of 2.74.

## 26.x starts again

2.74 could not start 26.3, 26.4 or newer: Java stopped with `Class loader (instance of): 'app' tried to define prohibited package
name: java.util.prefs`. `java.base` holds a fixed list of the modules that belong to Java itself. 2.74 added seven modules to the
image but not to that list. The list is now made from the modules in the image. `native/mega275/image`

The PC check of 2.74 used the module list of the PC, so it could not see this. `build_image.py` now starts Java with the list
out of the image: the one of 2.74 fails there with the same message as on the PS4, and the new one starts.

## The launcher opens faster

Before the menu appeared the launcher read and hashed every file of Minecraft 1.20.1, with all 3575 sounds and language files: 39 of the
50 seconds in the PS4 log. A file that passed is now remembered with its size and time, and read again when one of them changes.
The first start of 2.75 still checks everything; later ones are quick. Installing, Repair and downloads read every byte as before.
`CheckedFiles.java`

## Crash reports

- A game that stops while Java is starting leaves no crash file. The launcher now finds that case and shows the report too.
- Crashes from an older AliLauncher are not announced after an update. Settings, "Report the last crash" still shows them.

## Speed on the PS4

One 1.20.1 session with each version (different play, so only an indication): 41.5 FPS on average with 2.73 at 1280x720 and 53.0 with 2.74
at 1920x1080. 26.4 has not run with the new graphics driver yet.

## Checks

On the PC: the module list as above, real 26.4 with Fabric, Sodium and Controlify on the list and classes of the new image (41
checks, `native/mega275-check`), the launcher screens and services (the suites of 2.74 and new ones), both 26.x programs pin
the new image, and the package checks of 2.74. Not yet run on a PS4: 2.75 itself.
