# AliLauncher Dev 2.37: genuine OpenJDK inference verifier

AliLauncher — created and maintained by AliHashemYT.

## Physical 2.36 result

The creator reports return to AliLauncher. Read-only FTP collection found game
run `j25-2791062724` and graphics child `sdl-19821730740`, both matching the
delivered build `alilauncher-minecraft263-v236-501b45ef3a644a47`.

- Account capability received: code 0.
- Fresh-instance validation: phase 11, code 0. The 2.35 directory failure is fixed
  on this physical PS4.
- `JNI_CreateJavaVM` returned 0 at 10.558973 seconds (1.994560 seconds inside VM
  creation). The native input hashes and JNI registration passed.
- Actual Minecraft bootstrap began at 10.606279 seconds. The Java stack proves
  `net.minecraft.client.main.Main.main` ran, reaching shared class initialization.
- First Java failure: `java.lang.VerifyError: Could not link verifier`, through
  `ExtraCodecs.lambda$static$15`, `RecordCodecBuilder`, `TranslatableContents`,
  `BrigadierExceptions`, `SharedConstants`, then `Main.main`.
- Process-exit interception recorded code -7 at 15.300049 seconds. Transaction
  release and the public error notice both returned 0. The creator confirms
  return to the launcher. A normal Java main return/DestroyJavaVM was not logged;
  this is not a clean JVM shutdown pass.
- Graphics preparation resolved the GNM entrypoints, but the real presentation
  snapshot has zero submitted/acknowledged frames and dimensions 0x0. No title,
  gameplay, input or sound pass is claimed.

One SIGSEGV observation is in the bounded native fault trace. There is no
retrieved fatal-JVM report identifying it as the cause. The first explicit Java
failure above is the confirmed startup blocker; it must not be replaced with an
unsupported claim about a GPU crash.

## Cause and repair

OpenJDK 25 retains an inference verifier for older classfile formats. HotSpot
loads `VerifyClassForMajorVersion` from its default process handle in a static
VM. The existing Orbis bridge resolves that handle through a strict immutable
registry, but the Java25 game did not link `libverify` or expose this auxiliary
symbol. The client includes genuine JOML 1.10.9 classes with classfile major 46;
using Java25 does not remove the requirement to verify such dependencies.
The exact class requesting inference verification was not named in the2.36 log.

2.37 compiles the unmodified `check_code.c` and `opcodes.in_out` from the pinned
FreeBSD OpenJDK commit `2ec605459248a1a1414271800a5af2431cd2dabe`, checking both
files against its SHA-256-verified upstream archive. Upstream notices remain.
Only a private game bootstrap archive receives the real implementation and a
typed, bounded observation bridge. The existing registry gains one exact
auxiliary lookup. The bridge returns all upstream outcomes unchanged and logs
the first actual entry/return plus at most eight failures, without class data,
account data or per-class synchronous disk writes.

Verification is not disabled. No fake success, changed Minecraft bytecode or
replacement verifier is used. The Java25 VM/image, heap policy, existing JNI,
SDL/GPU/audio/input providers and Java17 account bridge stay unchanged.
The 2.36 directory repair and frontend-only error return are retained.

## Host checks and physical limits

The host harness links the actual upstream C verifier, production registry and
bridge against a real host Java25 VM. It calls this implementation 20 times on
the authentic JOML Vector2f/Vector3f/Quaternionf/Matrix4f classes, including four
concurrent workers. An original invalid major-46 class is rejected by the host
JVM with `-Xverify:all`. Unknown symbols and invalid registry handles fail.
Host-only libjava helper fixtures are not linked into the PS4 executable.

These are PC checks. Correct inference-verifier execution, subsequent startup,
the actual title and presentation must still be verified on the physical PS4.
No 26.3 world, saving, multiplayer, performance or clean-shutdown pass exists.

## Private development workflow

Run `host_test.py`, the repeated preservation checks, then commit validated
source. Run `build.py`, `checks.py`, `package.py` and `deliver.py` from this
revision. Full package extraction, all 15 Java17 preflight inputs, executable
imports/TLS layout, and the unchanged account-storage keystone are checked.
Delivery uses one FTP session, a unique filename and complete SHA-256 readback.
Build trees, binaries and raw console/account logs stay outside Git.

This is a private incremental build using existing local archives and receipts,
not a public alpha or independent fresh-clone build. Authentication ownership
and TLS checks remain required. Permanent AliLauncher Minecraft Services
approval and borrowed-registration distribution permission remain separate.

Install only `/data/pkg/AliLauncher-Dev-2.37.pkg` as an upgrade after delivery is
verified. Select the existing **Minecraft 26.3 Vanilla** profile and Play.
Report Mojang/title, a launcher error/code, Home, or a PS4 error. No world loading
or reset is needed. Leave a failure visible with FTP enabled; if no new stage
appears for three minutes, leave the application open for log collection.
Keep all older worlds in their matching-version instances.
