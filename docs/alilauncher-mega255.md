# AliLauncher Mega Dev 2.55

AliLauncher — created and maintained by AliHashemYT.

## Two physical 2.54 failures

* Minecraft 26.3 returned to the launcher. Run `j25-2898901553` installed the 2.54 transient-buffer repair and recorded 205 acknowledged presentations. The process ended with status 134 after 57.67 seconds. HotSpot recorded SIGSEGV on Worker-Main-2 during vkCreateGraphicsPipelines. At game263.bin+0xf37dbb the linked Mesa ralloc_strdup writes a vector through RAX immediately after malloc. Both RAX and the fault address are zero. The caller, vtn_cfg_handle_prepass_instruction, was copying a shader function parameter name. The 20-byte name needed an 80-byte allocator block. The log identifies a failed native allocation but does not measure the cause of exhaustion or fragmentation. The Java heap held 234420 KiB across its two generations. Five GLSL parse failures were logged separately. Reaching the title is unverified.
* Vanilla 1.20.1 C2 run 1795287959888913 reached the return from LogConfiguration::initialize. The next operation is Arguments::parse and its return marker is absent. The VM-output and fault files were empty. This identifies a startup interval without a fault PC. The standalone C2/Parallel GC pass does not establish Minecraft compatibility.

## Candidate and host checks

The experimental 26.3 executable rebuilds Mesa's two string-copy routines and checks their allocation result before copying. Its shader parameter debug name can legitimately be absent. The optimised Windows fixture exercises success, truncation and allocation refusal. The experimental client sets Minecraft's supported max.bg.threads property to one to reduce simultaneous native compiler work during the title test. It affects other background work in that instance too. This setting needs a separate throughput comparison after startup succeeds.

The C2 embedded executable now uses the actual linked JIMAGE, ZIP and canonicalization routines. Its upstream shared-library lookup was inappropriate for the packaged static runtime. Ownership, mapping and resource validation inside the library implementations remain active. New fixed-text checkpoints cover option parsing and the opening of the module image. The original physical trace does not prove which call inside argument parsing failed.

## Console check

1. Install AliLauncher Mega Dev 2.55 as an upgrade. Select Minecraft 26.3 Vanilla, press Play, and report whether Mojang reaches the real title or control returns to the launcher. No world is needed.
2. Select Vanilla 1.20.1 - C2 Parallel GC and press Play. If the title opens, quit normally. If the PS4 shows an error, leave it visible with FTP enabled.
3. Use the established C1 profiles for regular gameplay. This experiment has no physical gameplay or performance result yet.

Rollback package: /data/pkg/AliLauncher-Mega-Dev-2.54.pkg. Private developer build using the retained native toolchain and dependency archives.
