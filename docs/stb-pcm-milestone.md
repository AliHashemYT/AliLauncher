# Image decoding and native audio milestone

The target remains native base PS4 firmware 11.00, Java 17, Minecraft 1.20.1
and Fabric. Diagnostics 1.40 adds automatic image and native PCM checks to the
already verified Java software-frame path. The physical keyboard/mouse test
from 1.38 is retained; it is not repeated.

The source-built LWJGL 3.3.1 STB module contains all 215 generated JNI exports
and its separately negotiated JNI 1.8 OnLoad hook. The private VM table now
contains 4,276 bindings, preserving every previous 4,060 entry. Only the native
registry member changes in the HotSpot archive; the other 503 members remain
byte-identical. The registry capacity increases from 4,096 to 8,192, with an
explicit STB OnLoad allowlist entry. The production resolver passes 16,662 PC
publication, lookup, boundary, malformed-name and replacement checks.

The complete generated Java STB API is compiled from pinned upstream commit
`ad602750ad87939276d1889b28a757061e90715b`. The core loader gains only a permitted
`lwjgl_stb` name; other core JAR entries are unchanged. STB selects this raw
built-in name on Orbis while retaining normal desktop behavior.

Actual desktop Java/JNI tests cover PNG metadata and exact RGBA/RGB pixels,
native callback PNG encoding followed by decoding, truncated/corrupt input,
bounded native resizing, rectangle packing, invalid font headers and repeated
allocation/free cleanup. Four Java cases pass 648 checks. The C++ JNI runner
passes ten cases/162 checks with real VM creation and destruction, including
wrong JAR/hash/origin, missing natives and corrupt image failures. A separate
one-VM test executes the existing frame worker (31) followed by STB (255),
with four acknowledged software swaps and native cleanup. These PC checks alone establish neither console execution nor glyph/Vorbis support.
The separately retained Diagnostics1.40 run now confirms all eight Java image
groups (255) on the PS4, together with four software frames and normal exit.
See `artifacts/console-launch-1.40-stb-pass-audio-failed.json`.

The original OpenOrbis AudioOut adapter owns a fixed 256-frame stereo S16 block
at 48 kHz. It copies PCM into owned storage, drains submissions, handles mute
and close, rejects other thread owners, and retains pending storage when
cleanup fails. Typed SDK PC tests pass 2,149 checks with canaries and failure
paths. The automatic probe submits a roughly half-second quiet 440 Hz tone
with fade edges and silence. A successful firmware submission does not prove
audibility. Java OpenAL is a separate unfinished port.

On the actual1.40 console run, the AudioOut module and initialization returned
zero, but port opening returned `0x809B0001`; no PCM blocks were submitted.
The original probe left its guard/handle summary unset on that early return,
which does not prove memory corruption or a leaked open port. Diagnostics1.41
uses the public samples' system-user route (255), records the requested and
selected user IDs, and reports early failure cleanup accurately. It passes
2,254 typed SDK checks and builds for Orbis. The retained 1.41 console run
`1791895438128-102-1561674` opened the system-user port, submitted 98 blocks
(25,088 stereo frames), drained them and closed with no output errors. Java
STB returned 255 again, four software frames completed and the user confirmed
normal exit. See `artifacts/console-launch-1.41-success.json`, bound to package
SHA-256 `36b6e22fead5b3720e0deccaec45a9fd11b2d5e563d1af08fca5c6405934db3c`.
The user heard no tone, so audible output remains unverified despite successful
AudioOut API submission. This result does not establish Java OpenAL playback.

The STB headers' original MIT/public-domain notices are preserved in the API
JAR and native source build inputs; LWJGL's BSD license is retained. Public
OpenAL Soft source is investigated as a future LGPL dependency, and is not
linked into this PCM adapter. No proprietary SDK or Minecraft game data is
added.

## Reproduce the checks

```powershell
python native/lwjgl/stb/build-runtime.py
python native/lwjgl/stb/test-registry.py
python native/lwjgl/stb/test-java.py
python native/lwjgl/stb/build-runner.py
python native/lwjgl/stb/test-runner.py
python native/lwjgl/stb/test-same-vm.py
python native/audio/test-pcm.py
python native/lwjgl/stb/build-console-1.40.py
python native/lwjgl/stb/test-console-1.40.py
python native/lwjgl/stb/test-receipt-schema-1.40.py
python native/lwjgl/stb/stage-console-1.40.py --validate-only
```

Builds use unique output directories; the package builder preserves an
existing 1.40 directory. Package hashes, fixture hashes, source/compiler
bindings, emulator scope and exact retained console run IDs stay separate.
The stager uploads only this project's checked PKG and verifies FTP readback;
installation, launch and exit remain manual.

GPU work is separate. A matching public Mesa-PS4 RADV/Zink/EGL source set now
compiles, and a hardware-only Vulkan shader draw/readback probe strict-links.
Its CPU/desktop/software-device rejection tests do not establish a working
PS4 GPU. No GPU implementation is substituted into the verified softpipe
runtime. Console GPU selection, rendering, native EGL presentation, Java
integration and performance still require evidence. Native Play stays locked.

A separate `PSJV00003` version 1.00 experimental GPU application is now
packaged. Its 108 extracted payloads, SELF/OELF structure and SDK import
mappings passed static checks. It draws offscreen and reads pixels back; it
has no dashboard or television presentation. The package includes its pinned
public source archives, applied patch snapshots and component notices.
`artifacts/gpu-prototype-package.json` explicitly records a changed historical
builder script, so full source-build reproducibility has not been established.
The bound executable and every strict-link input still match their receipts.
Neither packaging nor PC device-rejection checks establish console GPU success.
