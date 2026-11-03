# AliLauncher Dev 2.41: real VMA function-table repair

AliLauncher — created and maintained by AliHashemYT.

## Confirmed physical 2.40 result

The creator reports a crash. Read-only collection matches native run
`j25-2970114133`, SDL child `sdl-19320693700`, and build
`alilauncher-minecraft263-v240-6a358c688db34f6e`.

The 2.40 loader repair took effect on the actual PS4: layer count/data queries
completed, the requested layer count was zero, and real vkCreateInstance
returned 0 at 47.805484 seconds. This is a selected Vulkan startup pass, not
rendering, a title screen or gameplay. No frame was submitted or acknowledged.

The subsequent fatal observation is an abort, with its caller inside the
linked `__assert_fail`. The retained generic Orbis abort log contains:

`vk_mem_alloc.h:13825: ValidateVulkanFunctions: assertion failed: m_VulkanFunctions.vkGetPhysicalDeviceProperties2KHR != nullptr`

That record is correlated using the same image's `orbis_report` runtime anchor
0x1a5dcf0 minus its actual ELF offset 0x165dcf0 = module base 0x400000. The
native abort caller offset 0x165dfdf lands in `__assert_fail`, whose ELF start
is 0x165df70. Generic abort logs can contain older titles' entries; the collector
preserves them without assigning every line to this run.

Main return, DestroyJavaVM and normal process exit were not recorded. The fatal
observer's contextCode 22 means no ucontext was available to that observer; it
is not a confirmed GPU allocation EINVAL. The earlier observed null-address
signal did not prevent later successful Vulkan initialization. The first
confirmed termination cause is the named VMA assertion, not a watchdog or
proven memory exhaustion. See sanitized evidence in
`docs/evidence/minecraft263-dev240-result.json`.

## Exact repair

The authentic client's `VulkanBackend.createVma(VkDevice)` calls the genuine
`VmaVulkanFunctions.set(VkInstance,VkDevice)` helper. In the pinned 3.4.3 source
and official Java artifact, that helper fills 27 fields but omits the newly
present properties2 field. Native VMA's Vulkan 1.2 initialization requires it.

Compile an isolated, minimally modified derivative of that helper. It assigns
the real core `vkGetPhysicalDeviceProperties2` pointer from the instance's
capabilities, or the actual KHR alias if the core pointer is unavailable.
Unsupported functions remain unavailable; no pointer, feature or GPU result
is fabricated. All 28 helper assignments are audited against the native struct.

The native VMA archive, its implementation and assertions remain unchanged.
The 2.40 global dispatch and presentation-aware exit notice remain intact.
The official downloaded JAR stays untouched. Only the derived helper class
family changes in a separate `lwjgl-vma-orbis-game-3.4.3.jar`; all other original
archive entries and notices remain byte-identical. Upstream source is verified
against the pinned LWJGL archive at commit
`30fac9b95f99cda97312232be25ba55297bf9951`.

## Host and target-layout evidence

Two fresh host processes use a genuine Windows Vulkan driver and official
LWJGL native libraries. The baseline reproduces the omitted pointer without
deliberately calling the known-aborting native allocator. The patched process
invokes the authentic client's private allocator-creation method and obtains
a real native VMA allocator. It creates, maps, writes/checks, flushes/invalidates,
unmaps and frees three real buffers (4,096 / 65,536 / 262,144 bytes), then
destroys the allocator, device and instance. The baseline passes 45 checks;
the patched process passes 58. No ICD or GPU is simulated.

The same native VMA header/configuration is also compiled for Orbis without
its implementation, extracting compile-time layout constants from the object.
All 28 function-pointer offsets, the 224-byte table size/alignment and selected
allocator-create-info offsets match the actual Java classes. This is a target
ABI check, not execution of those bytes on PS4. No host native DLL/JAR is
included in the PS4 package.

These are allocator unit/integration tests, not Windows Minecraft startup,
PS4 FPS measurements or a physical title-screen pass.

## Launch contract and preservation

The experimental classpath uses `/app0/game263/lwjgl-vma-orbis-game-3.4.3.jar`.
Rebuild the native game-input header with its actual byte count and SHA-256,
then relink the real game executable. Exactly one of the 61 experimental
preflight rows changes; the other 60 stay identical. Full package extraction
must match every packaged input and all 15 stable Java17 preflight hashes.
The official game client/libraries/assets and the account capability protocol
remain unchanged. No world or profile is migrated or reset.

Java25 VM/image/C1, SDL, genuine RADV/Mesa rendering, audio/input providers,
1.8.9/1.20.1 runtime data and account-storage keystone are preserved. The package
is a private incremental local-dependency build, not a reproducible public alpha.

## Next console test

After complete verified FTP delivery, install only
`/data/pkg/AliLauncher-Dev-2.41.pkg` as an upgrade. Play the existing
**Minecraft 26.3 Vanilla** instance with keyboard/mouse connected. Report the
furthest stage or exact error. If the real title appears, briefly check menu
input/audio and Quit Game. No world loading/reset is requested. If startup
does not change stage for three minutes, leave it open with FTP enabled; leave
any error visible without opening another build.
