# GPU 1.46 verified delivery

GPU 1.46 is uploaded to `192.168.1.18:2121` at
`/data/pkg/PS4-Java-GPU-Probe-1.46.pkg`. Full-file FTP readback matches the
validated local package. Console execution is pending; the user installs and
launches it manually, with no keyboard/mouse exercise or remote control.

- Application: PS4 Java GPU Probe / PSJV00003 / version 1.46.
- Build: `8d3985a1-dc52-4355-866a-3095aea5fcac`.
- Package: 582680576 bytes, SHA256
  `54b0b4b88d7081fb37643912140542bf02b3e00226a24a307585ffcb2c021aca`.
- [Delivery receipt](../artifacts/gpu-window-delivery-1.46.json).
- [Pending-console progress](../artifacts/launcher-progress-entry-1.46-delivered.json).
- [Heap profile and PC checks](native-heap128-v1.md).
- [Preserved 1.45 failure](native-minecraft-entry-1.45-console-rejection.md).

The selected `stage-v2.py` completed successfully. It freshly verified 22881
package inputs, 21285 session source inputs and 467 extracted payload files
(466 byte matches and one structured SFO match). There are 58 runtime files,
4424 JNI mappings, 8848 verified pointer relocations and 1187 receipt-schema
checks. The preservation index contains 26287 files, including 25212 reused
copies admitted only after fresh hashing. Index SHA256:
`55bbc1460a2552fa53fa210f4f08eafa51cf1081da1d7fa5678ccd64c20892eb`.
Delivery output:
`D:/PS4-Java-Builds/gpu-window-delivery-1.46/run-20261019T202632260398Z`.

The dedicated Zero VM and bootstrap now agree on Xmx128m/MaxRAM256m. Only two
of 510 VM members change; the other 508 remain byte-preserved. The full 128 MiB
mapping audit remains mandatory. Actual old/new startup bodies pass 128 host
checks, the production mapping body passes 39 Windows checks through 128 MiB,
and the option-contract test rejects 21 drifts. Final-ELF disassembly also
confirms the heap/RAM comparisons and mapping request/ceiling. These are PC
results, not proof of native 128 MiB startup.

The external official client remains separately verified at
`/data/ps4java/runtime-validation/minecraft-1.20.1-client.jar`; it is not in
the PKG. The unchanged fixture checks the actual Minecraft entry point only
through its required-argument rejection, without credentials or world arguments.

After the manual run, use `native/heap128-evidence-v146/capture.py` to preserve
the version-specific records. Collect a formal receipt with
`native/gpu/window-delivery-v146/record.py --host 192.168.1.18 --port 2121 --run RUN`.
Add `--normal-exit-confirmed` only after the user's report. Only a fully passed
receipt may be supplied to `native/heap128-evidence-v146/record-success.py`.
That derivation additionally requires runtime gates 1 through 10 before
recording native 128 MiB startup/mapping success. A home return alone is not
a Java or Minecraft pass.

The accepted baseline remains 1.44/run2146025. Native Play, actual game/world/
Fabric startup, JIT, shader packs, gameplay performance and repeated stability
remain unverified. The VM is HotSpot Zero without C1/C2. Historical source
provenance and private dependency-license limits remain; this delivery does
not establish a clean reproducible public build or public binary readiness.
