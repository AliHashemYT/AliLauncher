# Native launcher USB input (1.86)

Additive input code; frozen 1.85 files remain untouched. Evidence:
artifacts/native-launcher-input-reference-1.86-v2.json.
Status: PC verified and Orbis compiled; physical launcher USB input is unverified.

## Integration

Compile model.cpp, orbis_input.cpp and r4_bridge.cpp as C++17. Includes:
native/launcher-v186/input, native/launcher-v185/r4, native/lwjgl/glfw/devices.
For a new compatible UI, replace the r4 include with that UI/header directory.
The working engine already supplies the guarded physical HID readers and keyboard
loader. Strict link must resolve ps4java_glfw_read_orbis_keyboard,
ps4java_glfw_read_orbis_mouse, ps4java_glfw_orbis_key_char and
ps4java_glfw_load_keyboard. Do not link duplicate definitions.

After existing UserService/GetInitialUser and DS4 setup:

    #include "r4_bridge.h"
    orbiscraft::PhysicalInput physical;
    orbiscraft::Input input;
    orbiscraft::LegacyBridge bridge;
    orbiscraft::Events usb;
    input.viewport(1280,720); // Physical output dimensions; logical UI stays1280x720.
    int hidCode=physical.open(user); // Optional USB failure does not disable DS4.
    bridge.gamepadUsed(ui);

Each frame, keep the existing DS4 edge/repeat algorithm and handle actions from
both devices through the same existing Play/clone/exit handler:

    usb.clear();
    physical.poll(input,usb);
    int next=0;
    if(pressed&&!copying) {
        next=lc_input(ui,store,pressed,&selected);
        bridge.gamepadUsed(ui);
    }
    if(!next) next=bridge.input(usb,ui,store,&selected,copying);
    // Existing next==3 clone worker, next==1 Play, next==2 exit handling.
    bridge.draw(frame,font,ui,store,connected,copying,input.mouseConnected());

Never overwrite a nonzero DS4 action with the USB result. During async copying,
poll USB but suppress UI actions. Before frontend exit/loadexec:

    usb.clear();
    int hidClose=physical.close(&usb,&input);
    // A failed close must stop game handoff and use the existing cleanup error path.

PhysicalInput owns only keyboard and mouse, never the frontend's DS4 handle.
It retries optional device open/read failure independently every two seconds,
releases held input on disconnect/error, and quarantines ABI corruption or failed
close instead of reopening on top of an unclosed handle.

## Generic API for the new pages

UiInput is independent of LcUi. Call begin(), register visible Region rectangles
with stable positive IDs/values, then consume Events into Actions. Later regions
win hits. For a modal, omit background regions. Regions support hover, focus,
left activation, right context, wheel and optional drag. Activation requires
press/release on the same region. The software cursor uses the identical logical
position as actual hit testing.

TextEdit handles UTF-8, Shift selection, Ctrl+A, arrows/Home/End, Backspace/Delete,
Enter/Escape and Tab. TextField regions receive KeyboardEvent actions; apply()
reports Accepted/Cancelled instead of deciding what application action follows.
UiInput handles Tab/Shift+Tab, Enter/Space activation and Escape outside editing;
directional Navigation actions retain page-specific selection.

drawCursor maps logical1280x720 coordinates into a bounds-checked actual720p or
1080p buffer. No desktop cursor plane or PC input forwarding is used.

## R4 bridge

Exact clickable sidebar/cards/Play/settings; wheel instance/page selection;
actual right-click clone/rename/memory/recoverable-delete menu; clickable naming
keyboard; physical name editing and caret; physical search field.
Shortcuts: Ctrl+N create, Ctrl+D clone, F2 rename, PageUp/PageDown pages.
The parent must connect search to the actual catalog; r4's placeholder browser
does not become a functional catalog merely because typing now works.

## Evidence and limits

Host tests execute the actual r4 store, UI and bridge: real click Play, context
clone, physical naming, UTF-8 range edits, repeat bounds, release, Tab focus,
disabled/busy handling,1080p coordinate mapping and cursor bounds.
The same Orbis adapter also runs against a firmware-service fixture to check
partial-open, bounded retry, hotplug/reconnect, ABI quarantine and failed-close
ownership. All three target C++ units compile against actual OpenOrbis.

These checks do not prove physical USB hotplug, input or lifecycle on PS4.
The existing native frontend outputs720p;1080p coordinate testing does not prove
native1080p launcher output. The old font has ASCII glyphs: UTF-8 storage works,
but other glyphs render as replacement and store name policy may reject them.
Keyboard reports may indicate service availability before physical typing.
