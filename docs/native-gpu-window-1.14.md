# Guarded native swapchain dispatch 1.14

GPU1.13 run2133444 created a headless surface and completed support, present-mode
and capabilities queries, then stopped inside CreateSwapchainKHR. No summary or
fault address was available. Its records and exact delivered package remain
preserved. Successful VideoOut opening or presentation was not observed.

Version1.14 checks the pinned public Mesa WSI ABI before entering that call.
Target compiler/header-derived offsets identify live device, physical-device,
WSI interface, allocator and callback slots. The existing native memory-query
API validates readable ranges and executable function addresses with output
canaries. Both generic WSI trampolines and their device dispatch targets are
checked, including the pinned common legacy-to-2 forwarding paths.

An absent, unmapped or non-executable target produces a named error and skips
swapchain creation. This is a diagnostic preflight, not a rendering fallback or
an assertion that the crash cause is fixed. Valid preflight cannot establish the
correctness of later allocations or driver internals. New observers bracket
wsi_swapchain_init and wsi_create_image, and mark VideoOut open/register entry.
Native driver archives remain unchanged.

Actual guard source passed980 supplied-PC checks across33 cases. Actual dispatch
observers passed162 PC checks; current VideoOut forwarding passed56. The final
ELF contains six observed WSI dispatch-table relocations and intercepted direct
DRI/internal-image calls. These are PC/static results, not console presentation.
Native signal setup/restoration remains checked, but prior crash files were empty.

Java17/LWJGL GPU rendering remains verified by1.10. Native window presentation,
Java GLFW window handoff, Java/OpenAL audibility, Minecraft/Fabric gameplay and sustained
performance remain pending. The target remains base PS4 firmware11.00 and
Minecraft1.20.1/Fabric. Native Play stays locked. The user has corrected the
earlier audio observation: PSJV00001 Diagnostics1.41 emits one audible startup
beep. This version-level report supplements the preserved native PCM results;
no waveform or exact new run association was supplied.
