# Dependency notices

## What the AliLauncher package contains

Each part keeps its own licence. Where a licence asks for the source, it is in the package under `sources/`, at the address named here, or on the releases page.

| Part | Licence | Source |
|---|---|---|
| OpenJDK 17 (BSD port) with PS4 changes | GPL-2.0 with Classpath Exception where marked | `sources/java/` in the package; newer changes in `sources/` and in this repository |
| OpenJDK 25 (FreeBSD port, commit `2ec605459248a1a1414271800a5af2431cd2dabe`) | GPL-2.0 with Classpath Exception where marked | `openjdk25-freebsd-source.tar.gz` on the releases page, <https://github.com/freebsd/openjdk>; changes in this repository and in `sources/` |
| Mesa (Zink, RADV) with the PS4 port | MIT and others, see its licence file | Archive in `sources/` |
| SDL 3, GLFW, zlib | zlib | `sources/`, <https://github.com/libsdl-org/SDL> |
| LWJGL 2 and 3 | BSD-3-Clause | `sources/java/`, <https://github.com/LWJGL/lwjgl3> |
| libffi | MIT | `sources/java/` |
| Fabric Loader, Fabric API | Apache-2.0 | <https://github.com/FabricMC>; loader changes in this repository |
| Mixin, ASM | MIT, BSD-3-Clause | <https://github.com/FabricMC/Mixin>, <https://gitlab.ow2.org/asm/asm> |
| Controlify, YetAnotherConfigLib | LGPL-3.0-or-later | <https://github.com/isXander> |
| Sodium for 1.20.1, Lithium | LGPL-3.0 | <https://github.com/CaffeineMC> |
| Sodium for 26.4 | PolyForm Shield 1.0.0: <https://polyformproject.org/licenses/shield/1.0.0> | <https://github.com/CaffeineMC/sodium> |
| FerriteCore | MIT | <https://github.com/malte0811/FerriteCore> |
| Java libraries Minecraft uses (Guava, Netty, Log4j, Gson, ICU4J, JOML and others) | Apache-2.0, MIT, Unicode and others, inside each JAR | The projects themselves |
| Barlow font | OFL-1.1 | `launcher/OFL.txt` in the package |

Not in the package, downloaded by the console: Minecraft itself, Iris, Complementary Reimagined, Fabulously Optimized and everything from **+ Add more**.

## Older detailed notes

The project license covers original launcher, diagnostic and controller-mod sources. Dependencies and downloaded game content retain their own licenses and terms. The independent implementation includes no Bandit Launcher source or branding.

Dependency source/package locations and bundled notices:

- nlohmann/json 3.11.3: `.deps/include/nlohmann/json.hpp` contains its license notice.
- miniz 3.0.2: `.deps/miniz/` sources contain their upstream license notices.
- OpenOrbis 0.5.4: `.deps/openorbis-0.5.4/` contains the toolchain notices; its sample dependency `right.sprx` and loader shims `libc.prx`/`libSceFios2.prx` are included in the diagnostic and boot-control packages.
- LLVM MinGW 20250709: `.deps/llvm-mingw-20250709-ucrt-x86_64/` contains compiler/runtime notices.
- Eclipse Temurin OpenJDK 17.0.16+8: `.deps/jdk-17.0.16+8/legal/` contains Java component licenses and notices.
- Mesa 25.0.7 desktop distribution: `.deps/mesa-25.0.7/` contains upstream/distributor licenses and notices.
- CMake, Ninja, Gradle, Fabric Loom/Loader, Yarn and Mixin: keep their distribution/source notices with any dependency redistribution. Versions and source URLs are pinned in build scripts and dependency lock files.

Minecraft JARs, assets, Fabric installations, Modrinth projects and user worlds are downloaded into local data/cache directories. They are not part of this project's source release or native diagnostic PKG. Mod downloads retain author metadata and each project's own license. No proprietary Sony SDK or runtime shader compiler is bundled.


- **shadPS4 0.19.0**: optional desktop debugging dependency, GPL-2.0-or-later. The verified official Windows archive stays under `.deps/`; source excerpts retained for investigation carry their upstream license headers. Project source: https://github.com/shadps4-emu/shadPS4 . The launcher does not link emulator code or bundle console firmware. Emulator binaries are not included in the USB console packages.

- **SELF authentication configuration**: `native/ps4/self-authinfo.hex` records the identical 136-byte authentication data used by OpenOrbis's Piglet sample and Payload Guest. Source references and hashes are in `artifacts/self-authinfo-source.json`. Payload Guest's GPL sources remain research references under `.deps/`; no application algorithms are linked or copied into the launcher.

