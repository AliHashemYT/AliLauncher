# AliLauncher 2.29 — touchpad navigation repair

By **AliHashemYT** — https://www.youtube.com/@AliHashemYT

Physical 2.28 feedback: launcher navigation was unusable and the mouse arrow needed fixing. That is a failed usability result, not a physical UI pass. This candidate specifically repairs pointer input; it does not change Minecraft, Fabric/Controlify, account authentication, mod installation services, worlds, JVM/C1 or the GPU renderer.

## Simple controls

- Slide one finger over the DS4 touchpad: move the arrow like a laptop trackpad. Lifting/repositioning your finger keeps the arrow where it was.
- Tap, physically press the touchpad, or press Cross: click the item under the arrow. Hold the pad press/Cross while sliding to select text.
- Slide two fingers up/down: scroll the hovered list/grid.
- Square: right-click / context menu. Circle: back / close the context menu.
- Touchpad-click a search field: the existing native on-screen keyboard opens, so a USB keyboard is not required. Clicking it with a real mouse still leaves it ready for physical typing.
- After using the touchpad, the left stick is an optional pointer fallback. The D-pad explicitly returns to the existing focus-navigation fallback. Touch the pad again to resume pointer use.
- USB mouse and keyboard stay enabled. Switching between mouse and touchpad shares one pointer position.

Lift your finger/release held buttons once if they were held while the launcher or a copy operation opened. Neutral rearming prevents accidental clicks when the controller reconnects or a busy operation ends.

## Confirmed defects and implementation

2.28 called `scePadReadState` but never consumed `OrbisPadData.touch`. It supported focus navigation only. The drawn cursor was a narrow triangle with a separate tail, and cursor visibility depended on USB mouse connection.

`native/launcher-v229/input/touchpad.cpp` now consumes the frontend's existing pad report without another handle/read. `scePadGetControllerInformation` supplies touch dimensions; invalid/unavailable information uses the documented 1920×944 DS4 reference geometry. The public SDL DS4 implementation independently documents the 1920-wide/nominal 944-high surface; its desktop HID parsing is not copied or required ([upstream SDL source](https://github.com/libsdl-org/SDL/blob/main/src/joystick/hidapi/SDL_hidapi_ps4.c)). Native Orbis reads use the pinned public OpenOrbis `Pad.h` ABI.

The adapter produces the same pointer events used by actual instance cards, buttons, lists and text fields. It suppresses Cross/Square/Circle focus actions while handling them as pointer actions, so a click cannot also activate an old selection. A physical press suppresses tap-on-release, avoiding duplicate clicks. Two-finger transitions cancel tap/drag state; disconnect, read failure, invalid samples and busy operations cancel capture without activating a control. Reconnect requires neutral input. Finger IDs anchor relative movement, preventing jumps when fingers change.

`input/model.cpp` draws a conventional connected white arrow with a dark outline/shadow and teal pressed feedback. Its visible tip is exactly the UI hit-test coordinate. Clipping preserves the hotspot at screen edges. The same logical cursor/input coordinates apply at 720p and the existing 1080p launcher scanout. `core/r4_bridge.cpp` shows it for touchpad input without requiring a USB mouse, and controller search clicks open the native keyboard.

The game uses its unchanged LWJGL/Controlify path. These launcher pointer mappings are not a new Minecraft controller mod and do not run during gameplay. No changes to game controller polling or the prior controller FPS fix are introduced.

## Verification and limits

The host acceptance executes the **actual new C++ touch adapter, native UI bridge, store and hit regions**, not a web mockup. It covers:

- Relative motion at both output resolutions; finger lift/re-anchor without jumps.
- Tap, physical press and Cross with exactly one activation; Square context and Circle back.
- Two-finger scrolling without cursor movement or unintended taps.
- Cancellation on disconnect/read failure/busy state; neutral reconnect; malformed-coordinate rejection; D-pad takeover.
- Shared USB/touchpad coordinates, actual Create-button activation, and controller search keyboard opening.
- Cursor hotspot, clipping and buffer guards at 720p/1080p, plus visual inspection of the actual rasterized arrow.

The existing native UI/content acceptance and 74 service regression checks also run. The native PS4 build cross-compiles/links against the real OpenOrbis pad API. **Physical touchpad response, sensitivity and usability remain pending** until the user tests this candidate on the PS4.

All runtime payloads, including `runtime/ps4-real-minecraft-launch.jar`, are byte-identical to the 2.28 package. Same title ID `PSJV00004`, content ID and account keystone preserve the existing data/account paths. No world or instance is moved, reset or overwritten by deployment. The standalone rescue app and 2.28 package stay available.

Startup lifecycle markers record the touch-information return code and selected dimensions. Normal frontend shutdown records aggregate touch sample/move/tap/press/scroll/rejection counters. There are no per-frame touch log writes or extra pad polling calls.

## Rebuild and delivery

Frozen baseline: `native/launcher-v228`, `artifacts/alilauncher-build-2.28.json`, `artifacts/alilauncher-package-2.28.json`. New source: `native/launcher-v229`.

```powershell
python -X utf8 native/launcher-v229/verify_ali.py
python -X utf8 native/launcher-v229/build_ali.py
python -X utf8 native/launcher-v229/package_ali.py
python -X utf8 native/launcher-v229/deliver_ali.py
```

Build receipts and logs: `artifacts/alilauncher-{reference,build,package,delivery}-2.29.json`. Historical whole-runtime provenance/public-distribution limitations remain unchanged. The package checks ELF/SELF/TLS, crypto, complete extraction, unchanged runtime payloads and the actual generated keystone. Delivery uses a new filename and full-file FTP SHA-256 readback, never automatic installation/console control.

Manual test: install only `/data/pkg/AliLauncher-2.29.pkg`. With no USB mouse required, slide the touchpad, tap/press an instance, use Cross/Circle, scroll a list with two fingers, and tap Search to try the native keyboard. Check whether the new arrow is clear and clicks at its tip. No gameplay exercise or world reset is required for this input test. Keep FTP enabled and report the first failing gesture if any.
