# AliLauncher by AliHashemYT — actual26.3 client candidate

This is private experimental development on `experimental/java25`, not a public
alpha or a physically verified Minecraft26.3 release. AliLauncher2.34 remains
the rollback. Its encrypted remembered-login path, Java17 game runtime,1.8.9,
1.20.1/Fabric/Forge/FO/Controlify, data paths and worlds are preserved.

## Physical baseline and evidence

The creator reported2.34 remembered login working. The read-only collection at
`G:/OrbisCraft-Builds/dev234/console-001/receipt.json` records three account
startups. Client-scoped SaveData probe/read/write returned0; returning refreshes
took about4seconds versus about76seconds for initial sign-in. All three chains
reached Minecraft Java ownership/profile verification. A full PS4 power restart
was not separately tested. No raw account logs or credentials enter Git.

Port Check0.14 separately passed selected Java25/C1/JNI/SDL/direct-RADV checks:
716 Java-owned Vulkan draws,716 real VideoOut acknowledgments, clean shutdown.
That is not Minecraft title-screen or gameplay evidence.

## What this candidate changes

* Adds a fresh, explicitly experimental **Minecraft26.3 Vanilla** profile. It
  does not copy a benchmark world or automatically change the default1.20.1
  profile. A dedicated fresh-profile marker is required. Relabeling an older
  instance as26.3 does not enable its launch.
* Uses Mojang's authentic26.3 metadata, client,53 platform-neutral libraries,
  asset index34 and5,147 unique asset objects. Full size/hash checks precede
  installation. Client SHA1: `e877b6a07acd633fb3bb475002175cec036e7b87`.
  Metadata SHA1: `5df1795e16eea19d75b923d66ecca9ce183353c5`.
* Downloads/repairs official content after the existing launcher ownership
  check. A private, entitlement-evidenced FTP preparation can preload the exact
  same verified content for this creator's development console. Neither route
  places proprietary Minecraft files in the PKG or Git. A provenance receipt
  never replaces the authenticated launch token.
* Starts the genuine `net.minecraft.client.main.Main` in a separate native
  Java25/C1 executable. Java17 is never used to run class-major69 code.
* Supplies genuine LWJGL3.4.3 VMA/STB JNI, FreeType2.14.1, ShaderC2026.2,
  matching pinned glslang/SPIRV-Tools/Headers, SPIRV-Cross and the retained real
  OpenAL AudioOut backend. Static scopes expose actual linked symbols only.
  Native Vulkan uses the existing Orbis RADV/VideoOut path; Zink is not inserted
  into this26.3 path. The stable OpenGL/Zink path remains unchanged.
* Adds matching Java25 `IOUtil`, `UnixFileDispatcherImpl`, `NativeThread` and
  real net-library initialization. The Java17 file-dispatch JNI names are not
  substituted. Private generated-header suffixes and Orbis SIGIO/FIONREAD
  constants are adapted explicitly. Complete Java25 sockets/TLS remain
  physically unverified; working Java17 networking is unchanged.
* Replaces only the private Java25 archive's old64MiB probe policy with a
  **1536MiB experimental maximum**. This is not proof of a safe2GiB Java25 heap.
  The physically tested Java17 2GiB configuration is preserved separately.
* Adds native DS4 bindings for26.3 Vanilla: D-pad/ Cross/Circle for menus;
  left stick movement, right stick look, Cross jump, R2 attack, L2 use,
  Square inventory and Options pause. USB keyboard/mouse remain active. Input
  releases on disconnect/context changes; no custom controller mod is installed.
* Preserves the existing authenticated kernel-shared capability transport.
  The game receives no refresh credential, performs no device-code login and
  has no demo/ownership fallback. Exact-token log filtering surrounds real main.
* Disables old probe suites for the new game path and has no arbitrary gameplay
  exit timer. Per-run native/bootstrap/JVM/fault/C1 logs and15-second real
  VideoOut snapshots distinguish startup, presentation and explicit exit.

## Data isolation and process lifecycle

The new profile uses its own
`/data/ps4java/launcher/v1/instances/<new-id>/game/` directory. Its marker is
`port263-instance.ini`. Its saves are never automatically opened. Shared26.3
content lives under `/data/ps4java/port263/content/`; temporary runtime data and
per-run diagnostics stay under `/data/ps4java/port263/`.

Play transfers a short-lived kernel capability to `/app0/game263.bin`. The fresh
process checks the selected ID, lock, version, loader and fresh-profile marker
before creating its JVM. A leftover26.3 ticket is rejected by the Java17 path.
Normal game termination records its exit and requests a fresh launcher process;
the embedded JVM is never reinitialized in the same process. This new return
path still requires physical PS4 verification.

## PC/build verification and limits

The actual client was executed on Windows in **explicit official demo mode** in
an empty private test directory. That tests client compatibility without using
or claiming a licensed account. Full and restricted-module runs initialized
Vulkan resources, texture atlases and OpenAL. Demo Realms/attributes requests
returned401 as expected; no authentication success is inferred from that run.
These bounded host runs were ended after their test interval.

A restricted run found the real startup exception
`IllegalStateException: No jar file system provider found` in
`net.minecraft.util.Util`. The target now includes source-built `jdk.zipfs`, XML,
logging, management and the other selected source modules. Only genuine
JavaBeans event types are supplied in a deliberately limited `java.desktop`;
AWT/Swing/external desktop viewers are not claimed. Optional `jdk.management`
native OS extensions and JFR are not advertised as supported.

Host JNI checks exercise rejected/expired/unowned capabilities, split-write
token redaction, exception redaction and stream restoration. Native controller
policy checks exercise release, reconnect, context transitions, neutral input
and bounded motion. Required FreeType/ShaderC/SPVC symbols are checked against
the actual linked archives. Strict native links and independent source-image
reproduction pass. These are PC checks, not physical input/audio/menu results.

The final PKG must pass extraction/hash verification, all15 existing Java17
preflight rows, the new game input bindings, executable/TLS/import checks and
the unchanged account-storage keystone before delivery. Delivery requires a
complete SHA256 readback. A compiler or a normal Home return is not acceptance.

## Authentication and release limitations

The private creator-selected Prism registration remains explicitly identified;
this candidate does not change the saved-login implementation. No permission
for AliLauncher redistribution using that registration has been established.
The AliLauncher-owned registration remains the permanent solution and its
Minecraft Services review remains pending as last reported. No public release
is authorized or produced. Full-clone dependency provenance, corresponding
source distribution, authorized authentication and fresh-hardware acceptance
remain separate public-alpha gates.

## Physical test

Install only the delivered **AliLauncher Dev2.35** upgrade, then select the new
**Minecraft26.3 Vanilla** card. Allow official installation/verification to
finish. Report the last startup stage, whether the white/red Mojang screen and
the real26.3 title appear, controller/keyboard/mouse response and sound. If the
title works, Quit Game and report whether the launcher returns. Do not import,
copy, upgrade or downgrade an existing world. If startup stops progressing for
three minutes, leave it open with FTP enabled for live diagnosis.

No Minecraft26.3 PS4 menu, world, performance, audio, networking, controls or
normal-shutdown pass is claimed until its physical evidence is collected.
