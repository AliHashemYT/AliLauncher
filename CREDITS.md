# AliLauncher credits

**AliLauncher — created and maintained by AliHashemYT.**

AliHashemYT directs the project, supplies its branding and original icon, sets
requirements, and performs the physical PS4 installation and gameplay tests.
Creator channel: <https://www.youtube.com/@AliHashemYT>.

Development is AI-assisted, including source implementation, analysis, build
automation, test preparation and documentation. AI-generated suggestions are
subject to source review and testing. Compilation or a desktop test is never
presented as a physical-console result.

External contributions will be credited by their chosen public names and Git
history when accepted. Historical development was imported into Git by component
on the actual import date; those commits do not reconstruct a fictional history.

## Upstream work

Project attribution applies to original AliLauncher code and integration work.
It does not replace upstream authorship, copyrights, licenses or trademarks.
Existing source notices must remain intact. The top-level MIT license does not
relicense third-party or derived components.

- **OpenOrbis** and its contributors: public PS4 toolchain and homebrew interfaces.
- **OpenJDK**, Oracle and OpenJDK/BSD-port contributors: Java class libraries,
  HotSpot, C1 and associated runtime code, under their component licenses.
- **CyreneLauncher/orbis-openjdk** and its contributors: pinned Orbis runtime
  sources, C2/Parallel GC platform work and native PRX adapters. AliLauncher
  integration and verification do not transfer ownership of that upstream code.
- **XZ for Java** authors and contributors: the pinned 1.12 archive decoder,
  under 0BSD; its notice accompanies the new runtime installer.
- **Mesa**, Zink, RADV and the PS4 port contributors: graphics implementations.
- **LWJGL**, **GLFW**, **SDL**, **libffi**, **OpenAL Soft**, **stb**, **FreeType**,
  **zlib**, **miniz** and **nlohmann/json**: their respective libraries.
- **Fabric Loader**, **Mixin**, **Fabric API**, **Minecraft Forge** and their
  contributors: mod-loading infrastructure and APIs.
- **Fabulously Optimized**, **Controlify** and individual mod authors: their
  authentic modpack/mods. Compatibility does not transfer their authorship.
- **Complementary Reimagined** by Complementary Development (<https://www.complementary.dev>):
  the shader pack AliLauncher offers. It is downloaded unchanged from Modrinth and is not
  part of the package.
- **Sodium** and **Iris** and their contributors: the renderer and shader mods.
- **Prism Launcher** and **Bandit Launcher**: architectural/reference research;
  no claim of endorsement or permission to reuse their authentication identity.
- Font and artwork authors retain their supplied licenses; see the component
  notices and `docs/attribution-and-licenses.md`.

Minecraft is developed by Mojang/Microsoft. Minecraft client JARs, assets,
OptiFine and user worlds are not included in this source repository. Official
downloads and legitimate entitlement checks remain separate requirements.

See [third-party notices](THIRD_PARTY_NOTICES.md).

Experimental26.3 shader and memory dependencies have additional upstream credits
in [the native26.3 attribution record](docs/minecraft263-upstream.md).
