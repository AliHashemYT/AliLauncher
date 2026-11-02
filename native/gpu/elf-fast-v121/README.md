# Bounded ELF names for new GPU 1.21 tools

`elf_fast.py` preserves the inherited parser's output and validations while
replacing repeated suffix copies with `bytes.find(NUL, start)` followed by a
slice containing only the name. The frozen 1.20 and v107 implementations are
read-only references and are never patched on disk or in their classes.

In a **new 1.21** packager, load this module by path, define `PackageBuild`, then
call `elf_fast.install_package_class(PackageBuild)` before creating a builder.
Bind `elf_fast.__file__` with the builder's ordinary `bind()` too. The installer
overrides that class's `source_elf_tables` and `private_validator`. The latter
retains the existing generated validator's checks, its proven-empty-fini
exception, and module adaptation. It embeds the bounded helper before the new
validator is first written and hash bound. Its resulting output is standalone.

For a **new 1.21** stage validator that exec-loads a generated legacy validator,
call `elf_fast.install_validator(validator)` immediately after `exec`, before
calling `audit_lifecycle`. This override is in memory only. The already-fast
standalone 1.21 validator also works without this call. If supplied,
`source_text=` accepts the complete validator or its lifecycle definition.

All source anchors must match exactly once; unexpected algorithm changes fail
closed. Installation does not remove checks or cache input across validation
calls. The package installer rejects target classes whose initializer does not
belong to a module declaring `VERSION = '1.21'`.

Compatibility details intentionally preserved:

- Table parsing uses strict ASCII, lifecycle parsing uses replacement ASCII.
- A missing NUL still consumes the suffix to its end. No new terminator rule is
  added. Empty names and duplicate-name last-write-wins behavior are unchanged.
- Source-table name offsets at/past the end still decode to empty strings.
  Lifecycle's existing `name < len(table)` check still rejects these offsets.
- Python slice semantics, including negative, huge, and Boolean integer offsets,
  are retained by the helper. Real ELF name offsets remain unsigned32 values.
- Every existing header, section, symbol-entry, relocation, lifecycle-range,
  bounds, integer, and encoding condition stays in the original source body.

Run `python native/gpu/elf-fast-v121/test_elf_fast.py` for small malformed and
encoding cases. Run `python native/gpu/elf-fast-v121/reference.py` for a bound
actual-ELF comparison. The latter attempts one legacy whole-table parse with a
60-second timeout, records its result, checks bounded real-table legacy-name
samples and every raw static/dynamic symbol field against LLVM JSON output,
and compares the entire existing lifecycle/empty-fini proof. A timeout does not
establish whole actual-file legacy equivalence or a measured speedup. Use
`--legacy-timeout-evidence ABSOLUTE_JSON_PATH` to reuse a recorded timeout for
the exact same bound executable instead of repeating the slow parse. Complete
table-schema/value equivalence is checked on the small fixtures. Logs go under
`D:/PS4-Java-Builds/gpu-elf-fast-1.21`; the sole repository evidence artifact is
`artifacts/gpu-elf-fast-reference-1.21.json`. The reference ELF's1.20 identity is
evidence only; no old package/source is modified or rebuilt.
