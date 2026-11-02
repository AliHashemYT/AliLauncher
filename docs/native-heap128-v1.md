# Explicit 128 MiB Zero research profile

The new VM profile is separate from the accepted32MiB diagnostic VM. Its heap
limit is128MiB and it requires explicit MaxRAM256MiB. These are bounded startup
configuration values, not physical or available memory readings. The16MiB
class-space and64MiB metaspace caps, SerialGC, disabled attach/JIT, signal and
stack policy remain unchanged.

Only two of510 archive members change:

- zero-hotspot-primitives.o: heap32->128, RAM policy128->256 and matching warning
- orbis_memory_audit.o: maximum bounded mapping request32->128MiB

The mapping audit still reserves inaccessible pages, commits and writes a
pattern, checks every byte, protects the range, replaces the owned reservation,
recommits and verifies zeroed memory, then releases it. Errors and cleanup remain
mandatory. The VM requires that audit to pass for the full128MiB request before
proceeding. It never skips the existing image, properties, signal, jump or
upstream BSD startup gates. Both verifiers, GC, JMM and all other508 archive
members are byte-preserved; the source Java image and4424-entry JNI table stay
unchanged.

Evidence:

- artifacts/hotspot-heap128-v1.json: actual two-source compilation,510-member
  archive, exact member hash comparison and strict ABI link against the prior
  workload. That temporary link retains the prior RAM option; it is explicitly
  not an executable profile test.
- artifacts/heap128-policy-reference-v1.json:128 checks executing the actual
  old/new startup bodies with injected dependencies. This includes20 RAM/heap
  combinations for each, missing/invalid option caps, image, memory, signal,
  jump, ordering and restoration failures. The actual mapping body also passes
  39 checks with real Windows protection/reset/release, including32/64/128MiB
  ranges and canary/error cases. These do not establish Orbis128MiB behavior.
- artifacts/heap128-session-policy-reference-v1.json: actual1.46 bootstrap
  option literals match the selected VM constants and exact linked archive;
  the1.45 mismatch is detected and21 individual flag drifts are rejected.

GPU1.46 selects the new archive and changes only the bootstrap MaxRAM option,
alongside build/run identity. All1.45 Java/client fixtures and native GPU/input/
audio components remain byte-preserved. Its separate package/console gates must
pass before this larger native profile is accepted. It is not a configurable
game heap, full Minecraft launch, C1/C2 JIT or performance result.

The selected staging revision stage-v2.py uses freeze_latest.py to reuse the
most recent verified1.45 frozen copies. Each matching copy is still freshly
hashed; changed content gets a separate copy. Five local cases verify reuse,
changed-source copying and rejection of tampered bytes, duplicate entries and
changed indexes. This changes preservation work only, not runtime acceptance;
the failed1.45 Java result is never treated as a successful baseline.
