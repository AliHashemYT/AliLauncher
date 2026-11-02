# Continuing from 1.84

This is an additive development snapshot. Completed sources and evidence are
read-only after delivery. Start the next version in a new directory; never
change old source attributes or overwrite old build receipts.

## Authoritative inputs

- Final native recipe: build_package_v7.py, based on physical1.83 object graph.
- Current Java inputs: r2/*.java. Root Java copies are earlier prototypes.
- The final build also snapshots the exact consumed Java into its own
  java-source directory; artifacts/minecraft-c1-build-1.84-v7.json binds it.
- Older v1-v6 outputs/proofs are intermediate snapshots, not extra PS4 packages.
- prepare_package_candidate.py is an abandoned preparation attempt whose
  string assertion failed before writes. finish_candidate.py completed that
  preparation. Do not rerun either against already-prepared sources.

## Verification commands already executed

Run from H:\JAVA PS4, Python3.12, bundled JDK17/LLVM/OpenOrbis. Each script writes
a unique receipt and refuses to replace a completed one.

    python -u native/minecraft-c1-v184/build_package_v7.py
    python -u native/minecraft-c1-v184/package_release_final_verify_mesh_v2.py
    python -u native/minecraft-c1-v184/package_release_final_verify_candidate_v2.py
    python -u native/minecraft-c1-v184/package_release_final_verify_pipeline.py
    python -u native/minecraft-c1-v184/verify_delivery.py
    python -u native/minecraft-c1-v184/run_package.py
    python native/minecraft-c1-v184/compare_package.py
    python -u native/minecraft-c1-v184/stage.py
    python native/minecraft-c1-v184/record_reader_check.py
    python native/minecraft-c1-v184/freeze_delivery.py

The real host world load/save proof is reference_world_final.py and
artifacts/game-exact-target-reference-1.84-v2.json. It ran against the earlier
v5 snapshot; final comparison and exact-final cache proofs account for the
subsequent profile selector and log-redirection changes.

## After the user's physical test

One FTP connection at a time,192.168.1.18:2121. No remote controls/UI.

    python -u native/minecraft-c1-v184/collect-all-v3.py
    python -u native/minecraft-c1-v184/collect-klog.py

Or collect a changing live run:

    python -u native/minecraft-c1-v184/collect_v3.py --run DECIMAL_RUN_ID

Keep each receipt/raw snapshot separate. Changing live records suppress final
success predicates. Collection cannot infer responsive controls, audible PCM,
save/reload, PC LAN joining or unlimited stability.

New Minecraft-log records:
MESH_CACHE_MODE / MESH_CACHE_METRIC,
CHUNK_TIMELINE / CHUNK_STREAM_META / CHUNK_STREAM_LATENCY,
CHUNK_QUEUE_SNAPSHOT / CHUNK_FRAME_STALLS.
Use ten-second interval deltas and route/settings identity. Do not add nested
mesh timers; do not call first draw pixel visibility; do not treat asynchronous
WSI waits as GPU utilization. Raw CPU totals overlap and are not request latency.

Keep the original1.83 profile, its backup and both progressed1.84 copies.
Default mesh.ini mode=tile uses game; mode=vanilla next launch uses vanilla-game.
Both started identical; never reset either automatically for an A/B repeat.
No measured1.84 console gain exists until the new physical runs are collected.

See docs/native-orbiscraft-1.84.md and the completed-output index in the1.84
handoff receipt for exact physical baseline, cache tests and provenance limits.
