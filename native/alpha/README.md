# Isolated alpha source changes

AliLauncher — created and maintained by AliHashemYT.

These replacements build on frozen `native/launcher-v231`; that source, its
receipts, existing installed runtime, worlds and rescue PKGs are unchanged.
They have passed the host source checks listed below, **not physical PS4 tests**.

| Change | Integration required |
|---|---|
| `auth/AccountSession.java` reads explicitly prepared immutable package registration defaults when no user configuration exists | Replace that class in the launcher/game bridge; include `launcher/account-default.ini`. Existing configuration takes priority. |
| `services/OfficialGameInstall.java` verifies missing/corrupt asset objects and removes all developer-console content fallback paths | Replace in the bridge; regenerate the exact native bridge hash contract. |
| `services/LauncherServicesWorker.java` repairs corrupt cache objects and recovers an already-complete partial before issuing a Range request | Replace in the bridge. Existing instances/saves are not download-cache targets. |
| `services/OfficialDownloadCache.java`, `Legacy189Content.java` route production 1.8.9 files through the existing hash-verified Range/resume cache | Replace/add in the bridge, preserving Orbis legacy backend and ownership gate. Metadata requests remain normal validated HTTPS. |
| `network/dns_config.cpp`, `dns_wrap.cpp` replace historical hardcoded resolver arguments with system DNS or an explicit application-local resolver | Compile both; link engine with `--wrap=ps4java_dns_configure`. Include `launcher/network-default.ini`. No system DNS setter. |

The DNS wrapper is **not active simply because the objects compiled**. The
historical generated JVM option also contains the developer DNS string; remove
it in the full engine recipe rather than carrying misleading configuration.
Native resolver selection is the wrapper's responsibility. A blocked system DNS
needs a user-selected application resolver and an understandable native UI error;
the new network settings UI and physical verification are still pending.

Run `verify.py --help` for explicit tool/dependency paths. By default it builds
the full bridge from tracked source/pinned public dependencies, compiles the
actual changed Java classes, runs the existing74-check service reference plus
new recovery/configuration cases, and compiles actual Orbis DNS objects.
`--dependency-bridge` is an optional, explicitly labeled comparison override.
`build_frontend.py` produces the26-unit native frontend archive without old
objects/receipts. Neither component proves the complete native runtime/PKG.
See `docs/alpha-build.md` for baseline bytecode reproduction and hash-contract
requirements. No new bridge may be shipped with the old expected hash.

No synthetic host fixture is a Minecraft launch, account login, or PS4 result.
No custom controller mod, runtime optimization, save migration or world version
change is part of this work.
