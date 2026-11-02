# Management integration: GPU 1.27 rejected

GPU Probe 1.27 crashed on the test PS4 during Java startup. Run `2230349` belongs to build `3627caa8-b76c-4d1e-802e-22e010431a02` and package SHA-256 `166b47214f1578faff4fac415b362928eb630db9bea2b9baac921203ba7bcfae`.

The [failure record](../artifacts/gpu-window-console-1.27-failure.json) binds the unchanged formal collector receipt, delivery/package/native reports, and raw evidence. The formal receipt remains `java_gpu_window_result_incomplete_or_rejected`.

- The durable trace reached phase 158, immediately before `System.initPhase2`, and never recorded phase 159, immediately after it. Its final record was allocation phase 1009.
- The trace contains 37 canonicalizer begin/return pairs and 46 allocation begin/return pairs. These do not identify the Java failure.
- No complete worker summary was produced. The native fault file is empty, and no `hs_err` file was retrieved. The exact Java exception and `initPhase2` return value were not captured.
- The management probe did not run. This candidate supplies no new Java GPU, input, font, audio, shutdown, or gameplay success evidence.

Independent inspection identified a concrete runtime-image defect. The preserved source-built `ModuleLoaderMap$Modules` bytecode lists only `java.base` for the bootstrap loader and an empty string for the platform loader. `ModuleLoaderMap$Mapper` sends other resolved modules to the application loader. The image audit preserved 6,443 existing resources while adding `java.management`, so the old loader map was retained.

That mapping assigns `java.management` to the application loader. HotSpot's `Modules::define_module` rejects application-loader packages under `java/`, including `java.lang.management`. `System.initPhase2` catches boot-layer exceptions and returns `JNI_ERR`; the native caller then invokes `vm_exit_during_initialization` before phase 159. This source/bytecode chain matches the saved startup boundary. **It is an inferred cause of this console crash until a corrected build passes; the console exception itself was not recorded.**

The recorded compile recipes were also checked: all 508 mapped VM members use enabled management/services flags, and the 509th member contains the three upstream CPU-time forwarding overloads. No retained disabled-profile VM member was identified. This audit does not establish runtime correctness of the enabled VM.

The next candidate must use a newly versioned three-module image with matching generated loader assignments, validate those assignments on PC, and then undergo console testing. Existing 1.27 sources, reports and raw files stay frozen. The [accepted 1.25 result](native-gpu-input-1.25-success.md) remains the combined GPU/input/font/audio baseline. Native Play stays locked; Minecraft startup, worlds, Fabric and performance remain unverified.
