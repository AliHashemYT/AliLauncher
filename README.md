# AliLauncher

Private console development continues separately from public-alpha readiness.
`dev/private-2.32` uses the verified local2.31 build/package archives for an
incremental PS4 candidate; see [Dev2.32](docs/alilauncher-dev-2.32.md).
It is not an independently reproducible, redistributable or fresh-tester release.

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
- `experimental/java25`: isolated Java25/Minecraft26.3 port. PortCheck0.12 passed
  its selected Java25 C1/LWJGL/JNI/SDL/Vulkan/native-presentation checks on PS4;
  actual Minecraft26.3 title/gameplay and a Java-owned Vulkan draw loop remain
  separate unverified milestones.

This is a private development source backup, not a public release. Downloaded
game files, worlds, account data, native build archives and PKGs are excluded.
Build scripts retain their provenance and many currently require ignored local
receipts/external build archives. A fully portable clean-machine build remains
release work; see [component map](docs/components.md).

`alpha/readiness` contains the separate install-and-play alpha audit and source
fixes. **No tester-ready alpha, alpha tag or prerelease exists yet.** Earlier
gameplay on the development PS4 does not satisfy a fresh-console test.
See [alpha readiness and blockers](docs/alpha-readiness.md),
[build scope](docs/alpha-build.md) and [physical acceptance matrix](docs/alpha-testing.md).

The Java bridge now builds entirely from tracked source/pinned public compile
APIs: its baseline177 classes match the working2.31 bytecode. The repaired alpha
bridge and26-unit native frontend archive have repeatable component builds.
Complete engine linking, packaging, registration authority and physical
fresh-install acceptance remain separate blockers.

## Documentation

- [Creator and upstream credits](CREDITS.md)
- [Development rules](AGENTS.md)
- [Attribution and license boundaries](docs/attribution-and-licenses.md)
- [Microsoft authentication policy](docs/authentication-policy.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Current2.31 source/evidence guide](docs/alilauncher-2.31.md)

Only authorized Microsoft registrations may be enabled in new configurations.
The Prism public ID is disabled in distribution defaults. A separately selected
private development test is available at the creator's request; it records no
Prism permission or Minecraft Services approval. Full launch still requires
legitimate Java entitlement. TLS and ownership checks remain.

Original integration work uses the root MIT license. Upstream and derived
components retain their own notices and terms. See CREDITS.md before reuse.
