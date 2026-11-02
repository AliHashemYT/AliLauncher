# Current2.22 Fabric note

The1.97 VM policy is retained byte-identically in2.22. The new repair is the NIO creation-mode/UnixCopyFile transfer path used by YOSBR, plus a native loading display; see [authoritative2.22 notes](../../../docs/native-launcher-2.22.md). The version-substituted inherited sections below describe earlier VM/resource repairs and are historical. Full FO/Controlify gameplay remains a physical gate.

# 2.22 current controller/pack status

The physical FO profile contains Controlify1.6.0+1.20 and49 enabled JARs.1.96 failed before Java due to its compiled VM metadata guard, not a Controlify exception.2.17 repairs that one guard with bounded16/128 and64/192MiB policies; full pack/input compatibility still needs PS4 testing. See [current notes](../../../docs/native-launcher-2.22.md). Historical notes below are not new physical passes.

# Current 2.22 Fabric candidate

The new default profile is the real Fabulously Optimized5.2.8/1.20.1 pack,49upstream mod JARs including Controlify1.6.0+1.20, with existing Orbis loader0.16.14. Old profile/mod bytes remain. See [current notes](../../../docs/native-launcher-2.22.md). PC Knot/Mixin/resource/class checks are not full-game or physical PS4 passes. Class-space64MiB/metaspace192MiB policy repairs the measured1.95 failure, with112MiB extra native admission and unchanged2GiB Xmx.

Historical Fabric implementation notes follow.

Current2.22 uses genuine upstream Controlify2.1.2 and the immutable1.94 resource pool. The custom-controller reference and1.86 instructions below are historical, not packaged runtime support or current build instructions. See ../README.md and ../../../docs/native-launcher-2.22.md. No custom controller mod is shipped.

# Native Fabric integration candidate 1.86

This directory adds genuine Fabric to the native OrbisCraft engine. It is not a
rename of a vanilla instance. No physical PS4 result is claimed by these receipts.

Authoritative inputs and evidence:

- artifacts/native-fabric-dependencies-1.86-v1.json: official Fabric Loader
  0.16.14, intermediary 1.20.1, ASM 9.8, Mixin 0.8.7 dependencies. HTTPS is checked;
  every published binary hash is verified. Exact original files are retained.
- artifacts/native-fabric-reference-1.86-v3.json: genuine production Knot,
  intermediary remapping, actual mod discovery/prelaunch, real game-class Mixin
  execution, unchanged native callback/LWJGL class identity, and namespace-aware
  observer reflection on PC.
- artifacts/native-fabric-seed-1.86-v2.json: packaged runtime tree and actual
  default mod JARs. The earlier v1 derived client is superseded.
- artifacts/native-fabric-combined-reference-1.86-v3.json: actual four top-level
  mods resolved together, Minecraft client class transformed/verified, real
  first-party controller initializer executed, and Safe Mode's empty mods folder
  tested with all original mod JARs left intact. It does not launch the game or
  exercise physical controller input, GPU rendering, audio, saves or LAN.

## Real compatibility fixes

The original native launcher uses a custom URLClassLoader with exact-hash
official/obfuscated class patches. Production Fabric instead remaps to
intermediary names and owns the Knot/Mixin game loader. Calling KnotClient in
place of Minecraft Main would bypass the working native hooks.

PreparePatchedClient reads every original class through JarVerifier, requires
original code signers, and applies the three exact existing compatibility patches
to a private derivative before Fabric remapping. The original signed client is
unchanged. Derivative signature metadata is removed, never claimed valid.

The first combined reference revealed a concrete conflict: the original
setScreen wrapper moved vanilla instructions into a renamed private body, so
Fabric Screen API's onScreenRemove injection found zero targets. The Fabric-only
InlineFabricHooks now preserves original method names, access and instructions,
inserting the same native timing calls in place. Nested transition tokens live in
FabricEvents, preserving original stack-map local variables. Exception paths
finish timing and rethrow the original error. Vanilla's original loader is retained.

