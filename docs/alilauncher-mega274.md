# AliLauncher 2.74

AliLauncher, created and maintained by AliHashemYT.

## Faster graphics driver (all games)

The command lists of the graphics driver live in write-combined memory, which the processor reads very slowly. The driver read
them back packet by packet before each submission: 3 to 9 ms of every frame in the 26.4 logs, up to 33 ms. It now takes one
streaming copy (MOVNTDQA) into ordinary memory first. The Vulkan games (26.x) and the Java 17 games each keep their own driver
version; only this copy is new. `native/mega274/driver`

26.x also no longer drops to 30 FPS after a minute without input (`inactivityFpsLimit` "afk" becomes "minimized").

## More of Java 25

`native/mega274/image` adds about 1200 classes to the Java of 26.x: pictures, shapes, colours, fonts as data, `javax.imageio`
(PNG, GIF, BMP, WBMP), `java.beans`, and the modules `java.datatransfer`, `java.prefs`, `java.sql.rowset`, `jdk.dynalink`,
`jdk.xml.dom`, `jdk.nio.mapmode`. There are still no windows (AWT components, Swing), no JPEG or TIFF pictures, no
printing, and no drawing onto a picture (`BufferedImage.createGraphics`). The animated help pictures of Controlify need that last
one, so they stay blank; the page itself works.

## Crash reports

After a crash the launcher shows a QR code. It opens a new issue on the GitHub page of the project with the report filled in:
AliLauncher version, Minecraft version, loader, mods and the error. The player sends it; nothing is uploaded by the PS4 and the
package holds no GitHub login. Names, addresses, tokens and folders are removed. The full cleaned report is kept in
`shared-reports/last-crash.txt`. Settings, "Report the last crash" shows the code again.

## Update check

At the start the launcher asks GitHub for the latest release of `AliHashemYT/AliLauncher` and tells the player once when it is
newer. Settings, "Look for a new version" asks again. Packages are still installed by hand.

Both need the repository to be public, and the update check needs a published release whose tag is the version (`v2.75`).

## Checks

On the PC: the driver copy (9620 cases), the new Java classes (5675 checks), real 26.4 with Fabric, Sodium and Controlify on
exactly the classes of the new image (41 checks, every controller settings page), the launcher screens and services (the 2.71
suites plus new ones, also with real crash files of the PS4), and the package checks of 2.73.

Not yet run on a PS4: everything above. The gain in FPS can only be measured there.
