# GPU1.42 ZIP provider candidate

Selected session: native/zipfs-diagnostics-v142/build-session.py.
Selected tools: package.py, stage-zipfs-v1.py, stb_gates_zipfs_v1.py,
record.py, schema-reference.py, freeze_inputs.py. Exact delta validation:
native/zipfs-diagnostics-v142/delivery-gate.py.

Keeps all1.41 workloads, adds source jdk.zipfs in its platform loader and
32 Java archive/provider lifecycle checks. Seven-module image, unchanged
native registry and exact VM image-size update.57 runtime payload files.
No physical input exercise, remote control, Minecraft/game/JIT claim.
