# OrbisCraft Launcher 2.25 — legacy DS4 trigger and calibration repair

Target: native base PS4 FW 11.00. This is a focused repair for the existing Minecraft 1.8.9 Controller / Forge / OptiFine / genuine Joypad profile. It retains the 2.24 networking-class-loader repair and existing saves. Physical 2.25 verification is pending.

## Actual 2.24 result

Read-only FTP collected 30 files with no errors into `G:/OrbisCraft-Builds/native-launcher-console-2.24/all-20261031T173430953671Z`. Run `1793467600219770` reached an actual client world/player. The previous JNDI failure is absent.

The terminal error is `IllegalArgumentException: dead zone` from our `Controllers$Pad.setDeadZone`, called by genuine `ControllerUtils.autoCalibrateAxis` and `JoypadCalibrationList.actionPerformed`. The auto-calibration measured magnitude 1.0 and requested 1.15. Minecraft's crash-report path requested exit -1; the recorded GPU allocation failure count is zero.

A separate read-only copy of only this instance's Joypad configuration confirmed no custom bindings, no saved dead zones, and no single-direction override. No credentials/vault were retrieved. Original config is unchanged on the PS4.

The exact 0.21 release JAR differs from the later source branch: its generic attack and use both default to a combined trigger axis 4, with attack threshold -0.7 and use +0.7. Our split GLFW trigger adapter put released L2=-1 in that slot. The ordinary released state therefore qualified as held attack.

Evidence: `artifacts/native-launcher-2.24-outcome-v2.json`. Original per-run logs and configuration receipt remain archived; older outcome-v1 is superseded on the precise combined-axis explanation.

## Actual changes

- `native/legacy-controller-v225/backend/.../LegacyGamepad.java`: only the legacy Joypad-facing facade converts native GLFW -1..+1 triggers to zero-rest LT positive / RT negative. Disconnect and invalid native samples become neutral. One reusable native snapshot per presented frame and throttled discovery remain intact. Modern GLFW/Controlify polling is unchanged.
- `native/legacy-controller-v225/facade/.../Controllers.java`: accepts finite dead zones above 1 and below 0, matching the storage behavior of [LWJGL's JInputController](https://github.com/LWJGL/lwjgl/blob/master/src/java/org/lwjgl/input/JInputController.java). This covers auto, clear, increment and decrement operations without throwing. Nonfinite values remain rejected.
- `native/legacy-runtime-v225/LegacyForgePatches.java`: a hash-pinned, one-instruction platform adaptation selects split RT axis 5 for the actual released mod's default attack. The genuine subsequent saved-settings load still runs, so user custom bindings retain precedence. Original JAR stays byte-identical; this is not a replacement controller mod.

The pinned ControllerSettings input class SHA-256 is `1edb407f7705bdb001ec0620f58054e8c660b00aa120d485110b8922f4840196`. The adapter also requires exactly one matching default-axis instruction. An unknown release fails validation rather than being silently transformed.

All native JVM/C1/GPU/audio/network archives are retained. Modern FO49/Controlify, standalone Vanilla/OptiFine, account handling, 1080p, default instance, original saves and rescue remain untouched. Legacy heap remains 1536 MiB; modern heap remains 2048 MiB. No settings file is rewritten for this repair.

A further PC run reproduced the known stop-task race in Forge's `IntegratedServer.func_71263_m`: the client waited in `Futures.getUnchecked` while the server thread had already terminated after saving. The captured thread dump is preserved. `LegacyForgeShutdown` now applies the retained Vanilla repair to that Forge path: wait normally while the owner lives, then complete the original orphan FutureTask only after actual thread termination. It does not skip saves or execute work concurrently with the server. The wrapper is installed after OptiFine replacement so the existing class replacement cannot remove it. A strict one-call binding and a unique Thread-typed owner field are required; unknown layouts fail explicitly.

## Tests and limits

| Check | Result | Evidence |
|---|---|---|
| Old released-trigger/attack and calibration failure | Reproduced on PC using actual delivered 2.24 adapter | `launcher-controller-contract-2.25-v3.json` |
| New trigger neutrality, release, disconnect and calibration range | PC passed | Same old/fixed comparison; current controller API fixture |
| Genuine calibration menu: all six axes, fully held and released, auto/clear/decrease/increase/save/close | PC passed | `REAL_CALIBRATION_UI ... PASS` |
| Genuine Joypad default R2 attack and L2 use: press/release, both held together, unplug/reconnect | PC passed with synthetic native controller boundary | `GENUINE_JOYPAD_R2_L2_PRESS_RELEASE_DUAL_UNPLUG_RECONNECT_PASS` |
| Genuine Forge/M5/Joypad world creation, save/reopen and normal quit | PC passed | Host `run-20261031T180033563425Z`, exit 0, zero assertion failures |
| Actual Orbis JNDI module mapping and sparse desktop restrictions | PC passed | Same game test plus naming regression |
| PS4 DS4 controls/settings with 2.25 | Pending physical test | Manual test below |
| PS4 speedup / sustained stability | Unmeasured | No performance claim |

The first unshipped 2.25 candidate exposed the released mod's combined-axis assumption. Its host test also showed that Minecraft FutureTask can log assertion failures while the game exits 0. That result was explicitly rejected (`launcher-controller-rejected-reference-2.25-v1.json`). The fixture now fails on assertion output and requires calibration/input markers in addition to two world entries. Input steps wait for the prior render-thread task to complete and actual frames to pass, so a stalled frame cannot batch press/check/release into one tick. Final revision is v4; earlier v2 investigation receipts are not delivery evidence.

The final PC log still records 11 late world-packet task NullPointerExceptions after Save/Quit begins. They did not prevent saving, reopening or exit 0. They are retained in the log and are not claimed fixed or hidden by the controller pass. No controller assertion/calibration error occurred. Windows rendering and null OpenAL are used in the host fixture; this does not prove PS4 graphics/audio behavior.

## Delivery and reproducibility

Build ID: a5412f90-3231-4de4-acf8-34bda006c536.
Current source folders: `native/launcher-v225`, `native/legacy-runtime-v225`, `native/legacy-controller-v225`.
Current build/package/delivery revision: `2.25-v4`; input and controller proofs also have their separately named v1/v2 receipts.

The native build consumes the hash-bound existing engine and community dependencies; no clean whole-engine reproducibility claim is made. Build/package/preservation receipts identify all consumed files. Historical 2.24 sources and packages remain frozen for rollback.

Expected manual-install path: `/data/pkg/OrbisCraft-Launcher-2.25.pkg`. Full package SHA-256 readback must be recorded in `native-launcher-delivery-2.25-v4.json` before a delivery claim. No original Joypad, OptiFine or Minecraft JAR is bundled.

## Focused physical test

Select the existing Minecraft 1.8.9 Controller test world. Leave triggers untouched initially: it should not keep destroying blocks. Hold/release R2, hold/release L2, then try both together. Open Joypad calibration/settings and try Auto, clear and +/-; calibrate at rest before saving to avoid intentionally disabling an axis. Close settings and check controls/audio, then Save and Quit, reopen once and Quit Game. No world reset, new generation or resolution exercise. Do not open 1.20.1 saves in 1.8.9. Leave a failure visible with FTP enabled for separate log collection.
