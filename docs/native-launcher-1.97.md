# OrbisCraft Launcher 1.97 — repair the Fabric VM startup gate

## Physical 1.96 evidence

All whitelisted runs were archived separately in `H:/PS4-Java-Builds/native-launcher-console-1.96/all-20261023T165958271731Z/receipt.json`. Sanitized diagnosis: `artifacts/native-launcher-1.96-outcome-v1.json`.

Failed Fabric run **1792774523305694** reaches VM runtime gates1 and2, then `JNI_CreateJavaVM` returns **-1**, with no VM/environment and no Java execution. Native fault output is empty. Heap admission succeeds, largest free direct span is4,697,554,944bytes, and no game direct-heap allocation occurs. This is not evidence of another exhausted Java heap, a controller-mod crash or a GPU fault.

The exact consumed `os::init_2()` implementation requires compressed-class-space16MiB and maximum metaspace128MiB. The 1.96 bootstrap requests64/192MiB for Fabric. This mismatch returns JNI_ERR at gate2 before Java starts. The native log does not persist `limits_code`; the diagnosis combines its gate2/JNI_ERR evidence with the exact consumed source predicate, now reproduced by an executable extracted-guard test. The 1.96 checks missed this compiled VM constraint. A separate Vanilla run exits0; it does not demonstrate Fabric startup.

The earlier 1.95 `OutOfMemoryError: Compressed class space` remains real. Reverting everything to16MiB would restore startup while reintroducing that limit, so 1.97 updates the bounded VM guard to match the intended Fabric policy.

## Controller and default pack

A read-only console profile inventory is preserved at `H:/PS4-Java-Builds/native-launcher-console-1.96/profiles-20261023T170251118417Z/profiles.json`. The physical FO profile contains **49 enabled JARs**, including authentic **Controlify-1.6.0+1.20.jar**. The pack's exact upstream version is Fabulously Optimized5.2.8 for Minecraft1.20.1, Modrinth project1KVo5zza/versionLpdvzsNf. The original byte hash and pack source are retained in `artifacts/fabulously-optimized-seed-1.96-v1.json`.

The FO marker is used to sort that profile first; native startup selects index0. Create Profile defaults to the FO template. This is already a real pack with Controlify, not Vanilla renamed to Fabric. Existing profiles, saves and mod choices are preserved; the update does not forcibly re-enable user-disabled mods or inject another controller mod. No world is automatically copied into FO. Controlify loading and physical input are still unverified for this pack because its failed run never entered Java.

The existing Orbis-adapted Fabric loader0.16.14 is retained instead of the pack's upstream0.14.22, explicitly recorded as an experimental PS4 adaptation. The default remains experimental; no claim of upstream PS4 support or measured FPS improvement.

## Source changes

- `native/launcher-v197/core/vm_metadata_policy.h`: permits exactly paired metadata limits16/128MiB and64/192MiB. It is not an arbitrary upper-bound bypass.
- `build_vm_policy.py`: starts from the exact working C1 VM source/archive, changes only the metadata acceptance predicate and its explanatory warning in `zero-hotspot-primitives.cpp`, and compiles that unit with the original Orbis flags. Only `zero-hotspot-primitives.o` changes; all **567 other VM archive members** have matching content hashes, including compiler/GC/threading implementations. Boot image and GPU/audio/network libraries remain unchanged.
- Existing guards remain required: explicit flags, selected heap/MaxRAM, initial-heap bound, SerialGC, reduced signal usage, no NUMA/large pages/MaxFDLimit/exit-hook registration or alternate heap mapping. Heap remains2GiB, code cache64MiB; Fabric native admission still budgets an additional112MiB for metadata.
- `build.py` links the new audited VM archive and records the policy receipt separately from the unchanged external HTTP/module policy. Corresponding current and previous VM sources and the new header accompany the PKG.
- Preservation, boot, metadata, HTTP, resource and package checks now verify the intentional single-member VM change rather than incorrectly asserting the entire archive is unchanged. Package audit also requires genuine enabled Controlify metadata in the exact FO seed.

The native My Modpacks/profile/Content/Add Content UI from1.96 is retained; no further navigation rewrite. No custom controller mod, authentication workaround, TLS relaxation, save migration, worldgen optimization or unrelated feature is added.

## Verification

| Check | Result / boundary |
|---|---|
| Exact old/new VM guard | PC executes bodies extracted from actual consumed sources: old64/192 fails; new64/192 and old16/128 pass; invalid pairs, omitted flags and unsafe configurations fail.16 cases. |
| Actual Orbis member | Cross-compiles; strict final link; one changed member/567 retained by archive content hashes. Not native execution on PS4 yet. |
| Class metadata | Actual PC HotSpot stress reproduces the old class-space OOM;64MiB holds38,000 generated classes. Not an Orbis memory-capacity pass. |
| UI / isolation | Actual native layout/input/store fixtures execute creation, clone/trash/restore, profile/content actions and preserve a world sentinel. Physical inputs pending. |
| FO / Fabric | Exact upstream49-JAR pack; genuine Knot/Mixin configuration/resources/entrypoint-class resolution pass on PC. Full game initialization, rendering, controller and world compatibility pending PS4. |
| HTTP/authentication | Exact source module HTTP/TLS rejection, account/handoff/storage/rollback regressions checked on PC; prior physical Vanilla/login/server baseline retained. |
| Distribution | Package crypto/extracted bytes, no proprietary Minecraft client/assets, own-app SaveData key and full FTP SHA256 readback required. Not public release readiness. |

Authoritative native build: `artifacts/native-launcher-build-1.97-v3.json`. VM policy-v1, metadata-v2, core UI/directory/preservation-v3, boot/auth/review-v4, combined Fabric-v5, HTTP/resource/input/shared/storage/file-budget-v1. Final package-v3, delivery/handoff-v1 must exist and bind these inputs before treating delivered. Historical whole-runtime source provenance remains partial.

## Physical acceptance

Install only `/data/pkg/OrbisCraft-Launcher-1.97.pkg`, appPSJV00004. The standalone rescuePSJV00003 is untouched. Confirm FO is selected; open Content to see Controlify. Set Safe Mode OFF, then launch FO. Report its first error or furthest title/controller/world stage. If a disposable world opens, check controller/audio, Save and Quit and Quit Game; do not reset/move original saves. Keep FTP192.168.1.18:2121 enabled and leave failures for separate-session collection. No remote PS4 control or credential collection.
