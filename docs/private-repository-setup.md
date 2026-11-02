# Private source-backup milestone — 2026-11-02

AliLauncher — created and maintained by AliHashemYT.

Repository: <https://github.com/AliHashemYT/AliLauncher> (**private**).
Git author: AliHashemYT, using account216182093's GitHub noreply address.
The account and private visibility were checked through the connected GitHub
service; no credential value is part of source or this report.

`main` and `stable` represent the preserved launcher source integration.
`experimental/java25` adds the isolated26.3/Java25 port and selected physical
PortCheck0.12 result. Annotated tags distinguish `milestone/private-source-backup-2026-11-02`
from `milestone/port-check-0.12-ps4-verified`. These are not public releases.
Commits/tags are unsigned because no existing signer was configured locally.

Component imports are real current-date changes, listed in
[component-imports.md](component-imports.md). Historical source snapshots retain
their original version directory names without fictional historic Git dates.

## Validated in this setup

- Full index and reachable-history checks plus Gitleaks; no unresolved findings.
- Five registration-policy tests and five source-audit boundary tests.
- Portable owner artwork/font builder:11 byte-identical baseline outputs.
- Native About overlay:40 actual UI geometry/render states and mouse/controller/
  keyboard actions pass on PC; changed units compile for Orbis. This overlay is
  not packaged, installed or physically verified. Existing UI/package creator
  branding is preserved in the frozen2.31 source.
- Frozen2.31 source, Java17 runtime archive, bridge and session object retain
  their recorded hashes. No saves, profiles or installed sessions were changed.
- Real physical0.12 logs pass their selected Java25/C1/LWJGL/JNI/SDL/Vulkan/native
  presentation/shutdown gates. Evidence is on `experimental/java25`; actual
  Minecraft26.3 title/gameplay is unverified.

## Authentication

Configurable legitimate device-code/Xbox/XSTS/Minecraft entitlement flow is
preserved. New source configurations default to an empty own-registration ID.
Prism's registration is disabled because AliLauncher permission is not recorded
and upstream asks rebranded projects to replace identifiers. The expected Prism
name is a disclosure label; its exact live consent display name was not
re-verified in this setup. No Microsoft sign-in or token-store migration was
performed. See [authentication policy](authentication-policy.md).

## Before the first public binary release

1. Obtain an authorized AliLauncher Microsoft registration and Minecraft API
   access, or documented registration-owner permission; verify consent,
   ownership, persistence, refresh, revocation and Sign Out on PS4.
2. Complete per-component redistribution/corresponding-source review. Resolve
   inherited builder/provenance gaps and replace local artifact/G:/D: assumptions
   with reproducible pinned dependency builds. Include all required notices.
3. Physically test any new frontend/About changes and full acceptance matrix;
   preserve the proven rescue/runtime paths and every world.
4. Establish release signing with the maintainer's actual trusted key, a secure
   release process, installation/recovery documentation and reviewed downloads.
5. Keep experimental Java25/26.3 results separate until its actual title, world,
   controls, audio/networking and save/quit are proven on hardware.

The source backup intentionally excludes raw logs/account data, worlds,
downloads and generated builds/PKGs. Those stay locally intact; this repository
does not back up the excluded data.
