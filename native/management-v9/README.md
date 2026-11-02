# GPU1.28 session/pipeline handover

Scripts prepared only. No compilation, package build, FTP operation or console
control was performed by the pipeline preparation agent. Frozen v127 inputs,
reports and source folders were not modified.

Prerequisites are the completed artifacts/java-management-image-v2.json and
artifacts/hotspot-management-vm-v8.json. The v9 builder derives its session from
the actual v127 report, retains the509-member enabled VM and4340 JNI entries,
changes the outer image preflight and actual runtime binding, and adds one
class-load log option. DisableAttachMechanism is already present and is checked
exactly once. No new signal hook is added.

Run from H:/JAVA PS4, in this order, after reviewing completed image/v8 reports:

```powershell
python native/management-image-v2/build.py
python native/management-v8/build-vm.py
python native/management-v9/build-session.py
python native/gpu/audio-v128/test-link.py
python native/gpu/audio-v128/test-scoped-link.py
python native/gpu/audio-v128/test-input-link.py
python native/gpu/audio-v128/test-dispatch-link.py
python native/gpu/audio-v128/test-startup-link.py
python native/gpu/audio-v128/test-tls.py
python native/gpu/audio-v128/test-shutdown.py
python native/gpu/stb-runtime-v128/test-session-link.py
python native/gpu/window-delivery-v128/schema-reference.py
python native/gpu/window-delivery-v128/test-freeze.py
python native/gpu/window-delivery-v128/package.py
python native/gpu/window-delivery-v128/stage.py --validate-only
python native/gpu/window-delivery-v128/stage.py --upload --host 192.168.1.18 --port 2121
```

Do not rerun completed immutable build steps merely because their commands are
listed. Check status and exact output bindings first. Independent fresh binary
checks can run together after the new session finishes; package/stage/upload
are sequential and FTP must stay serial.

After the user manually installs/runs the verified package, discover the exact
new v128 run ID and collect it using the matching observation flag:

```powershell
python native/gpu/window-delivery-v128/record.py --host 192.168.1.18 --port 2121 --run ACTUAL_RUN_ID --normal-exit-confirmed
```

Use --crash-confirmed instead if that is the user's report. Diagnostic log path
is /data/ps4java/gpu-probe/v128-BUILD_UUID-class-load.log, where BUILD_UUID is the
session build ID. It is copied into delivery metadata and verified against the
package. The optional collector cap is2MiB; the log is build-level evidence,
not a per-run identity header. Missing/oversized/unstable diagnostic output does
not satisfy or weaken strict success checks.

The new stage gate expects docs/native-gpu-stb-1.28.md and the v128 README.
It preserves all prior software-fallback, ownership, lifecycle, import,
malformed-receipt, canary and provenance checks. The old management-build-v1
image remains historical evidence; only the corrected image-v2 payload may be
packaged as runtime/lib/modules by this candidate.