- **libffi 3.4.8**: MIT. Hash-pinned original sources in `.deps/libffi-3.4.8`; the 1.07 dependency probe links the compiled x86-64 System V library. Configuration and original probe sources are in `native/libffi`.
- **zlib 1.3.2**: zlib license. Original source in `.deps/zlib-1.3.2`, pinned by `native/zlib/source.lock.json`. The 1.07 dependency probe links core compression functions.
- **OpenJDK 17 fdlibm**: GPL v2 with Classpath exception as stated in its source headers. Original source at `battleblow/jdk17u` commit `4393b4c31a406bdf46aea1c092c1828846a5b962`, `src/java.base/share/native/libfdlibm`. The 1.07 package links the compiled native math library and includes license/source information in `sce_sys/about/runtime-dependencies.txt`. HotSpot units compiled separately for port research are not included in this package; no JVM is redistributed yet.
- **OpenJDK ZIP JNI wrappers**: Deflater, Inflater, CRC32 and Adler32 retain their GPL v2 with Classpath exception notices. Source commit is the same pinned OpenJDK checkout. Research archive `build/jni-ps4/libjava_zip_jni.a` is not included in diagnostic packages.
- **OpenJDK libjava components**: shared/Unix/BSD native sources and JNI-header Java declarations retain their original GPL v2 with designated Classpath notices from the same pinned checkout. `build/libjava-ps4/source-notices.txt` retains the license and each native source header. `build/libjava-ps4/libjava-orbis-components.a` is a research archive, is not included in diagnostic packages, and is not a complete runtime library.
- **OpenJDK jimage reader and ZIP inflate**: Diagnostics 1.10 links the pinned OpenJDK native reader and an exact extraction of `ZIP_InflateFully`. BSD notices in designated reader files and GPL v2/Classpath notices for other components are preserved in `build/jimage-ps4/reader-notices.txt` and included in `sce_sys/about/runtime-dependencies.txt`. Overlays preserve source headers; source/overlay hashes and the full upstream source location are recorded by the builder. This is not a full libzip or a usable JVM.
- **Data-only Java image fixture**: Diagnostics 1.10 includes a jlink-generated, compressed java.base image from Temurin 17.0.16+8 solely for native read/decompression comparison. It contains real Java class data, no desktop native libraries, and is never represented as an Orbis runtime. Its full java.base notices and source references are included as `fixtures/LICENSE.txt`. GPL v2 with the designated Classpath/assembly exceptions and additional component notices remain applicable.
- **Mesa 25.0.7 native OSMesa/softpipe**: verified original source archive and audited platform edits are recorded in `native/mesa/source.lock.json` and `build/mesa-ps4/patch-evidence.json`. Upstream license text is in `.deps/mesa-source/mesa-25.0.7/docs/license.rst`; native Mesa diagnostic packages include this text with their dependency notices. This software renderer includes no proprietary Sony GPU driver or shader compiler.
- **LWJGL 3.3.1 native core**: BSD license, pinned official commit `ad602750ad87939276d1889b28a757061e90715b`. Source and original notices are under `.deps/lwjgl3-3.3.1/`; source hashes are in `native/lwjgl/source.lock.json`. Diagnostics 1.09 links actual core memory/downcall/libffi wrappers and includes `LICENSE.md` in its component notices. It includes no Minecraft JAR, target JVM, GLFW or OpenAL runtime. The optional newly compiled Windows JNI reference remains a desktop artifact.
- **GLFW 3.4**: zlib/libpng license, pinned upstream commit
  `7b6aead9fb88b3623e3b3725ebb42670cbe4c579`. Original portable/null/OSMesa
  sources and their headers remain unchanged in the private build checkout;
  `.deps/glfw-3.4/LICENSE.md` retains the complete notice. Static module, clock,
  function provider and device hooks are identified as project adapters.
  The older 3.3.6 reference and its ABI gap remain separately recorded.

The direct USB mouse ABI uses the MIT public OrbisGL reference at commit
`3f871971ffdc4c32d9b6739269d780f62830ce44`; pinned source/blob hashes are in
`artifacts/orbisgl-input-reference.json`. Its original license is preserved at
`native/lwjgl/glfw/devices/ORBisGL-LICENSE.txt` and included in the 1.36 package's
runtime dependency notices. Application algorithms are original project code.

# Design reference: Bandit Launcher

Credit to veroxsity / BanditVault for [Bandit Launcher](https://github.com/veroxsity/JavaUWP).
Its source and architecture were reviewed privately under the MinecraftJavaUWP
Custom Use License. No Bandit source or binaries are included in this project.
See [reference and license details](docs/bandit-reference.md).

