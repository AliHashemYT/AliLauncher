# AliLauncher Mega Dev 2.54

AliLauncher — created and maintained by AliHashemYT.

## Physical 2.53 findings

Minecraft 26.3 reached the red Mojang screen on the base PS4. Both captured runs (j25-2875934811 and j25-2882629587) ended in a native assertion. The abort log and the bundled executable agree on the relocated abort reporter. VMA rejected destruction of an allocation with an outstanding explicit map. The title screen and a playable world remain unverified.

The unmodified 26.3 transient allocator calls vmaMapMemory for mapped blocks and stores its returned pointer. Its freeVulkanBlock path calls vmaDestroyBuffer without the matching unmap. Destruction is already queued behind GPU use. The 2.54 bootstrap adapts exactly this call in memory, conditional on the pinned official class digest. A nonzero host pointer releases the explicit map at the scheduled destruction point. Other buffer types, textures, unmapped allocations and VMA assertions retain their existing behavior. The host reference defines the actual patched class and checks the order and identity of VMA calls for mapped and unmapped cases. The fixture substitutes the VMA output calls. Physical rendering still requires the console run.

Vanilla 1.20.1 C2 run 1795203184915974 stopped during JNI_CreateJavaVM, after file-descriptor setup and native bootstrap preflight. The recorded C1 label belonged to the shared bootstrap. The VM produced no return marker or fatal report in the collected run. The initiating VM operation remains unknown. The C2 target now persists the JNI inner-entry marker and the upstream HotSpot startup phase messages into the per-run game trace. There is no change to C2 heap sizing or collector selection.

## Console check

1. Install 2.54 as an upgrade. Play the existing Minecraft 26.3 Vanilla profile. Check whether the Mojang screen advances to the real title. If it fails, record the screen or error and leave the failure available for collection. No world is needed.
2. After collecting any failure, launch the separate Vanilla 1.20.1 - C2 Parallel GC profile once. If it fails, leave it visible for collection. Use the existing C1 or Fabric profiles for ordinary gameplay.
3. If the C2 title opens, check a disposable matching-version world and normal Save and Quit. Compare performance only after successful gameplay.

The previous 2.53 and 2.52 upload paths remain the rollback packages. Private development only.
