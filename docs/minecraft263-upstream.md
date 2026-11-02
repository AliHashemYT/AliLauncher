# AliLauncher26.3 integration — upstream attribution

AliLauncher is created and maintained by AliHashemYT. Original integration,
adapters, recipes and tests do not transfer ownership of these dependencies.

The experimental native game uses the existing OpenOrbis, OpenJDK/BSD, Mesa,
SDL, LWJGL, OpenAL Soft and libffi work credited in [CREDITS](../CREDITS.md).
Its additional memory/shader/font implementation credits belong to:

* AMD and Vulkan Memory Allocator contributors: VMA3.4.0, supplied with the
  genuine LWJGL3.4.3 source. Keep the copyright and license in
  `modules/lwjgl/vma/src/main/c/vk_mem_alloc.h`.
* The ShaderC authors and Google contributors: ShaderC2026.2.
* Khronos and glslang contributors: the exact glslang revision selected by
  ShaderC's upstream dependency manifest.
* Khronos and SPIRV-Tools/SPIRV-Headers contributors: the matching upstream
  compiler/optimizer/header revisions selected by ShaderC.
* SPIRV-Cross authors and contributors: the pinned Vulkan-SDK1.4.341.0 source.
* David Turner, Robert Wilhelm, Werner Lemberg and FreeType contributors:
  FreeType2.14.1, including its original license and attribution requirements.
* Sean Barrett and stb contributors: the genuine LWJGL3.4.3 bundled stb sources,
  including their original notices and license alternatives.

Exact repositories, commits, source-archive SHA256 values and private local
locations are recorded in
`native/minecraft-263/game/graphics-sources.lock.json`. Existing LWJGL, SDL,
OpenJDK and libffi locks remain separate. Build recipes retain upstream source
notices rather than replacing them with an AliLauncher copyright claim.

This private development package includes inherited components whose full
fresh-clone/corresponding-source distribution is still being prepared. It is
not a public redistribution clearance. Before any public binary release, the
complete dependency/derivative source set, license choices and required notices
must be audited together with the package. Minecraft client/assets stay outside
Git and the PKG; authentic content is installed only through the separate
entitlement-gated/private developer workflow.
