# Attribution and licensing

AliLauncher — created and maintained by AliHashemYT.

The source import preserves existing upstream notices. Original integration
work is credited through CREDITS.md, component documentation, Git authorship,
and the existing AliLauncher/“by AliHashemYT” UI and package metadata.
Frozen source snapshots are not mass-edited merely to repeat a name; doing so
would invalidate their source-hash evidence. New original components carry the
project attribution directly.

The branding package already uses the supplied Icon.png, AliLauncher name,
AliHashemYT creator panel and channel QR. `native/launcher-v231/package_ali.py`
records `AliLauncher by AliHashemYT`; `core/ui.cpp` contains its visible branding.
No installed package or game runtime was changed by the repository setup.

## License boundaries

The root MIT license applies to original project code. Derived OpenJDK sources
retain their GPL/ClassPath/assembly notices as applicable. Mesa, LWJGL, SDL,
OpenAL, libffi, GLFW and other dependencies retain their individual licenses.
Do not infer that the root MIT license covers every file or linked binary.

OpenJDK/Mesa/other full dependency checkouts stay outside Git and are fetched
from their pinned public sources. Existing adapter/overlay files keep the
copyright headers of code from which they derive. Preserve source offers and
corresponding source obligations when preparing any public binary release.

Barlow font copies include their OFL.txt. The original emerald/cyan cover was
AI-generated for this project; the other voxel covers are project-authored.
The custom icon was supplied by AliHashemYT. No CurseForge advertising artwork
or logo is included as launcher artwork.

Host-only `reference/forge-stop/net/minecraft/server/MinecraftServer.java`
files are six-line original test fixtures, not decompiled game sources. They
are never packaged as replacement Minecraft implementations.

Minecraft/OptiFine JARs, assets, user worlds, downloaded mod binaries, firmware
modules and PKGs are excluded. A public release needs a component-by-component
redistribution/source audit; this private source backup is not that clearance.

See [CREDITS.md](../CREDITS.md) and [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
