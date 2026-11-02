# 1.52 delivery metadata and checker corrections

The compiled 1.52 candidate and its package are unchanged by these corrections.
PKG size is 602800128 bytes, SHA-256
`0812098bf111397a2c0326480819408c93170ce518980fc983d6034e3e7948df`.
Build UUID is `6f662b48-b947-4746-9bcf-d81c081c157d`.

The completed package report has the correct authoritative per-file map of
60 runtime payloads. Its external runtimeLayout summary inherited the older
hardcoded count59. That summary is absent from the embedded PKG metadata.
`artifacts/gpu-runtime-inventory-1.52-erratum.json` qualifies the field as60;
every file in both actual staged and extracted trees matches its compiled
binding. The original report is preserved. The initial independent inventory
checker used the wrong extraction root and stopped before producing a report.
Its new v2 uses the actual PkgTool `extracted/uroot/runtime` location; both
attempts and the exact path correction are retained.

The first stage-v2 run also inherited a count59 guard and rejected the actual
60-file set before freeze, FTP connection or upload. Its script and failure
record remain preserved. The selected replacement is now
`native/gpu/window-delivery-v152/stage-v3.py`, with `ec_gates-v2.py`.
`artifacts/ec-runtime-count-stage-correction-v1.json` binds this change.
The new checker requires exactly60 targets and retains all previous source,
package, runtime, lifecycle and component checks. It additionally requires the
external count qualification and both full hashed runtime inventories.

The old and new guard expressions were extracted from their actual ASTs and
executed against the actual package target set. The old expression rejects it;
the selected one accepts the complete set and rejects every missing file,
extra file and same-count name mismatch. This produced188 component checks in
`artifacts/ec-payload-guard-reference-v152.json`; no complete positive hardware
receipt was manufactured.

The earlier delivery README and `native-gpu-stb-1.52.md` predate the count failure
and identify stage-v2. This note and the final delivery receipt supersede that
recipe selection; their runtime/test scope otherwise remains unchanged.
Nothing here establishes 1.52 console execution, target EC, TLS, authentication
or gameplay. The final delivery document is created only after successful
validation, preservation, FTP upload and full-file readback.
