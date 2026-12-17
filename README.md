# AliLauncher

**AliLauncher — created and maintained by AliHashemYT.**

A native Minecraft: Java Edition launcher for jailbroken PS4 consoles. It runs the real Java game on the console itself: no streaming and no Linux.
Creator: [AliHashemYT on YouTube](https://www.youtube.com/@AliHashemYT).

> **Beta.** It is made and tested on one kind of console: a base PS4 on firmware 11.00. Other models and firmware versions were not tried.

## What you need

- A jailbroken PS4 that can install homebrew PKG files.
- Your own Microsoft account that owns Minecraft: Java Edition. AliLauncher checks this.
- An internet connection: the game files come from Mojang, added mods and shaders from Modrinth.
- A controller. A USB keyboard and mouse work too.

## Install

1. Download the PKG from the [releases page](https://github.com/AliHashemYT/AliLauncher/releases) and put it on a USB stick (exFAT).
2. Turn your jailbreak on, plug the stick into the PS4 and install the PKG with your package installer.
3. Open AliLauncher. Scan the code with your phone and sign in with the Microsoft account that owns Minecraft.
4. Pick the first Minecraft in the list and give it a name. It downloads once, which takes a while. Leave the PS4 on.
5. Press PLAY.

To check the download, compare its SHA-256 with `SHA256SUMS.txt`.

Updating: install the new PKG over the old one. Games, worlds and the login stay. Make a backup of worlds you care about anyway.

## What works

| Minecraft | State |
|---|---|
| 26.4 with Sodium, controller support and Iris | Played on a PS4 |
| 1.20.1, plain, with Sodium and controller support, or with Fabulously Optimized | Played on a PS4 |
| 1.8.9, plain or Forge | Played on a PS4 with earlier versions of the launcher |
| 26.3 | Cannot be downloaded on a new PS4 at the moment; use 26.4 |
| 1.13 to 1.20.4, the rest | Experimental: checked on a PC, not version by version on a PS4 |
| 1.20.5 to 26.2, and before 1.13 except 1.8.9 | Listed, cannot start yet |

Versions newer than 26.4 appear in the list when Mojang publishes them. They can start only if they still fit the Java and libraries in the launcher.

- **Mods, texture packs, shaders, data packs:** open a game, choose a page and press **+ Add more**.
- **Shaders:** Complementary Reimagined is added to games that have Sodium and Iris. It is off at first: Video Settings, Shader Packs. Then start the game
  again, so it begins in the smaller picture size shaders need. Do not change shader packs while playing; the PS4 can run out of memory.
- **Picture size:** Settings, Game screen size: Automatic, 1080p, 900p or 720p.

## When something breaks

Settings, **Report the last crash** makes a QR code that opens a filled-in report on this page. Read it before you send it. You can also use the
[issue form](https://github.com/AliHashemYT/AliLauncher/issues/new/choose).

## Known limits

- BSL shaders closed 26.4 on the PS4.
- Large modpacks can run out of memory. A PS4 has much less for a game than a PC.
- Not every mod works: some need parts of Windows, Linux or Java that a PS4 does not have.

## Source code

The newest sources are in `native/mega*`, one folder for each version, with notes in [`docs/`](docs). See the [changelog](CHANGELOG.md) and the
[component map](docs/components.md). Many build scripts need large archives that are not in this repository, so building it all on a clean computer does
not work yet.

## Licences and credits

Original AliLauncher code is under the [MIT licence](LICENSE). Everything else keeps its own licence: see [CREDITS.md](CREDITS.md) and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The source of OpenJDK 25, as used for Minecraft 26.x, is a separate file on the releases page.

Minecraft game files are not included here or in the PKG.

**NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.** AliLauncher is also not connected to Sony. PlayStation and
PS4 are trademarks of Sony Interactive Entertainment.
