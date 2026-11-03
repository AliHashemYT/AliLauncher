# AliLauncher Dev 2.42: locate the actual native startup stall

AliLauncher — created and maintained by AliHashemYT.

## Real 2.41 result: alive, no presented frame

The creator reports a black screen. Two read-only live captures match native
run `j25-3017930065`, child `sdl-18020049083`, build
`alilauncher-minecraft263-v241-8b6968dae1804c44`.

Actual vkCreateInstance again returned 0, at 44.252870 seconds. No new native
abort appeared. The generic abort log remains exactly the same 2,779-byte file
as after 2.40; its old properties2 assertion must not be assigned to 2.41.
The first captured native heartbeat reached 1,682.107949 seconds; the second
reached 2,267.641942 seconds. Both show phase 405 (inside the genuine client).

Across the 585.533993-second interval, Java output, VM compilation output,
driver output and fault output retained identical hashes. The last compilation
record is at VM uptime 39.260 seconds. There are zero submissions, zero actual
VideoOut acknowledgments and 0x0 presentation dimensions. No Main return,
DestroyJavaVM, process exit, watchdog expiry or new fatal abort was recorded.

This is stalled startup, not a title or gameplay pass. A heartbeat proves the
native monitor is alive, not that Minecraft is making progress. Existing logs
do not identify the exact native call, Java wait, CPU consumption or lock owner.
They cannot yet distinguish a busy native loop/compiler from an idle wait.
The earlier missing-pointer assertion did not recur; full VMA initialization
on PS4 is still unverified. See `docs/evidence/minecraft263-dev241-result.json`.

## What 2.42 implements

This is an instrumented **actual Minecraft startup**, not a claimed stall fix.
It keeps the Vulkan layer repair, properties2 helper, real main entry point,
native implementations, C1 policy and existing frontend/gameplay runtime.

Typed native entry/return observations cover:

- VMA allocator creation and its physical-device properties/memory queries.
- ShaderC compiler initialization and SPIR-V compilation.
- FreeType initialization and SDL window creation.
- SPIRV-Cross context creation and input parsing.

All parameters, outputs, error codes and actual implementations forward
unchanged. No shader text, source filename, window title or account values are
logged. Each side of each boundary is capped at eight observations. Observation
preserves errno. Native import/ELF checks must prove the critical VMA JNI
registration actually points at the wrapper, rather than only finding a symbol.

An original cooperative daemon captures at most four JVM thread snapshots, at
60/90/120/150 seconds. It selects the launching thread and game/native-binding
stacks, bounds thread/frame counts, and prints only numeric IDs, states and
class/method/line information. Thread names, file paths, arguments and exception
messages are excluded. It stops when the real main returns. Observer failures
are reported separately and do not turn into manufactured game successes.
It never terminates Minecraft or adds a gameplay deadline.

The native heartbeat independently samples process user/system CPU totals via
the same getrusage route already measured by this console's RADV self-test.
The call is guarded and errors remain explicit. Deltas divided by wall time
are process-wide core equivalents, not per-thread usage or time spent blocked.
Physical 2.42 CPU values remain pending; no CPU/RAM bottleneck is claimed yet.

Only an original observer class is added to a separate copy of the existing
boot JAR. All existing boot classes remain byte-identical. Its actual hash and
size replace one native preflight row; all other 60 experimental inputs and
all 15 stable Java17 preflight inputs stay unchanged. Shader/compiler, VMA,
RADV, SDL, audio and input archives are not rewritten.

## Host checks and limitations

The actual host JVM captures a deliberately waiting thread and verifies the
bounded output, absence of its private thread label/source paths and cooperative
observer stop. Nine typed C wrappers pass 44 boundary checks with injected
callees, including error and null returns, output fields and call counts.
These are forwarding tests, not driver or PS4 startup tests. Previous actual
host Vulkan/VMA allocator and native-layout evidence remains intact.

The exact stall cause is **not confirmed**. The source/ELF audit found the
genuine common properties2 implementation in 2.41; it did not establish a
missing implementation or recursion. No driver rewrite, mutex replacement,
heap increase, skipped initialization or weakened validation is applied on
that speculation.

All console logs remain outside Git, worlds/accounts are not read or reset,
and the current/rescue packages remain available. This private development
candidate is separate from public-alpha readiness.

## One bounded physical test

After full verified FTP delivery, manually close the old black-screen app and
install only `/data/pkg/AliLauncher-Dev-2.42.pkg` as an upgrade. Play the existing
**Minecraft 26.3 Vanilla** profile. Leave it running for three minutes, without
world loading or input exercises. Report Mojang/title, an error/return or a
continued black screen, and keep FTP enabled. If still black after three minutes,
report it and leave it open for immediate collection; do not wait hours.
If the actual title appears, menu input/audio and normal Quit can follow after
the startup evidence is captured. Physical success and a stall repair remain
unverified until those logs are analyzed.
