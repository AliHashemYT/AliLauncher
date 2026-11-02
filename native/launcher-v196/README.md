# OrbisCraft Launcher 1.96 candidate

Repairs the physical 1.95 `OutOfMemoryError: Compressed class space`, redesigns native profile/content navigation, and seeds a separate genuine Fabulously Optimized 5.2.8 / Minecraft 1.20.1 profile. See [evidence and limits](../../docs/native-launcher-1.96.md).

Final build receipt: `artifacts/native-launcher-build-1.96-v3.json`. Fabric-only limits are 64 MiB class space / 192 MiB metaspace, with 112 MiB extra conservative native admission; Xmx stays 2048 MiB. Frontend/Vanilla metadata policies, actual C1 VM/image, native GPU/audio/network archives and world paths are preserved. The new pack is experimental on PS4, uses the existing Orbis loader 0.16.14 instead of upstream 0.14.22, and contains 49 authentic upstream mod JARs plus upstream configurations/resource packs. No custom controller mod.

The profile toolbar is Play / Content / Add Content / Settings / Versions / Clone. Cards open profiles rather than launching immediately. Rendering and pointer hit-testing share `core/ui_layout.cpp`. Options opens Settings rather than terminating the launcher. Existing instances and worlds are never replaced by the new default profile.

Use the exact checks and revisions named in `finalize.py`; then `package.py`, `deliver.py`, `finalize.py`. Do not regenerate historical modules/resource pool/VM as part of this candidate. `prepare_fo.py` retains the real HTTPS importer receipt; it is not necessary to download the pack again. Current tests bind the final v3 build, not local intermediate v1/v2 builds.

PC checks are not physical PS4 passes. UI input, the larger class-space reservation and full-pack title/world/controller compatibility remain hardware gates. Keep the standalone rescue app and old instances. Upload only via one FTP connection at 192.168.1.18:2121; user manually installs and launches. Never collect account payloads, tokens, device codes or SaveData contents. After delivery freeze this candidate and develop additively as 1.97. Public whole-runtime provenance remains partial.
