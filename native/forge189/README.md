# Forge 1.8.9 bring-up

This directory is separate from every released `launcher-v*` engine. It prepares authentic Forge content and a narrow Java 17 compatibility adapter. It does **not** establish Minecraft, Forge mods or OptiFine gameplay on a physical PS4.

## Reviewed versions and sources

- Minecraft 1.8.9 parent: prepared by `native/legacy189/Legacy189Content.java` from Mojang's pinned official metadata.
- Forge: **11.15.1.2318**, full coordinate `net.minecraftforge:forge:1.8.9-11.15.1.2318-1.8.9`. This is both latest and recommended on [Forge's official 1.8.9 page](https://files.minecraftforge.net/net/minecraftforge/forge/index_1.8.9.html).
- Official installer SHA-1: `ec0293ff0776b8831f2ed90511bab76e635dda0c`.
- Embedded universal SHA-1: `beda619c465af293e63952dd573c137c17c0a4cd`.
- The active complete SHA-256/size dependency lock is `forge189-lock-v3.json`. Original/v2 locks remain historical. Its hash is compiled into `Forge189Content.java`.
- The installer supplies inherited Minecraft arguments, LaunchWrapper **1.12**, ASM **5.0.3**, and `--tweakClass net.minecraftforge.fml.common.launcher.FMLTweaker`.

## Confirmed Java 17 failures and implemented repairs

1. Unmodified LaunchWrapper casts its defining application loader to `URLClassLoader`; Java 17's ordinary application loader is another type. Run the complete legacy application in an explicit isolated `URLClassLoader`, with a platform parent and only the required native bridge explicitly shared. Do not leak modern Minecraft/LWJGL3/Fabric/ASM classes into it. [Upstream source](https://github.com/Mojang/LegacyLauncher/blob/master/src/main/java/net/minecraft/launchwrapper/Launch.java).
2. Forge's binary patch reader calls the removed `java.util.jar.Pack200` API. `build_adaptation.py` changes exactly three constant-pool owner/descriptor references in the pinned `ClassPatchManager.class`. It adds a standalone pure-Java unpack bridge using authentic Apache Commons Compress **1.28.0**, Commons IO **2.20.0** and Commons Lang **3.18.0**. The original Forge universal and Minecraft client remain unchanged. Forge's original input checksums and patch application remain active. [Forge source](https://github.com/MinecraftForge/MinecraftForge/blob/1.8.9/src/main/java/net/minecraftforge/fml/common/patcher/ClassPatchManager.java), [Apache Pack200 documentation](https://commons.apache.org/proper/commons-compress/pack200.html).
3. The unpack bridge wraps the input without `FilterInputStream`, avoiding a Java 17 reflective `java.io` access failure. It finishes the caller's `JarOutputStream` before Forge reads the bytes. Without finishing it, upstream Forge swallows a ZIP parsing exception repeatedly; a host thread dump showed the resulting busy loop in `ClassPatchManager.setup`.

No Java module opens are needed by the passing empty-Forge initialization reference. Individual legacy coremods may separately require narrow reflective access, notably `CoreModManager`'s cascading `URLClassLoader.addURL` path. Diagnose the actual mod before allowing it.

4. Authentic ASM5 cannot parse Java17 bridge class metadata. Active `build_adaptation_v3.py` redirects exactly four bytecode instructions only in `FMLDeobfuscatingRemapper.findAndMergeSuperMaps` to parent `LegacyClassHeader`, which reads headers with ASM9. Every other method attribute in that class, including the separate visitor path, stays byte-identical. The broader v2 ClassReader replacement failed with `NoSuchMethodError` and is superseded. No class-version spoofing or Forge patch-check bypass occurs.

The actual full Forge demo Main was also exercised on PC. It reached upstream **FML will not run in demo mode**; that rejection is retained. There is no host Forge title/world pass. Production uses verified owned account information, without demo fallback. Optional threaded splash is disabled for the single unshared native context; synchronous original loading remains.

## Reproduce

First prepare the 1.8.9 official content with `native/legacy189`. Then:

```powershell
python -X utf8 native/forge189/prepare.py --content-root G:/path/to/legacy189/content
```

The script hash-checks downloads, deterministically rebuilds the adapter, compiles the references and records separate logs for:

- expected original application-loader failure;
- expected original missing-Pack200 failure;
- corrected complete cascading Forge tweaker chain;
- actual transformed Minecraft entry class, without calling its `main` method;
- ownership rejection, unsafe path/host rejection, corrupt download rollback;
- the production Java HTTPS transport with certificate and hostname checks retained.

The stop tweaker and references are **PC test fixtures only**. Never package the stop tweaker into a real Forge instance's launch arguments. Upstream FML emits a nonfatal missing-signature-data warning while loading transformed classes; this is retained in the evidence, not hidden.

## Production API and storage

```java
new Forge189Content(contentRoot, reviewedLock, packagedAdapter, progress)
    .prepare(() -> verifiedAccount.hasJavaOwnership());
```

The `Ownership` implementation must use the launcher's existing verified account state. A local content reference is not an entitlement assertion.

- Shared dependencies: `<root>/shared/libraries/<reviewed Maven path>`.
- Plan: `<root>/shared/1.8.9/forge-11.15.1.2318/launch-plan.json`.
- Assets: inherited `<root>/shared/assets`.
- The selected instance supplies its own game directory, saves, mods and configuration; this helper never creates or opens worlds.
- Launch session credentials remain outside descriptors, downloads, receipts and logs.
- Descriptors retain `nativeLaunchEnabled=false` and `physicalPS4Verified=false` until the actual platform integration is tested.

## OptiFine

No OptiFine file is downloaded, bundled or redistributed here. Accept an unmodified user-provided JAR only through an explicit optional import flow. [OptiFine's copyright page](https://optifine.net/copyright) requires advance permission for public redistribution. Its [official download list](https://optifine.net/downloads) lists Minecraft 1.8.9 **M5** with Forge **#1902**; the recommended Forge #2318 combination is therefore an unverified test candidate, not a compatibility claim. An optimized 1.8.9 profile must honestly work without OptiFine until the imported version is tested on the PS4.

## Remaining physical tests

Orbis LWJGL2 display/input/fixed-function OpenGL/OpenAL support; title screen; world creation and reload; audio and network play; actual Forge mod discovery; controller integration appropriate to 1.8.9; optional user OptiFine. Controlify and the proven 1.20.1 Fabric pack are not 1.8.9 mods.
