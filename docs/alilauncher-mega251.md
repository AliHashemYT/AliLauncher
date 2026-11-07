# AliLauncher Mega Dev 2.51 — private integration candidate

AliLauncher — created and maintained by AliHashemYT.

This is a private, inherited-archive development build. It is not a public
release, a fresh-clone reproducibility claim or a physically verified C2/game
performance improvement. The playable Java17/C1 runtime stays in place.

## Why 2.50 failed USB testing

The user reports the connected drive is visible in PS4Xplorer. In 27 captured
2.50 scans, native kernel open/read/close succeeded at `/usb0` through `/usb7`,
but each returned only two dot entries. All `/mnt/usbN` native opens returned
ENOENT. FTP sees a different namespace. Empty app placeholders were incorrectly
presented as detected drives. Reading a drive's contents was **not** verified.

2.51 resolves and checks the USB-storage module's init/enumeration/map entry
points, maps only enumerated device IDs, validates the returned mount and then
performs the real kernel checks again. No formatting, raw mounting, kernel
patching or unmapping is performed. Device IDs are opaque, not mount indexes.
Per-call startup markers and complete native codes are retained automatically.
The public ABI reference is shadPS4's `usbd/usbstorage.cpp`; emulator behavior
is not physical PS4 evidence. The independently written policy rejects malformed
or excessive outputs. Empty unmapped placeholders stay in Diagnostics.

Two-pane file operations retain the existing guarded implementation: instance
game directory on the right, USB on the left, explicit copy/paste, recoverable
overwrite backups, restore, folders, rename and USB export. Arbitrary regular
file types are accepted. No world conversion occurs. Limits remain 512MiB/file,
2GiB/operation, 128 selected items, 20,000 entries and 64 directory levels.
Free disk space remains **unknown** on the PS4; it is not shown as zero.

## Actual C2/Parallel GC native work

Reference: CyreneLauncher/orbis-openjdk commit
`82edc43c2020f675d44d133d6f27f5d28e675be9`, OpenJDK17 base
`4393b4c31a406bdf46aea1c092c1828846a5b962`, patch SHA-256
`bffbe23c8af5dcb619b5307316e2e32395bb2181777dbf964b36a1843fc5adef`.

The genuine ADLC generates AMD64 C2 instruction tables. All 640 selected VM
translation units are rebuilt consistently with COMPILER2 and Parallel GC,
including platform/bootstrap sources. No C1-layout object is reused. The only
additional source adaptation guards NMT diagnostic registration when NMT is
disabled. Existing upstream copyright notices are retained.

A strict `--no-undefined` shared native link and SELF conversion pass. Actual
C2 compiler, Parallel collector and JNI exports are present. The bundled
fresh-process driver uses a separately pinned native JRE17 image, replacing
only its JVM with this source build. It does not open worlds or account stores.
It requests a 384MiB test heap, four processors and two Parallel GC workers.
The real Java workload covers arithmetic, implicit divide exceptions, arrays,
object retention, GC and worker threads; the same workload passes on host C2.

**Loading the new module, compiled execution, GC correctness and performance on
PS4 are unverified. C2 is not selected for Minecraft.** Select Settings → Java
runtime status → C2 + Parallel GC and explicitly confirm to run the separate
process. The launcher should return when it finishes. A Home return alone is
not a pass: collection must show Java assertions passed, C2 compilations,
Parallel GC and successful VM destruction.

The original C1 runtime, graphics, audio, networking, controller bridge and
game saves are not replaced by this experiment. C1 vs C2 Minecraft and Serial
vs Parallel GC comparisons remain blocked on native correctness validation.
There are no measured PS4 chunk/FPS gains for 2.51 yet.

## Native runtime downloads and recovery

The native UI can download genuine Java21 and Java25 Orbis archives from the
pinned Cyrene release. A rolling tag is not trusted alone: exact sizes and
SHA-256 values are required. XZ for Java 1.12 (0BSD) is separately pinned.
The common HTTPS transport preserves certificate/hostname validation and
supports verified partial downloads. Extraction checks tar headers, names,
checksums, duplicates and bounded sizes; links/special files are rejected.
Staging is committed only after full extraction/XZ validation and native SELF
checks. Managed corrupted installations can be rebuilt from the verified cache,
with the old directory retained as a repair backup. Instances are unchanged.

These downloads install shared runtime files; they do **not** activate them in
Minecraft. Native loader/JNI/GPU integration remains a separate explicit gate.
Do not describe a completed download as a running Java21/25 game.

## Minecraft26.3 — confirmed latest startup failure

The matching 2.48 run reached JNI_CreateJavaVM at 9.783s and Authlib discovery at
9.836s. DNS completed; JSSE initialization failed in
`JceSecurity.setupJurisdictionPolicies` with nested SecurityExceptions. The
image contained java.security but omitted the standard cryptographic policy
directory. VM destruction returned zero at 11.889s and controlled exit92 was
recorded at 12.084s. Minecraft's entry point was never invoked. This run was
not evidence of a GPU crash.

2.51 restores the six genuine upstream policy files without changing security
classes, providers, trust managers or certificate checks. A disposable real host
Java25 image reproduces the missing-policy failure and then initializes standard
AES256 and JSSE with those files restored. The prior 61 input pins are retained;
the policies, java.security, existing CA store and timezone data extend the
generated contract to 70 inputs. Early boot aliases use that same table.

Actual 26.3 title/gameplay, SDL/input/audio and Vulkan rendering remain unverified
until the repaired client runs on PS4. Existing worlds are never upgraded.

## Evidence and acceptance

Raw console logs, native binaries, packages and local dependency archives stay
outside Git. Sanitized evidence references live under `docs/evidence/`.
Build scripts in `native/launcher-v251/` verify all15 Java17 preflight inputs,
the complete extracted payload, the keystone, additional native images and the
70-input Java25 contract. Delivery uses one FTP session, a unique package name
and complete SHA-256 readback. Nothing is called uploaded before that succeeds.

Physical tests still required: USB contents/manual copy/export, C2 native load
and compiled/GC evidence, Java25 beyond JSSE, and gameplay regression checks.
Forge/NeoForge recovery beyond existing supported versions, safe adjustable GPU
budgets and matched chunk-route benchmarks remain unfinished. No fake controls
or performance claims are substituted for those gaps.

Public alpha remains blocked by clean-install testing, redistribution review
and AliLauncher's Minecraft Services approval. Prism is not a production default.
The private repository, rollback PKGs and all original worlds remain preserved.

## Upstream attribution and corresponding source

OpenJDK/HotSpot and Cyrene's Orbis port remain their upstream authors' work,
under their GPL terms and applicable exceptions. The source build is described
by `native/runtime-next251/build_c2_slice.py`, `build_c2_core.py` and
`build_c2_prx.py`, with exact upstream commits/patch above and the explicit NMT
guard transformation in the recipe. The native archive provenance and legal
notices remain in `runtime-c2/jdk17`. AliLauncher integration/benchmarks are
credited separately to AliHashemYT; no ownership of upstream code is claimed.

XZ for Java: https://tukaani.org/xz/java.html (0BSD, copyright its authors and
contributors). Its notice is at `native/runtime-next251/licenses/XZ-COPYING.txt`.
The frozen C1, LWJGL, Mesa, SDL, driver and other upstream notices remain intact.
