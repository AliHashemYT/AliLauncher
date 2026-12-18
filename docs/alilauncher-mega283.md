# AliLauncher 2.83

Created and maintained by AliHashemYT. The release build for a PS4 that never had AliLauncher.

- **Sign-in on a new PS4.** The launcher service wrote its fault report into `/data/ps4java/gpu-probe`, a folder that only a game created. Without it the
  service stopped with error 2 before the sign-in. The launcher makes the folder now, and a missing fault report no longer stops the sign-in.
- **Downloads on demand.** Signing in downloaded 1.20.1, 26.3 and 26.4 before the first page. Now it only repairs versions that are here or that a game
  needs. Making a game, or pressing PLAY, downloads its version. Stopped downloads continue.
- **Plain words.** Sign-in problems say what is wrong and what to do. Technical details stay behind "Details".
- **First page.** Without any game the launcher opens New Game.
- **Shaders on 26.4.** The automatic mods only knew that older Controlify files need Fabric API. With Iris the new set for 26.4
  left Fabric API out and the game stopped at its start (seen on a PS4 with 2.82). Now it applies on every version, and the shader test checks it.
- The number of the Microsoft app is only in the one file of the package the sign-in reads.

Both 26.x programs are those of 2.81. Checked on a PC, with the real downloads of 1.20.1 and 26.4.
26.3 cannot be downloaded at the moment: Mojang changed its description and the launcher only accepts the one it was checked with. See the release notes for what was tried on a PS4.
