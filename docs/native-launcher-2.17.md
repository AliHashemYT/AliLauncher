# OrbisCraft Launcher 2.17 — repair 1.8.9 initialization

Native Orbis, base PS4 firmware 11.00. Physical 2.16 reached the white Mojang screen, then returned to the launcher. This candidate repairs the confirmed Java initialization failure. It does not claim a physical 1.8.9 title/world pass.

## Physical failure evidence

Collection: `G:/OrbisCraft-Builds/native-launcher-console-2.16/current-20261025T075751652069Z/receipt.json`: 30 stable whitelisted log files, zero retrieval errors. Run `1792914716217857` matches delivered build `efe3737a-b97d-4f23-978b-36c9dde7988c`.

The terminal failure is `java.lang.NoClassDefFoundError: java/awt/datatransfer/Transferable`, caused by `ClassNotFoundException`, in `ave.am(SourceFile:476)` during initialization. Minecraft requested `System.exit(-1)`. The per-run native fault file is empty. Automatic menu exit and gameplay deadline were both disabled; the startup phase remained 2 and no title/world was observed. It was an authenticated non-demo launch. No GPU allocation failure was recorded.

The compatibility OpenGL context initialized as Mesa 4.6 Compatibility / Zink / RADV Liverpool at 1280×720, the 512×512 texture atlas was created, and the user saw the Mojang frame. These establish partial physical legacy graphics progress, not title/world correctness or audio verification. There were 31 wrapped GPU submissions and zero wrapped allocation failures. Physical flip acknowledgments were not independently certified by the telemetry.

The original PC fixture used a full desktop JDK, which supplied missing clipboard classes and hid this platform difference. The new regression deliberately excludes desktop/datatransfer modules and reproduces the exact original failure before testing the repair. `artifacts/native-launcher-2.16-outcome-v2.json` binds the console evidence.

## Implemented repair

Only the isolated legacy class mapper is expanded. It maps the original GUI's Toolkit and clipboard types to explicitly named `org.ps4java.legacy.clipboard` classes. They implement actual application-local Unicode text copy/paste and transferable ownership, with unsupported flavors rejected. There is no PS4 global desktop clipboard claim, no added native AWT library, no new boot module, no ignored exception and no fake successful initialization. Existing image mappings remain unchanged. Genuine upstream game/Forge files remain intact.

Legacy logging also had a nonfatal relative `logs/latest.log` appender error. A generated per-instance configuration retains Mojang's original network and expression filters but sends output only through the existing guarded console sinks, which already write both the archived run log and isolated instance log. This prevents an unguarded duplicate file appender and incorrect working-directory writes. The downloaded official XML remains unchanged/hash verified. Unexpected existing generated files are preserved and produce an error. Existing worlds, mods and user configuration files are not overwritten.

All native archives, the JVM image and modern 1.20.1 startup body are identical to 2.16. Existing compiled modern classes are identical except the authentication transport's version-only User-Agent update. Two existing Java sources change behavior: `LegacyClassMapping` and the legacy logging selection in `LegacyGame`; eight small helper sources are added. FO49, Controlify/controller FPS, 2 GiB modern heap, rendering allocator, resolutions, audio, LAN and account handoff remain preserved. Legacy profiles retain their separate 1536 MiB heap and game directories. The four existing 1.8.9 profiles and standard `i-bench204-fo` startup selection are not reset.

## Verification

- Reproduced the physical missing-Transferable failure by loading the original `axu` GUI with desktop modules absent.
- Under the same restriction, invoked the original GUI's actual copy/paste methods for plain text, multiline, Unicode/emoji and 32 KiB text. Unsupported flavor and ownership checks pass.
- Actual upstream legacy Log4j test passes with the existing token guard, retained expression filter, no relative file appender and preservation of unexpected existing configuration.
- Actual original Vanilla Main reached `aya` GuiMainMenu on the host, then performed its normal sound shutdown and exit 0. This is host-only, with null OpenAL, not a physical performance/audio result.
- Native compile/strict link, archive preservation, modern FO49 Knot/Mixin, UI/input/default, auth/TLS, installer/archive, graphics/mesh/ring and screenshot regressions are required before packaging. No certificate validation or ownership check is weakened.

Receipts: `launcher-legacy-repair-2.17-v2.json`, `launcher-legacy-integration-2.17-v2.json`, `launcher-mesh-alignment-reference-2.17-v2.json`, `native-launcher-build-2.17-v2.json`. Source: `native/launcher-v217` and `native/legacy-runtime-v217`. Immutable 2.16 and earlier sources remain intact. The complete historical engine's clean-public-build provenance remains partial; new source/object/package inputs are bound.

Final candidate is revision v2. Internal v1 was never transferred: an unbounded version replacement also changed numeric router/FTP literals to 192.178; connection failed before login/STOR. Router 192.168.1.1 and FTP 192.168.1.18 are restored, native bootstrap/deployment exact-address assertions added, numeric-version substitutions audited, and final v2 rebuilt. Original v1 outputs remain preserved in `native-launcher-candidates-2.17-v1.json`; they are superseded and must not be installed. Use bounded version replacements when forking later candidates.

## Next physical check

Install only `/data/pkg/OrbisCraft-Launcher-2.17.pkg`. Select the existing **Minecraft 1.8.9 Vanilla** profile with USB keyboard/mouse connected. Its verified official downloads are cached and should not be repeated unnecessarily. Check the actual title first. If it appears, create a separately named 1.8.9 test world, check movement/audio, Save and Quit, reopen and Quit Game. Never open or copy a 1.20.1 world into 1.8.9. Leave any failure visible with FTP enabled, without launching another build. Forge and optional OptiFine validation follow a stable Vanilla run; neither is newly claimed verified.
