# AliLauncher 2.76

AliLauncher, created and maintained by AliHashemYT.

## + Add more

Every page of a game now starts with "+ Add more". It adds to that page of that game, and to no other game.

| Page | Where it comes from |
| --- | --- |
| Mods | Modrinth, for the Minecraft version of the game. Mods that are needed come along. |
| Textures, Shaders | Modrinth, for that version, or for the finished version a snapshot belongs to |
| Data packs | Modrinth. The launcher first asks which world. |
| Worlds | A USB stick. Modrinth has no worlds. |

- Mods could only be downloaded for 1.20.1 before. Now every game that runs mods can: all Fabric versions, and Forge 1.8.9.
  "Find updates" and "Update all" work there too. Games made to play without mods stay that way.
- Square on a result shows the other files of it. Circle goes back to the page it was opened from.
- A file that is there already is never replaced. The same file is not added twice.
- The newest file is tried first. If it does not fit the other mods, up to four older ones are tried.
- Iris names the Sodium it was made for. Outside 1.20.1 that Sodium replaces the other one; after that the launcher does not
  update this Sodium by itself any more. In 1.20.1 the mods that were tested on the PS4 stay.
- Shaders in Fabric games need Iris, and those in 1.8.9 need OptiFine. The launcher says so when it is missing.

Whether a mod or shader runs well on the PS4 is not known before it is tried.

`native/mega276/services/java/org/ps4java/services/AddContent.java`, `native/mega276/front/changes.py`

## Checks

On the PC: the pages of five kinds of games pressed with the controller only, in `front/test/add.cpp` (684 checks), the suites of 2.75,
and real downloads from Modrinth into made-up 26.4, 1.20.1, 1.19.4 and 1.8.9 games in `front/live.py` (236 checks). Both 26.x programs are
those of 2.75. Not yet run on a PS4: 2.76 itself.
