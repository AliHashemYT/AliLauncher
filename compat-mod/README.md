# PS4 Java Controller Bridge

Original client-only Fabric mod targeting **Minecraft Java 1.20.1**, built with Java 17, Yarn `1.20.1+build.10`, Loom `1.6.12` and Fabric Loader `0.16.14`. Fabric API is not required.

The bridge uses GLFW's standard mapped gamepad API. The native PS4 port exposes the controller through that API while USB keyboard/mouse remains the primary input path. Native gamepad/HID adapters compile and pass reference checks; Diagnostics 1.36 is the physical input verification package. The delivered mod is compiled for desktop testing; **Minecraft controller gameplay on PS4 has not been validated**.

## Build and install

```powershell
./scripts/build-controller-mod.ps1
```

The script verifies the Gradle 8.6 distribution's official SHA256, uses the repository's local Java 17, compiles against official Minecraft/Fabric artifacts, runs the input-math/configuration tests, remaps the mod to Fabric intermediary names and exports `artifacts/ps4java-controller-0.1.0.jar` plus `artifacts/controller-build-report.json`. Subsequent builds can use `-Offline` once dependencies are cached. Downloads and build caches remain under `.deps` and `compat-mod/build`.

Put the remapped JAR into a **Fabric 1.20.1** profile's `game/mods/` directory, or use the launcher's controller installation action. It cannot be installed into a vanilla-only profile. Minecraft game classes are compile-time dependencies and are not bundled in this mod JAR.

## Default controls

| PlayStation control | Gameplay | Menus |
|---|---|---|
| Left stick | Analog movement | Pointer |
| Right stick | Look | — |
| Cross | Jump | Left click / drag |
| Circle | Sneak while held | Escape / back |
| Square | Inventory | Right click |
| L3 | Sprint while held | — |
| R2 | Attack / break | — |
| L2 | Use / place | — |
| Options | Pause menu | Escape / back |
| L1 / R1 | Previous / next hotbar slot | Scroll |

Keyboard/mouse and gamepad movement are merged and clamped; a neutral controller does not take over keyboard controls. Controller menu movement starts from the latest physical cursor position, and controller releases preserve an active physical mouse drag. Synthetic attack/use/sprint states and mouse buttons are released after disconnection, focus loss or opening menus. Sprint uses controller hold semantics. Text entry uses the game's existing keyboard handling; this version does not implement an on-screen keyboard.

The mod is optional; keyboard/mouse input works through the native GLFW path.
Install a compatible Fabric controller mod when controller gameplay is wanted.
Use one controller mapper per profile to avoid duplicate mappings. Mods that
require other native libraries need those libraries ported and tested separately.

## Settings

The mod reads `game/config/ps4java-controller.json` once when the game starts. The launcher writes `sensitivity` and `invert_y` from profile settings. Other fields are optional:

```json
{
  "enabled": true,
  "sensitivity": 1.0,
  "invert_y": false,
  "deadzone": 0.18,
  "gui_speed": 800,
  "bindings": {
    "jump": 0, "sneak": 1, "inventory": 2, "sprint": 9,
    "pause": 7, "use": 15, "attack": 16,
    "gui_confirm": 0, "gui_secondary": 2, "gui_back": 1
  }
}
```

Sensitivity is a multiplier of 160 degrees per second at full stick deflection, clamped to 0.1–5.0. `gui_speed` is window pixels per second, clamped to 100–2400. Both use bounded frame-time deltas, and radial deadzone filtering preserves analog magnitude without diagonal overspeed. Bindings use [GLFW gamepad button IDs](https://www.glfw.org/docs/3.3/group__gamepad__buttons.html) 0–14; virtual IDs 15/16 represent left/right triggers. Invalid configuration values fall back to safe bounded values and default bindings.

Build/mixin-target compilation and unit tests establish source compatibility. They do not establish live controller behavior or game performance. Test a mapped controller on desktop, including movement/look, disconnect/reconnect, focus changes, held triggers while opening menus, GUI drag/drop, altered keybindings and world save/reload, before trusting the mod for gameplay.

Primary references: [Fabric Loom](https://docs.fabricmc.net/develop/loom/), [Fabric Loader metadata](https://docs.fabricmc.net/develop/loader/fabric-mod-json), [Yarn 1.20.1 mappings](https://maven.fabricmc.net/docs/yarn-1.20.1+build.10/), [GLFW gamepad API](https://www.glfw.org/docs/3.3/input_guide.html#gamepad).
