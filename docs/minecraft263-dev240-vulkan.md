# AliLauncher Dev 2.40: genuine Vulkan startup and visible exit outcomes

AliLauncher — created and maintained by AliHashemYT.

## Actual 2.39 console result

The creator reports return to the launcher with no code. Two separately
archived native runs match build `alilauncher-minecraft263-v239-6a6f9839f70d4fae`:
`j25-3038490597` / child `sdl-18716810901` and `j25-1902924919` /
child `sdl-16756387134`. The collector recovered the second native parent from
its explicit SDL parentRunId instead of relying on numeric run-ID ordering.

Both runs progressed past the former resource-path failure. The actual client
reached graphics-backend selection, at `Minecraft.java:533` and `Main.java:278`.
The first backend failure was:

`BackendCreationException: VK_ERROR_LAYER_NOT_PRESENT: Error enumerating validation layers`

The call originates in the authentic client's
`VulkanInstance.getSupportedValidationLayers`. Its OpenGL fallback also failed:
`No dynamic OpenGL support in current SDL video driver (orbis)`.
The game could not show its own native error dialog. No frames were submitted
or acknowledged. This is failed graphics startup, not a title/gameplay pass.

Main returned 0, DestroyJavaVM returned 0, and the worker joined normally.
Native process exit 0 was recorded at 48.172333 and 47.150915 seconds in the
two runs respectively. There was no watchdog expiry. A returned Main and clean
VM cleanup do not establish successful game startup. The launcher previously
displayed its retained notice only when `code != 0`, hiding this failure.

Raw console data stay outside Git. See sanitized evidence in
`docs/evidence/minecraft263-dev239-result.json`.

## Confirmed dispatch defect and repair

The pinned MIT Orbis bridge already implements an honest empty global layer
list for direct calls. Its `vkGetInstanceProcAddr` bypassed that implementation
and returned RADV's ICD function instead. The ICD returns zero/success for a
count-only call, then `VK_ERROR_LAYER_NOT_PRESENT` for a non-null output buffer.
Minecraft performs that second query even for the zero-capacity result.

Dev 2.40 recompiles an isolated derivative of that loader. Global function
lookups return the loader's own layer enumerator, instance creator, extension
enumerator and get-proc function. Other resolution still goes to the genuine
ICD. There are no installed layers in this static integration, so the layer
enumerator reports zero without writing an output element. It does not invent
validation support. Explicit requests for unavailable layers fail at the loader
before reaching the ICD; unsupported extension/function behavior is unchanged.

The count/output contract is documented in the
[Khronos Vulkan reference](https://docs.vulkan.org/refpages/latest/refpages/source/vkEnumerateInstanceLayerProperties.html).
The derivative preserves upstream MIT notices and the original header's author
credit. Pinned source/header hashes and upstream revision
`0aff500d98f1f1472c95421053de7468d6adaabc` are recorded by the build.

New native startup markers distinguish count/data queries, requested layer
counts and the actual vkCreateInstance result. They are capped at 32 observations
per stage and do not run in the per-frame submission path.

The existing Java25 SDL OpenGL fallback remains unported. This repair targets
the requested native Vulkan path; it makes no OpenGL-fallback claim.

## Honest exit reporting

The game stores its original native exit code alongside actual submission and
VideoOut acknowledgment counts. A schema-2 notice with exit 0 and no displayed
frame now shows a clear startup-outcome message on returning to AliLauncher.
The native exit status is not changed to manufacture a crash code. A normal
quit after actual presentation does not show that startup-failure message.
The parser bounds input to 255 bytes, validates fields and supports old notices.
Account data never enter this notice.

## Host evidence and limits

A host test runs the authentic local client's private layer-query method via
reflection, using genuine Windows LWJGL JNI and a typed injected ICD boundary.
It reproduces the precise original exception, then returns the correct empty
list through the patched loader. The same native derivative passes 22 boundary
checks including untouched output storage, explicit missing-layer rejection,
unknown-function rejection, genuine dispatch forwarding and instance creation.
This does not execute PS4 RADV or boot Minecraft on Windows.

The production notice parser/formatter passes 215 checks, including native exit
0, presented normal quits, older notices, corrupt input and numeric bounds.
The original game/library archive hashes remain unchanged.

Native preservation checks and full package extraction must pass before FTP
delivery. Java25 VM/image, C1 policy, existing JNI/native providers, all 61 game
launch inputs, all 15 Java17 preflight inputs, account storage and world paths
remain unchanged. Only the Java25 loader dispatch, startup observations and
frontend notice handling change. No user world is opened or migrated.

## Next physical test

After complete SHA-256 readback, manually install only
`/data/pkg/AliLauncher-Dev-2.40.pkg` as an upgrade. Play the existing
**Minecraft 26.3 Vanilla** instance. Report the furthest stage, any launcher
notice, PS4 error or Home return. If the actual title appears, briefly check
menu input/audio and Quit Game. No world loading/reset is requested. If no
stage changes for three minutes, leave it open with FTP enabled for inspection.

This is private incremental development using recorded local dependencies.
Physical title/rendering acceptance and public-alpha readiness remain pending.
