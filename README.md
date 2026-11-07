# AliLauncher

**AliLauncher — created and maintained by AliHashemYT.**

Native Minecraft Java launcher and runtime integration for a jailbroken base
PS4 on firmware11.00. Creator: [AliHashemYT](https://www.youtube.com/@AliHashemYT).

The working development baseline includes Minecraft1.8.9 and1.20.1, Vanilla and
modded profiles, genuine Fabulously Optimized/Controlify, Java17 C1, AMD
Mesa/Zink/RADV graphics, audio, controls and LAN multiplayer. These results come
from multiple user-performed PS4 sessions. They do not establish that every
version, mod, UI action or performance workload is supported.

AliLauncher2.31 physically launched Minecraft past the prior error92. Existing
worlds, profiles, account sessions and rescue packages are preserved locally.
No new game or launcher PKG is produced by this repository setup.

## Development branches

- `main` and `stable`: preserved launcher source baseline.
- `codex/cyrene-usb-milestone`: private native USB/content candidate and pinned
  Cyrene runtime comparison. See [Dev2.49](docs/alilauncher-dev249-usb.md).
  Physical USB acceptance and a matched chunk-performance comparison remain
  unverified; this branch does not claim a measured speedup.
- `experimental/java25`: isolated Java25/Minecraft26.3 port. PortCheck0.12 passed
  its selected Java25 C1/LWJGL/JNI/SDL/Vulkan/native-presentation checks on PS4;
  actual Minecraft26.3 title/gameplay and a Java-owned Vulkan draw loop remain
  separate unverified milestones.

This is a private development source backup, not a public release. Downloaded
game files, worlds, account data, native build archives and PKGs are excluded.
Build scripts retain their provenance and many currently require ignored local
receipts/external build archives. A fully portable clean-machine build remains
release work; see [component map](docs/components.md).

## Documentation

- [Creator and upstream credits](CREDITS.md)
- [Development rules](AGENTS.md)
- [Attribution and license boundaries](docs/attribution-and-licenses.md)
- [Microsoft authentication policy](docs/authentication-policy.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Current2.31 source/evidence guide](docs/alilauncher-2.31.md)

Only authorized Microsoft registrations may be enabled in new configurations.
The Prism public ID is recorded as disabled pending permission; full Minecraft
launch requires legitimate Java entitlement. TLS and ownership checks remain.

Original integration work uses the root MIT license. Upstream and derived
components retain their own notices and terms. See CREDITS.md before reuse.
