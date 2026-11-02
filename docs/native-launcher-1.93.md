# OrbisCraft Launcher 1.93 — repair the 1.92 pre-JVM regression

## Physical evidence

The user reports the Account tab rather than a QR screen. All three archived1.92 starts returned78 before JNI_CreateJavaVM: frontend runs1792756029182639,1792756052183867,1792756067181636. The service log records image0/configuration0/attempted0/create78. The create field is still its initial ENOSYS sentinel: **this is not a JVM creation error or a Microsoft response**. Microsoft was never contacted and no account was restored.

`artifacts/native-launcher-1.92-outcome-v1.json` binds the separate logs, archive receipt and linked executable disassembly. The newly added unconditional getcwd call returns errno before FD admission and VM creation. The actual linked libc implementation returns nullptr and sets78 for the nonempty buffer used by the bootstrap. This is a confirmed introduced regression. 1.92's successful compile and host tests did not exercise the console's unsupported getcwd path.

A separate native Settings action did execute SaveData: module/init/user0, CREATE2 returned0x809f0008, explicit CREATE0, forget0. This demonstrates dedicated container creation only. Token storage, refresh and cold-start restoration did not run and remain unverified. No private account or SaveData payloads were collected.

## Repair

1. Remove the bootstrap's fatal getcwd call and the game ticket path's chdir requirement. No fake OS working-directory success is returned, and the engine libc/HotSpot archives are not altered.
2. Supply an explicit absolute Java directory policy before VM initialization: frontend `/data/ps4java/launcher/v1`; game `/data/ps4java/launcher/v1/instances/<validated-id>/game`.
3. Select the game anchor only after ticket, selected ID, active lock and checked instance metadata agree. Reject invalid IDs and a second different selection in the same process. This preserves the fresh-process JVM lifecycle.
4. Configure both Ps4jvmPropertiesConfig.working_directory and -Duser.dir from the same policy. Retain -Dsun.nio.fs.chdirAllowed=true so NIO resolves relative paths against that anchor without requiring native getcwd. Existing absolute game, assets, mods and storage paths remain checked.
5. Preserve1.92's guarded soft FD limit policy/census, real Modrinth Install/Square correction, SaveData API logging and bounded dedicated-container creation retry. These could not be physically exercised during1.92 account startup.

The anchor is an application path policy, not a full POSIX cwd implementation. Some legacy native java.io operations on raw relative paths may still need explicit adaptation; do not claim all such operations are now supported or silently redirect other applications' paths. A warning such as Lithium config-directory creation must be evaluated from the next real game run.

## Storage-preference interoperability repaired in the same candidate

Code audit found a second, latent startup defect: native Settings writes `mode=platform`, but Java SessionPolicy accepted only memory/password-vault. NativeAccountUi construction could therefore fail before a QR after the boot regression was removed. This was found in source; the three physical1.92 starts never reached that constructor.

The Java policy now accepts the native platform preference and defaults to platform remembrance, matching the native default. It distinguishes OS SaveData from an explicitly selected legacy password vault. If platform storage is unavailable, QR login can continue memory-only without prompting for a new vault password. Explicit legacy vault selection is retained. Tests execute the actual NativeAccountUi constructor and session-choice dispatch under missing/platform/memory/vault/malformed preference fixtures, including the exact native `mode=platform` value. Physical saved-session restoration is still pending.

Local build-v1/package-v1 were superseded before upload to bundle this defect too. Final build-v2/package-v2 are the only delivery candidate; scoped final checks are v3. No separate PS4 installation was requested for the local candidates.

## Verification

| Area | Result |
|---|---|
| Physical1.92 regression | Confirmed: three starts, error78 before Java/auth |
| Native regression fixture | Exact old option snippet reproduces78 with an unsupported getcwd double; actual replacement succeeds without it |
| Directory selection | Actual native policy rejects traversal/separators/invalid IDs and cross-instance reselection |
| Boot integration | No getcwd/chdir in generated bootstrap or game selection; explicit config and VM option match; NIO resolution flag retained |
| Auth/UI/install/rollback | Final Java and native core PC reference tests pass; physical regression test pending |
| Fabric | Actual final compiled classes are first on PC Knot/Mixin/Safe Mode test classpath; no Minecraft Main/gameplay/controller pass inferred |
| Engine preservation | Same proven VM/image and GPU/audio/native archive hashes; no heap/JIT/renderer rewrite |
| Saved login | Container creation physically observed in1.92 Settings; actual saved-session restoration still pending |

Primary receipts: native-launcher-build-1.93-v2.json, native-launcher-review-1.93-v3.json, launcher-directory-reference-1.93-v2.json, launcher-boot-integration-1.93-v3.json, native-auth-bindings-1.93-v3.json, native-launcher-preservation-1.93-v3.json, native-fabric-combined-reference-1.93-v3.json and launcher-core-actions-reference-1.93-v2.json, all under artifacts/.

## Delivery and next physical gate

Native title PSJV00004; `/data/pkg/OrbisCraft-Launcher-1.93.pkg`. Package receipt-v2 and delivery receipt-v1 bind exact bytes and full-file FTP SHA256 readback. No PS4 install, launch or remote controller use is automated. Existing instances/worlds and standalone rescue PSJV00003 remain untouched.

Install only1.93 manually. First verify QR/account startup and report any exact error. If sign-in succeeds, quit/reopen to check restoration; then select Fabric with Safe Mode OFF and report the furthest stage/error. No reset or new-world exercise is needed before that gate. Leave FTP enabled and retain any failure screen; do not share device codes, passwords or tokens. Fabric gameplay and saved login remain pending until the logs show them.

Source: native/launcher-v193/. Build with build.py v2, then run the directory, boot, auth, core, install, storage, FD, preservation and limited Fabric references before package.py/deliver.py/finalize.py. Receipts reject overwrites. The full historical runtime has partial builder provenance; no clean-public-build or public redistribution claim is made. No proprietary Minecraft game files or private registration configuration belong in this package.
