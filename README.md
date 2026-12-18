<div align="center">

<img src="native/launcher-v231/assets/icon0.png" alt="AliLauncher" width="180">

# AliLauncher

### Real Minecraft: Java Edition, running on a jailbroken PS4

No streaming. No Linux. The real Java game, on the console itself.

[![Version](https://img.shields.io/badge/version-2.83-2ea44f?style=for-the-badge)](https://github.com/AliHashemYT/AliLauncher/releases/latest)
[![Status](https://img.shields.io/badge/status-beta-orange?style=for-the-badge)](#-whats-working)
[![Platform](https://img.shields.io/badge/PS4-firmware%2011.00-003791?style=for-the-badge&logo=playstation&logoColor=white)](#-what-you-need)
[![License](https://img.shields.io/badge/license-MIT-blue?style=for-the-badge)](LICENSE)

**[⬇️ Download](https://github.com/AliHashemYT/AliLauncher/releases/latest)** ·
**[📦 Install](#-install-in-5-steps)** ·
**[🎮 What works](#-whats-working)** ·
**[🛠️ Help](#️-when-something-breaks)** ·
**[📜 Changelog](CHANGELOG.md)**

Made by **[AliHashemYT](https://www.youtube.com/@AliHashemYT)**

</div>

---

> [!IMPORTANT]
> **Beta.** Made and tested on a base PS4 on firmware 11.00. Other models and firmware versions were not tried.
> You need your **own Microsoft account that owns Minecraft: Java Edition**. AliLauncher checks this, and no game files come with it.

## ✨ Highlights

<table>
<tr>
<td width="50%" valign="top">

### 🎮 Made for the controller
The recommended games come with Sodium for speed and with controller support, already set up. A USB keyboard and mouse work too.

### 🌄 Shaders
**Complementary Reimagined** with Iris, ready before your first start. Turn it on in Video Settings.

### 📺 1080p, 900p or 720p
Pick the picture size in Settings. Shaders start in a smaller size so the PS4 keeps up.

</td>
<td width="50%" valign="top">

### 🧩 Add more
Mods, texture packs, shaders and data packs from Modrinth. Open a game and press **+ Add more**.

### 🔑 Sign in with your phone
Scan a code with your phone and sign in on Microsoft's own page. AliLauncher never sees your password.

### 🆘 Crash reports with a QR code
After a crash, scan the code to open a filled-in report here. AliLauncher also tells you when a new version is out.

</td>
</tr>
</table>

## 📋 What you need

| | |
|---|---|
| 🎮 **Console** | A jailbroken PS4 that can install homebrew PKG files (tested on a base PS4, firmware 11.00) |
| 👤 **Account** | Your own Microsoft account that owns Minecraft: Java Edition |
| 🌐 **Internet** | The game comes from Mojang; mods and shaders come from Modrinth |
| 💾 **USB stick** | Formatted as exFAT, to copy the PKG |
| 🕹️ **Controller** | A DualShock 4. A USB keyboard and mouse work too |

## 📦 Install in 5 steps

1. **Download** `AliLauncher-2.83.pkg` from the [releases page](https://github.com/AliHashemYT/AliLauncher/releases/latest) and put it on the USB stick.
2. **Install** it: turn on your jailbreak, plug the stick into the PS4 and install the PKG with your package installer.
3. **Sign in**: open AliLauncher, scan the code with your phone and sign in with the Microsoft account that owns Minecraft.
4. **Pick a game**: choose the first Minecraft in the list and give it a name. It downloads once, so leave the PS4 on.
5. **Press PLAY.** 🎉

> [!TIP]
> **Updating:** install the new PKG over the old one. Your games, worlds and login stay. Back up the worlds you care about anyway.
>
> **Checking the download:** compare its SHA-256 with `SHA256SUMS.txt` on the releases page.

## 🎮 What's working

| Minecraft | | State |
|---|:---:|---|
| **26.4** with Sodium, controller support, Iris and shaders | ✅ | Played on a PS4 |
| **1.20.1**: plain, with Sodium and controller support, or Fabulously Optimized | ✅ | Played on a PS4 |
| **1.8.9**, plain or Forge | ✅ | Played on a PS4 with earlier versions of the launcher |
| **1.13 to 1.20.4** | 🧪 | Experimental: checked on a PC, not version by version on a PS4 |
| **26.3** | ⚠️ | Cannot be downloaded on a new PS4 at the moment. Use 26.4 |
| **1.20.5 to 26.2**, and versions before 1.13 except 1.8.9 | ⏳ | Listed, but cannot start yet |

Versions newer than 26.4 appear in the list when Mojang publishes them. They start only if they still fit the Java and libraries inside the launcher.

<details>
<summary><b>🌄 Shaders: how to use them</b></summary>

<br>

Complementary Reimagined is added to every game that has Sodium and Iris. It is **off at first**:

1. In the game, open **Video Settings → Shader Packs** and turn on Complementary.
2. **Start the game again**, so it begins in the smaller picture size shaders need.

Do not change shader packs while playing: the PS4 can run out of memory.

</details>

<details>
<summary><b>🧩 Adding mods, texture packs and data packs</b></summary>

<br>

Open a game, choose a page (Mods, Texture packs, Shaders, Data packs) and press **+ Add more**. AliLauncher offers files for the game's Minecraft
version and loader. Worlds can be copied in from a USB stick.

Not every mod works: some need parts of Windows, Linux or Java that a PS4 does not have.

</details>

## 🛠️ When something breaks

- **After a crash:** open **Settings → Report the last crash**. It shows a QR code that opens a filled-in report on this page. Read the report before you send it.
- **Or** use the [issue form](https://github.com/AliHashemYT/AliLauncher/issues/new/choose).

### Known limits

- ⚠️ BSL shaders closed 26.4 on the PS4. Use Complementary.
- ⚠️ Large modpacks can run out of memory: a PS4 has much less memory for a game than a PC.
- ⚠️ Changing shader packs while playing can fill the PS4's memory.

## ❓ FAQ

<details>
<summary><b>Is this the PlayStation (Bedrock) edition?</b></summary>
<br>
No. It is the real Minecraft: Java Edition, the PC version, with its mods and shaders, running on the PS4.
</details>

<details>
<summary><b>Do I need to buy Minecraft?</b></summary>
<br>
Yes. You sign in with your own Microsoft account, and AliLauncher checks that it owns Minecraft: Java Edition. No game files are in the PKG or here.
</details>

<details>
<summary><b>Will it work on a PS4 Slim, a PS4 Pro or another firmware?</b></summary>
<br>
It was made and tested on a base PS4 on firmware 11.00. Other consoles and firmware versions were not tried. Tell us how it goes in an issue.
</details>

<details>
<summary><b>Is it safe for my account?</b></summary>
<br>
You sign in on your own phone, on Microsoft's own page. AliLauncher never sees your password.
</details>

## 🤖 A note on AI

Let's be honest: a lot of this was made with AI. Yes, it's AI slop, and I know some people hate that. So do I. I hate AI slop. But
getting real Java Minecraft to run on a PS4 is a huge job, and for one person it was impossible without it. I test it on a real PS4 myself,
and the games marked ✅ above really run there. If you find something broken, [open an issue](https://github.com/AliHashemYT/AliLauncher/issues/new/choose)
and I'll fix it.

— AliHashemYT

## 🧑‍💻 Source code

The newest sources are in `native/mega*`, one folder per version, with notes in [`docs/`](docs). See the [changelog](CHANGELOG.md) and the
[component map](docs/components.md). Many build scripts need large archives that are not in this repository, so building everything on a clean computer
does not work yet.

## 📜 Licences and credits

- Original AliLauncher code: [MIT licence](LICENSE).
- Everything else keeps its own licence: see [CREDITS.md](CREDITS.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- The source of OpenJDK 25, as used for Minecraft 26.x, is a separate file on the releases page.
- Shaders: [Complementary Reimagined](https://www.complementary.dev) by Complementary Development, downloaded from Modrinth, not bundled.
- Minecraft game files are not included here or in the PKG.

---

<div align="center">

**NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.**<br>
AliLauncher is not connected to Sony. PlayStation and PS4 are trademarks of Sony Interactive Entertainment.

Made with ❤️ by **[AliHashemYT](https://www.youtube.com/@AliHashemYT)**

</div>
