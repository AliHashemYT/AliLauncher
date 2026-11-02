# AliLauncher 2.31 — repair Play error 92

By **AliHashemYT** — https://www.youtube.com/@AliHashemYT

## Physical 2.30 failure

The user's Play failure is a controlled native preflight rejection, **EPROTO / 92**, before Minecraft's Java entry point is invoked. Two independently archived attempts (`v227-1793530515199988` and `v227-1793530984200829`) show successful JVM creation, `Minecraft input 13 preflight failed code 92`, normal `DestroyJavaVM`, and worker completion with code 92. No native fault was recorded in these attempts. This diagnosis does not explain unrelated historical crashes.

Input 13 is `/app0/runtime/ps4-real-minecraft-launch.jar`. The 2.27 native session object expects **357724 bytes**, SHA-256 `086fd66dd5183db2166bd64b3b0fdb275a15fd0eea004b2aa201ace7160f7b14`. The 2.28–2.30 packages contain the updated launcher-services bridge, **368383 bytes**, SHA-256 `2a3f3bb6d6f0d99310da2690e21860f4435bf92ec226c867c06629ad83569219`. The UI builders reused the old `session.o` without refreshing its input contract. Prior UI/crypto/extracted-file tests did not catch this relationship. The integrity check correctly rejected the mismatched contract; it is retained.

Archived evidence: `artifacts/alilauncher-failure-2.30.json`, with separate traces and receipts under `G:/OrbisCraft-Builds/alilauncher-console-2.30/run-20261101T110525668378Z`. One growing supplementary trace could not be captured with a stable size; it is not treated as a complete snapshot.

## Repair

`native/launcher-v231/launch_contract.py` generates the entire 15-input native preflight table against the actual, hash-verified payload map. Only input 13 changes. The session implementation is copied byte-for-byte from the archived 2.27 source and recompiled with this generated table. `build_ali.py` replaces its object in the actual linked PS4 executable. All 191 Java/runtime payloads, including the already-delivered bridge JAR, remain unchanged from 2.30. No authentication bypass or disabled integrity check is introduced.

The 2.30 overlap fixes, visible arrow, DS4 touchpad support and 20% lower pointer sensitivity are retained. Existing C1/JVM, Mesa/Zink/RADV, audio, multiplayer, Fabric/Controlify and legacy adapters are retained. Same title ID, content ID, account keystone and data paths. This update does not migrate, reset or modify console instances, artwork, accounts or saves. The standalone rescue app and previous PKGs remain available.

## Verification and limits

The PC preflight reference executes the **actual native bounded SHA-256/length checker** against real package inputs. It must reproduce the stale-contract rejection at input 13, pass all 15 corrected inputs, and reject same-size corruption, truncation, oversize data, missing files and tampering with another input. Restoring the originals must pass again. The UI geometry, native input/store tests and Java content/service regressions are also retained.

Packaging verifies the generated contract against the staged files and then the independently extracted final PKG, checks the linked executable for the updated digest and absence of the obsolete digest, verifies crypto/SELF/ELF/TLS structure and every extracted payload, and preserves the account keystone. Receipts record actual results. PC checks do not prove successful Minecraft launch or gameplay on this new physical PS4 build.

```powershell
python -X utf8 native/launcher-v231/verify_ali.py
python -X utf8 native/launcher-v231/build_ali.py
python -X utf8 native/launcher-v231/package_ali.py
python -X utf8 native/launcher-v231/deliver_ali.py
```

Receipts: `artifacts/alilauncher-{reference,build,package,delivery}-2.31.json`. New sources are separate from frozen 2.30. This remains a private development package with inherited whole-runtime provenance limitations, not a public-release readiness claim.

## Physical test

Install only `/data/pkg/AliLauncher-2.31.pkg`. Select your previously working instance and press Play. Confirm Minecraft reaches its title without error 92. Open its existing matching-version world briefly, check controls/audio, then Save and Quit and Quit Game to verify return to the launcher. Do not reset worlds or open a newer world with Minecraft 1.8.9. If it fails, leave the error visible and FTP enabled for separate log collection. No resolution exercise or fresh world generation is required.

## Actual delivery

`/data/pkg/AliLauncher-2.31.pkg`, **972292096 bytes**, SHA-256 `5bb5c01c0549053e2f21b6c754c2475f8dc956b4fff23ec8bb22c07897965446`. Complete FTP readback verified at `192.168.1.15:2121`; not installed or launched by the agent. All **3547 extracted payloads** passed, including all 15 native game-preflight inputs. Physical PS4 repair remains pending the user test.
