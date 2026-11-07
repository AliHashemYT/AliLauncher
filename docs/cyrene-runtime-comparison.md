# Cyrene comparison and controlled PS4 benchmark

AliLauncher — created and maintained by AliHashemYT.

Source inspection: 2026-11-07. This is a source audit and a benchmark gate, not a demonstrated PS4 speedup. The user's faster-chunk observation was in Cyrene's **latest Vanilla**; its exact version has not been established. It is not evidence of a same-version 1.20.1 comparison.

## Pinned sources and permission boundary

| Component | Inspected revision | Licensing finding |
| --- | --- | --- |
| [CyreneLauncher](https://github.com/CyreneLauncher/CyreneLauncher/tree/04886fd462fa12654f36e22bb3fa1a9b6bf581f8) | `04886fd462fa12654f36e22bb3fa1a9b6bf581f8` | No repository-wide LICENSE/COPYING was found in this checkout. Dependency-specific licenses do not grant permission to copy its original launcher implementation. Inspect ideas; implement independently. |
| [Cyrene Orbis OpenJDK](https://github.com/CyreneLauncher/orbis-openjdk/tree/82edc43c2020f675d44d133d6f27f5d28e675be9) | `82edc43c2020f675d44d133d6f27f5d28e675be9` | Root GPLv2 license; version-specific upstream OpenJDK notices and exceptions still apply. Any reuse must retain notices and fulfill corresponding-source obligations. No source was copied into AliLauncher by this comparison. |
| AliLauncher preserved frontend | `native/launcher-v231` | Frozen. No stable source or runtime binary changed in this audit. |

Cyrene's integration lock pins Mesa `4c1edb141f5e0a6ad4b7603c0e49bda1dcfe7a1e`, LWJGL `ac58aa74a0800eb3c7eb1da87123486c4d25587a`, OpenAL `8de2979e367c486cf636e0bbeafc3bce8c39dc24` and its JDK repository above. A launcher repository alone does not contain all native backend changes. These pins identify what to inspect; they do not prove the user's installed Cyrene package uses those exact components.

## Confirmed differences in source and actual AliLauncher archive

| Area | Cyrene inspected implementation | AliLauncher preserved implementation | Interpretation |
| --- | --- | --- | --- |
| Java 17 compiler | `orbis-openjdk/build.py:76–79`: server build with `compiler2`; Java 17 feature list omits compiler1. | Actual active JVM archive has `share-c1-c1_Compiler.o`, no C2 compiler member. | C2 is a substantial plausible difference for CPU-heavy terrain and meshing, not a settings switch we can safely enable today. |
| GC | Same build recipe includes ParallelGC; `prepare_minecraft.py:475` selects it. | Actual archive has SerialGC `defNewGeneration`, `tenuredGeneration`, `serialHeap`; no `gc-parallel` collector members. `os::init_2` explicitly requires `UseSerialGC`. | Adding `-XX:+UseParallelGC` to an instance would fail rather than accelerate it. A new collector requires a separately built/tested JVM. `parallelCleaning.o` is shared GC support, not proof that ParallelGC is compiled in. |
| Compiler settings | Compiler2 defaults unless configuration changes them; inspected launcher permits extra JVM options with protected launch fields. | Actual compiled `zero_bootstrap_gpu.cpp`: background compilation outside developer mode; one C1 compiler thread; threshold 1000; 64 MiB code cache; no game `CompileOnly` filter. | Some historical inherited receipt fields say background compilation false; the actual compiled option source is authoritative. Do not report stale fields as current behavior. |
| CPUs | JDK patch reads PS4 thread affinity and derives processor count; ActiveProcessorCount remains an override. | Six allowed cores previously observed; preserved launcher experiment reports four Java processors, with independent server/render/mesh/compiler/native workers. | Four reported Java processors does not mean the process executes on only four physical cores. More workers need matched contention/frame tests. |
| Java heap | `LauncherConfig.java:18`: 768–1536 MiB. `LaunchPreparation.java:257–264` uses per-instance Xms=Xmx. | Working 2048 MiB maximum retained; normal initial heap 1024 MiB; 2 MiB Java stacks; full reserved heap is physically backed by the adapter. | Cyrene is not using a larger Java heap. Lower Xms alone does not return AliLauncher's physically backed reservation to graphics. |
| Graphics budget | `LauncherConfig.java:19–24`: arena 1024–2048 MiB, heap+arena cap3072 MiB. | Demand-backed/split-recovery RADV allocation policy, with working 2 GiB Java heap. | Cyrene's cap describes its own allocation scheme, not AliLauncher's total process budget or a safe interchangeable arena size. |
| Graphics path | `launcher/UPDATE.md:5–7`: radeonsi OpenGL and RADV Vulkan; Zink not bundled. | OpenGL→Zink→RADV working hardware path, with higher FPS reported by the user. | Preserve AliLauncher's renderer. Direct radeonsi is a different backend; do not transplant it to explain unrelated server generation without timings. |
| Filesystem | JDK patch explicitly handles Orbis stat layout, user.dir, nonblocking networking and fsync. | Existing validated filesystem and archive pooling; launcher/account transactions use fsync for durability. | No evidence supports deleting world flushes or replacing the filesystem. Correct saved-chunk loading must be measured separately from generation. |
| Runtime distribution | Java21/25 releases installed on demand, with inventories/checksums, libc provenance and independent native dependencies. | Java17 stable runtime and isolated experimental Java25 are built/package-bound. | Downloads need a native ABI/dependency manifest and trusted pinned release, not arbitrary desktop Java archives. Do not advertise Java21 support merely because a download button exists. |

Cyrene's `prepare_minecraft.py:464–475` comments report ParallelGC young pauses of14–30ms versus Serial65–80ms in its development workload. These are **upstream source comments**, not independently verified AliLauncher or matched PS4 results. They justify investigating a separate ParallelGC/C2 runtime, not claiming those numbers apply to our console.

## What existing AliLauncher evidence actually says

The historical physical2.08 analysis is bound by `artifacts/launcher-streaming-analysis-reference-2.14-v1.json` (analysis SHA256 `f28e715da69ebd8889525408dca855f15791a0f8f9f1a7e9ce8912e6962bdda6`). It contains seven sessions, including two2.08 runs. In run `1792824112316456`, cumulative observed CPU time ranks mesh rebuilding123.739s, server world ticks56.138s, chunk deserialization17.180s. These totals overlap and span different threads; they are **not per-chunk latency or proof of a critical path**. That old run also had GPU allocation errors and exit−1. It predates the physically accepted2.14 allocator and cannot characterize current stability or serve as the Cyrene comparison baseline.

That run's profiler recorded4.348s of summed hook overhead across313.967s elapsed. The hooks include two CPU-clock reads, object/span bookkeeping, per-stage synchronized counters, and coordinate correlation. This merits controlled measurement, but it does not establish the cause of long chunk delays. Source inspection found batching at roughly10seconds for heavy observer output, rather than an obvious synchronous log flush per generated block. Durability-related fsync calls must remain intact.

**PC-only evidence:** `artifacts/chunk-profile-analysis-1.80-v1.json` explicitly says `physicalConsole:false`. Its45.787s saved load,45.322s repeat load and95.155s fresh profile are desktop reference results. They must never appear in a PS4 performance table. Historical whole-run stage calls are not unique completed chunks.

No paired Cyrene1.20.1 console data has been collected in this audit. No numerical before/after or cross-launcher speedup is established.

## Ranked work without destabilizing the baseline

1. **Measure the current shared CPU pipeline on the same1.20.1 Vanilla workload.** Retain current GPU, distance, memory and worker policy. Capture saved cold load, repeat load and fresh exploration independently. Existing hooks already distinguish region reads/deserialization, noise/biomes/surface/features, lighting, client apply, mesh scheduling/building and GPU activation. Use request-to-activation latency, queue depth and frame intervals alongside summed CPU stages.
2. **Investigate a separate server/C2+ParallelGC JVM experiment.** It is the largest concrete architectural difference, but needs memory execution, generated-code, safepoint, collector/barrier, native ABI, thread-stack and save stability tests. Preserve C1/Serial as rollback. Current archive cannot run this experiment by flag alone.
3. **Profile hot Java methods, not just stage totals.** Noise and meshing require different changes. Use C1 compiled-method evidence, compiler queue/code-cache pressure, GC pause deltas and server/render CPU time. Preserve terrain determinism and all correctness fixes.
4. **Only then test scheduling/observer changes.** Use existing four-processor default versus controlled five-processor alternative on six allowed cores, with stable compiler/mesh counts. Do not enable unbounded workers. If observer overhead is material, sample CPU clocks while retaining exact elapsed/task counters and honest sample counts; do not disguise incomplete timings as full CPU totals.
5. **Keep native renderer replacement out of this milestone.** FPS is an existing advantage. Test a new driver independently only when its actual output, memory and frame-pacing behavior can be measured.

No runtime optimization was selected solely from this source comparison. This prevents another speculative change from trading known gameplay stability for an unmeasured number.

## Controlled paired benchmark tool

`scripts/benchmark-cyrene-comparison.py` compares two **sanitized measurement documents**, not raw account/game logs. It refuses comparisons unless both declare Minecraft1.20.1 Vanilla, the same physical-console pseudonym, FW, genuine client digest, seed, saved-world snapshot digest, route, view, graphics, render/simulation distances, resolution, difficulty, frame cap/vsync and workload type. It refuses mixed PC/physical inputs and labels synthetic unit fixtures as PC only. It does not certify the authenticity of a declared physical result; the source digests must be matched to archived console evidence separately.

Each document uses schema1, `launcher` (`AliLauncher` or `CyreneLauncher`), `evidenceKind` (`physical_ps4` or `pc_fixture`), `sourceSha256` (sanitized raw-evidence digests), `context` (the fields above), and `window`:

```json
{
  "elapsedMs": 180000,
  "frameIntervalsUs": [],
  "requestToActivationUs": [],
  "generatedUniqueChunks": null,
  "loadedUniqueChunks": null,
  "meshedSections": null,
  "uploadedSections": null,
  "gcPauseMs": null,
  "worldEntryMs": null,
  "hookOverheadMs": null
}
```

Unknown values remain null, never zero. Generation throughput requires deduplicated completed chunks in the measured window, not method-call totals. Frame samples produce average FPS,1% low (only with100+ frames), p95 and worst frame intervals. Chunk percentiles describe correlated activation, not pixel visibility. Separate GPU completion/present acknowledgments are still needed.

Run:

```text
python scripts/benchmark-cyrene-comparison.py ALI-SANITIZED.json CYRENE-SANITIZED.json --output NEW-COMPARISON.json
python -m unittest discover -s tests -p test_benchmark_cyrene_comparison.py -v
```

The output refuses to overwrite existing evidence. No logs are uploaded, no network is contacted, and no worlds or game settings are changed. Repeat both launchers at least three times with separate copies of the same snapshot; report distributions and failures alongside FPS/latency. A newer Minecraft release, a different route or a progressed world is a different workload and must not be called a runtime speedup.
