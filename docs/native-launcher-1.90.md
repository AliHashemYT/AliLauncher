# OrbisCraft 1.90 — restore QR startup after the 1.89 regression

## Physical evidence and exact cause

The user reports the launcher/error screen appears but no QR. Nine separate 1.89 startup attempts are retained in:

`H:/PS4-Java-Builds/native-launcher-console-1.89/all-20261023T102628776065Z/receipt.json`

All nine return `startup_account_result=92`. Their bootstrap logs stop after the LWJGL fixture check; no JVM-create marker, authentication-stage log, game run or SaveData log follows. Outcome receipt: `artifacts/native-launcher-1.89-outcome-v1.json`.

The active runtime archive is traced to the exact consumed `zero-hotspot-primitives.cpp` in `artifacts/minecraft-c1-build-1.72-v2.json`. It contains:

```cpp
const uint64_t pinned_image_bytes = 35736145ULL;
if (expected != pinned_image_bytes || *observed != expected) return EPROTO;
```

1.89's actual packaged Java image is **37,080,716 bytes**. Its outer hash preflight was updated, but the compiled inner size contract was not. Therefore `ps4jvm_configure_zero_runtime` deterministically rejects it with Orbis `EPROTO=92`, before `JNI_CreateJavaVM`, SaveData or any Microsoft HTTP request. This is a local runtime mismatch, not evidence of an account, consent, TLS or Microsoft outage. The original PC JVM-based authentication tests did not exercise this compiled Orbis startup guard.

## Repair

- Update exactly that size constant to the validated image's size. Recompile and replace only `zero-hotspot-primitives.o` in a new archive; compare every other member's actual extracted bytes. No C1 algorithms, GC, memory permissions, heap limits, graphics or audio code is changed. Outer SHA256, header checks, exact size checks, mapping/fstat/close checks remain enabled.
- Fix a second source defect: NativeAccountUi had nine native methods but registered only eight, leaving `abortToLauncher()` unbound. All three account JNI tables now derive their count from the array. A new check compares real compiled Java method descriptors with the actual C++ registered names/descriptors/count expressions; it also detects the old missing binding.
- Record numeric bootstrap return/image/configuration/create results. The native frontend distinguishes a runtime startup failure from an actual attempted Microsoft sign-in. No account details or exception bodies are added to logs.

The 1.89 source-built SQL/JNDI/DNS/compiler modules, strict HTTPS, private external app-ID configuration, upstream Controlify, native GPU, sound, LAN code, 2 GiB adapter, isolated instances and existing worlds are retained. No proprietary game client/assets or custom controller mod is added. The separate rescue app remains untouched.

## Tests and limits

| Check | Result |
|---|---|
| Exact old native image-validator body against the new size | Reproduces error92 before opening the image |
| Corrected native validator body | Passes header/read-only map checks; wrong size, corrupt header and map failure still fail; descriptors close |
| Runtime archive comparison | Only the size-contract object changes; other members byte-identical |
| Java/C++ JNI binding comparison | All account tables match; old omitted abort binding is detected |
| Account, capability, vault/refresh, install/rollback fixtures | PC pass |
| Native input fixtures, Netty/DNS and genuine restricted-module Fabric transforms | PC pass; no new physical result |
| QR and Microsoft sign-in in 1.90 | Awaiting physical PS4 test |
| Saved-login persistence, outbound server joining and Fabric gameplay | Still awaiting physical tests; 1.89 failed before reaching them |

Primary receipts: `runtime-image-contract-1.90-v1.json`, `runtime-image-contract-reference-1.90-v1.json`, `runtime-image-contract-integration-1.90-v1.json`, `native-auth-bindings-1.90-v1.json`, `native-launcher-build-1.90-v1.json`, `native-launcher-review-1.90-v1.json`, `native-launcher-preservation-1.90-v1.json`.

Saved-login security and platform limitations remain as documented in [1.89](native-launcher-1.89.md): app/user-scoped OS SaveData encryption at rest, no plaintext fallback, no claim of protection against privileged jailbreak access. Its physical availability is unverified because the failed 1.89 never invoked it.

## Focused physical test

Install only `/data/pkg/OrbisCraft-Launcher-1.90.pkg`, then open the launcher. Report whether the QR appears, sign-in completes or a specific error/stage remains. Keep FTP enabled. No world reset, gameplay exercise or new consent to a differently named Microsoft application is required. Do not send passwords, tokens or device codes.

If sign-in succeeds, close/reopen once to check saved-login behavior. Fabric and outbound multiplayer tests follow after startup is confirmed; do not label those complete from these PC checks.

Build order is in `native/launcher-v190/README.md`. Historical source provenance remains partial; this private package is not a clean public redistribution claim. Frozen earlier sources/builds remain available for rollback.

The integration gate also checks the final link map: the corrected archive supplies the runtime guard, its inner pin matches the outer header, and both match the exact packaged image SHA/size. This closes the gap missed in1.89.

## Validated package

UUID: `f5354994-1a44-4924-8ac7-768997d8bdd9`.
Local PKG: `H:/PS4-Java-Builds/native-launcher-package-1.90/run-20261023T103516363302Z/IV0000-PSJV00004_00-ORBISCRAFT000000.pkg`.
Bytes: 764936192; extracted payloads verified: 1414.
SHA256: `c3d9b182a8cd5bfe7e8e1e63d6baa2bd55f5eb06d3e43ef8d7b413e94d048ed7`.
Package crypto, strict SELF/TLS/lifecycle checks and extracted bytes pass.
FTP destination `/data/pkg/OrbisCraft-Launcher-1.90.pkg`; only delivery receipt confirms complete full-file readback, not this structural validation.

FTP full-file SHA256 readback completed: 764936192 bytes, matching the validated package. No installation or console control performed. Receipt: `artifacts/native-launcher-delivery-1.90-v1.json`.
