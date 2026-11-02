# Filesystem integration investigation, GPU1.34–1.35

GPU1.33/run2074838 remains the accepted combined PS4 baseline. Native Play is
locked. No Minecraft game process, world, Fabric, JIT or gameplay performance
has been verified.

## Actual1.34 console result

The user reported return home. The complete frozen-input collector rejected
run1838931 with `Minecraft libraries did not complete`. The raw summary records
management19, Java offscreen GL511 and the native GPU window passing, followed
by original dependency mask127/checks37. Logging reports
`java.lang.NoClassDefFoundError`. The preceding initialization failure is not
available in its class-load-only log. The support, Java window/STB/audio and
new NIO fixture were skipped. This is a regression, not a successful NIO test.
The worker joined and `DestroyJavaVM` returned0; the fault file is empty.

Package SHA256:
`b4a7bc2088a93b174e084f71e994686c3b58d56903e7e13753392a5ee9fc165b`.
Build UUID: `3733e909-58bc-408d-8298-37bd60e1d9b9`.
An earlier run1771874 has the same partial results. Neither is reclassified.

Canonical partial evidence: `artifacts/gpu-window-console-1.34-partial.json`.
Original rejected receipt/raw files:
`D:/PS4-Java-Builds/gpu-window-console-1.34/run-20261018T162102445549Z/`.
`native/nio-evidence-v134/record-partial.py` verifies their hashes and derives
the explicitly partial report. It does not fabricate a successful receipt.

## Additional PC coverage

`native/nio-provider-reference-v1/test.py` executes the pinned source-built BSD
filesystem/provider classes and the production filesystem/metadata JNI. Its
Windows-only kernel injection uses real fixture directories and source policy
files. Fifteen Java API assertions and25 native checks pass, including
directory filtering, metadata, missing paths, iterator closure and balanced
open/close counts. No production class bytes are patched. A test subclass
chooses `/fixture` as its directory; the Windows default filesystem stays in
place. This does not execute Orbis kernel calls, channels, target crypto or
Log4j on the target. It has not reproduced or fixed the console regression.
See `artifacts/nio-provider-reference-v1.json`.

`native/nio-diagnostics-v135/test-log.py` executes a deliberate missing-native
initializer on the host and verifies both the first `UnsatisfiedLinkError`
with its method name and the later `NoClassDefFoundError` in the VM log.
This validates the diagnostic option, not the cause of1.34's failure.
See `artifacts/nio-init-log-reference-v135.json`.

## Candidate1.35

This is an investigation build, not a claimed repair. The VM,4,371 JNI
implementations, runtime image, policy files and Java probe JARs are unchanged
from1.34. Only three app translation units are rebuilt for new identities,
diagnostic logging and the narrow independent observation described below.

The class-load log additionally enables `class+init=info,exceptions=info` to
retain the first initialization/native-link failure. It stays a build-specific
file under `/data/ps4java/gpu-probe`; collection is bounded to2MiB. This option
is for the private fixed-input diagnostic with no account/authentication data,
not a setting to carry into a launcher handling credentials.

After the old session chain, NIO is attempted on success or `EPROTO`. The old
error is saved and restored after the observation. A successful NIO observation
therefore cannot turn a failed logging run into a pass. Other error paths keep
their earlier behavior. NIO still executes before VM destruction and uses its
own build/run-specific temporary file. No typing/clicking exercise is needed.

The compiled CFG checker still enforces every old stage's order and a path
through all stages before destruction. It separately permits the independent
NIO observation after an incomplete prefix without advancing that prefix to
the full-success state. The console receiver still requires every previous
result plus mask7/counts7,20,8 and the old audio-before-NIO order for full success.
The109 NIO negative parser/order cases are reused only behind exact AST equality
of the current two NIO validation functions; the new full receiver is also
checked by its837 negative-only schema cases.

Build: `python native/nio-diagnostics-v135/build-session.py`.
The completed build report and versioned sources are immutable. Delivery and
console state must be read from their separate receipts. Do not infer upload
from compilation or console success from a normal return home.

After the user's run, first use `native/nio-evidence-v135/capture.py` to preserve
two-read-stable project logs. It allows up to8MiB for the expanded diagnostic
file, keeping the native-record cap2MiB, and never claims formal success. The
formal receiver's2MiB diagnostic cap is unchanged; any oversized diagnostic
therefore remains an explicit formal collection limitation rather than silently
truncating evidence. The complete76-assertion host workload generated1797037
bytes with the expanded selectors; target volume can differ.

`prepare-tools.py` is a one-time scaffolder with existing-directory guards.
The retained actual delivery tools include subsequent reviewed edits; use those
files directly, not a claim that rerunning the scaffolder reproduces the final
pipeline. The separate delivery receipt binds/freeze-checks their exact bytes.

The user handles every install and launch. FTP is the log/upload channel;
never remotely control the PS4 or repeat the physical keyboard/mouse exercise.

## Verified delivery

`artifacts/gpu-window-delivery-1.35.json` confirms upload and full-file readback
at `/data/pkg/PS4-Java-GPU-Probe-1.35.pkg`,507117568 bytes,SHA256
`adceab5ca253f34d6af712c6dd747d49ecedcab801daa739b58605d1d68e7d45`,
build UUID`98f1d859-8993-4c89-bab6-d0e7b9bf2454`. Console execution is pending.
The source/frozen receipts remain independent of the user's next observation.
The first delivery attempt stopped before upload because its required versioned
handoff document was absent. That local validation record remains preserved;
the complete second attempt passed with the document present. No failed run or
partial transfer is treated as a success.