Knot's child-first loader would also duplicate statically registered Orbis LWJGL
and JNI callback classes. PatchKnot changes exactly one pinned upstream method:
only org.lwjgl.* and org.ps4java.launch.* load from the VM parent. Minecraft,
mod classes, access wideners and Mixin remain Knot-owned. The original upstream
license/notices are retained. This is a local Apache-2.0 port, not an unmodified
signed Fabric binary.

FabricNames adapts reflection to the active namespace. Existing palette codec
logic, graphics safety policy, input/audio provider ownership and native callbacks
are retained. The adapted palette helper must be compiled, not replaced afterward
by the old official-name class. patch_recipe.adapt() accepts frozen 1.85 source
text before account argument selection is added by the root build.

## Default experiment

The seed contains real JARs:

| Mod | Exact version | Current evidence |
|---|---|---|
| Fabric API | 0.92.16+1.20.1 | PC resolution and game-class Mixin verification |
| Lithium | 0.11.4 | PC resolution and game-class Mixin verification |
| FerriteCore | 6.0.1 | PC resolution and game-class Mixin verification |
| OrbisCraft Native Controller | 0.1.0 | PC state mapping, Mixin and client initializer |

All are **Experimental / physical validation pending**. Fabric API contains nested
modules, so Fabric logs list more than four IDs. Lithium's allocation block-state
Mixin is disabled by FerriteCore's declared upstream conflict rule; this warning
is preserved in the log rather than hidden. No speedup is asserted.

The first-party controller mod uses the existing ScePad-backed GLFW gamepad,
not desktop SDL/HID libraries. It maps movement, jump/sneak/sprint, look,
attack/use, inventory, menu navigation/clicks and scrolling. Physical keyboard
and mouse state is merged, held actions are released on disconnect, and failure
disables the controller mod with the actual exception while preserving the launcher
and keyboard/mouse fallback. Its pure state test covers neutral input, edges,
disconnect/reconnect, deadzone and elapsed-time clamping. This is not physical
gamepad certification. In-game chat OSK remains unimplemented; use the physical
keyboard. Controlify itself, Sodium, ImmediatelyFast, ModernFix and Entity Culling
remain separate candidates, not claimed working.

## Installation and lifecycle

The root native package includes the seed's immutable runtime/fabric/ready.ini
and all hash-bound files. The default mod JARs must be copied only into the new
i-orbiscraft-optimized/game/mods directory; existing instances and saves are never
replaced. .orbiscraft-installed.json binds actual files to exact versions and
marks them Experimental. Shared runtime/libraries/assets remain cached once.

FabricBoot.prepareAndInitialize() checks the derivative's SHA-256, builds the
logical classpath without the unpatched original client, initializes exactly one
real Knot/Mixin session and reports actual loaded IDs/versions. launch() calls
Fabric's real game provider. Each launch still requires a fresh process. The root
native launcher owns the process ticket and return lifecycle.

fabric.modsFolder is the upstream 0.16.14 property. It points to the selected
instance's mods. Safe Mode points to a verified empty sibling directory without
renaming, removing or overwriting mod JARs. The PC reference proves no default/user
mod loads in that mode while real Fabric and compatibility hooks remain.

Authentication is separate: this Fabric adapter does not remove --demo, invent
tokens, claim ownership, or weaken HTTPS. Root account logic selects licensed or
demo arguments based on real entitlement evidence.

## Remaining physical acceptance

Native build/link, PC dependency resolution and Mixin verification cannot establish
that the Orbis JVM image supports every Fabric path. The next PS4 test must prove:
actual Fabric/client mod initialization, title/gameplay, controller input and
disconnect recovery, world saving/reload, native GPU/audio/LAN, memory headroom,
and fresh-process return/second Play. Compatibility/FPS remain pending until then.
