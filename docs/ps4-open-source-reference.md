# PS4 homebrew reference findings

The 1.03 hardware photo shows sandbox state 1 and ENOENT for all eight
`/mnt/usbX` directories and markers. The user confirms Circle now exits
successfully. This establishes the exit result, but not USB visibility under
other paths. The report does not separately identify which title was closed.

The following source review focuses on filesystem access and application
lifecycle. It is not an exhaustive audit of every PS4 homebrew application.
Pinned source files and SHA256 receipts are recorded in
`artifacts/ps4-reference-review.json`; local research copies remain in `.deps/`.

| Project | Finding | Use here |
| --- | --- | --- |
| [Payload Guest](https://github.com/Al-Azif/ps4-payload-guest/blob/f73b7fc701ff1b91e40369486325b440b5816c9e/src/PayloadsView.cpp) | `RefreshPayloadList` selects `/usbX` inside the sandbox and `/mnt/usbX` with global access, for slots 0–7. | Version 1.04 probes both namespaces and remembers the selected path for every export. |
| [Apollo](https://github.com/bucanero/apollo-ps4/blob/a4d02d177bf9978bf382bdc500aac8b8679491b6/source/orbis_jbc.c) | `initialize_jbc` obtains broader process filesystem access through libjbc; original credentials are restored during termination. | Explains why another homebrew application's `/mnt` access does not imply ours has it. No libjbc code is linked in 1.04. |
| [PS4 Cheats Manager](https://github.com/bucanero/PS4CheatsManager/blob/248e8f23538b4e57e7ec73ac4bd2eca96f2180b5/source/main.c) | Initializes its homebrew filesystem environment and closes via the System Service `exit` target. | Retain the 1.03 shell exit path that the user reports working. |
| [libjbc](https://github.com/bucanero/ps4-libjbc/tree/835fe016ff0ae5dd89b9249f39cc0fe093fd07dd) | Supports credential operations and mounting filesystem paths inside a sandbox; implementation depends on homebrew kernel services. | Reference for a future adapter only if both ordinary USB namespaces fail. Its kernel behavior cannot be validated with our emulator mount fixture. |

Our implementation uses these interface facts in original code. GPL application
sources are research references, not linked launcher dependencies.

Version 1.04 keeps the marker requirement and writes only known files under
`ps4java/`. Triangle cycles dashboard → sandbox USB page → global USB page →
dashboard. Each page names the namespace being tested. It does not change
credentials or create USB mount directories. The alias change is a plausible
fix supported by Payload Guest, pending real-console export evidence.

Other useful existing components include Apollo's SDL2 integration and the
[OpenOrbis library ports](https://github.com/bucanero/oosdk_libraries) for
images, archives, audio and HTTP. These are candidates for the remaining native
launcher adapters, not evidence that a PS4 Java or OpenGL runtime is available.
The older HTTP/TLS ports require a separate current TLS compatibility review
before using them for Microsoft authentication.

The accepted runtime strategy remains OpenJDK 17 Zero first, Mesa 25.0.7
OSMesa/softpipe second, then LWJGL and vanilla Minecraft. Zero avoids requiring
JIT for the first JVM milestone; software rendering avoids requiring an
accelerated GNM translation backend for the first OpenGL milestone. Neither
port is implemented by the USB or exit fixes. Performance remains unmeasured.

## Version 1.04 failure and corrected packaging

The 1.04 console logs retrieved through the user's GoldHEN FTP server establish
that all 16 candidate mount paths were invisible to the app. Its eight
foundation probes passed. The physical USB was back on the PC during FTP
retrieval, so the FTP mount listing does not establish its earlier mount state.

The earlier review missed an essential part of Payload Guest's build: it passes
`--authinfo` to create-fself. The
[0.96 → 0.97 change](https://github.com/Al-Azif/ps4-payload-guest/compare/v0.96...v0.97)
adds this authentication template while removing libjbc; the
[release notes](https://github.com/Al-Azif/ps4-payload-guest/releases/tag/v0.97)
identify USB access without that library. Merely copying its path selection was
an incomplete implementation of that method.

Our preserved 1.04 SELF signature/authentication blocks are entirely zero.
Version 1.05 supplies the same 136-byte template found in the pinned OpenOrbis
`samples/piglet/Makefile` and Payload Guest. `self-authinfo.hex` and its SHA256
lock record the data. The existing application authentication ID is retained;
create-fself embeds that ID when serializing the template. This changes package
authentication metadata, not the USB path code or the confirmed shell exit
path. No libjbc or custom kernel syscalls are added.

The validator now checks the actual serialized block, including length, ID,
capability bytes and padding. Regression tests reject both old production
executables and corrupted new blocks. Both new packages were extracted and
checked against their staged payloads. Three emulator regressions passed with
the existing explicit exclusions. These checks verify the packaging omission
is corrected; they do not establish how firmware 11.00 will apply permissions.

For subsequent console results, use the read-only log helper:

```powershell
python scripts/read-ps4-diagnostics.py --host 192.168.1.15 --port 2121
```

No remote files are changed by that helper. Java/OpenGL/gameplay remain unavailable.

## Version 1.05 console startup regression and 1.06 candidate

FTP logs from the user's firmware 11.00 console show `/usb0 READY: 0` in both
1.05 apps. The marker was opened through native and libc APIs, and the write/fsync
probe completed. This establishes USB access and the write probe, not the later
Square export: Diagnostics crashed before reaching the dashboard. Six non-display
foundation probes completed successfully; display and Pad have no completed result.
Both apps stopped before the first `sceVideoOutOpen` return log. The kernel log
tail confirms the shell mounted USB at `/mnt/sandbox/PSJV00001_000/usb0`, but it
does not contain a fault address or backtrace.

The packaging review missed Payload Guest's explicit service startup sequence
in [main.cpp](https://github.com/Al-Azif/ps4-payload-guest/blob/f73b7fc701ff1b91e40369486325b440b5816c9e/src/main.cpp).
Version 1.06 loads VideoOut, User Service and Pad before their APIs, preserves each
load code, and avoids using a service whose load failed. This is a candidate fix
for unresolved service initialization, not a proven explanation of the native crash.
Diagnostic display initialization now records each call and return.

The old capability file was left over from 1.04. Version 1.06 replaces it at
main entry, labels version/run identity, records not-run probes, and persists
partial results before display. The FTP reader accepts probe results only when
the log and report have matching identity. Legacy reports remain unverified.
See `artifacts/console-launch-1.05.json` for the actual console outcome and
`artifacts/emulator-evidence-1.06/` for emulator checks. Console startup in 1.06
was subsequently verified on the user's console: all eight foundation probes
passed and the dashboard was reached. Square export returned zero; the exported
USB capability file was read back over FTP and matched the current version/run
and local SHA256. See `artifacts/console-launch-1.06.json`. Boot Control 1.06 was
not tested on the console. The exit request is logged, but a clean shell return
was not independently confirmed. JVM, OpenGL and Minecraft remain unavailable.
