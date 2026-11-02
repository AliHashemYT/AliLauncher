# PS4 capture, local controller helper, and Diagnostics 1.15

PS4 frames from OBS Virtual Camera and USB2 Video (345f:2131) were verified earlier.
The user requires direct tool observations without saving capture files.
Computer initializes and reads OBS controls, but pixel
capture of both the main window and the source projector currently times out.
The user moved the feed to SplitCam; that window also returns the same capture
timeout. SplitCam is now an allowed Computer observation source alongside OBS.
The user subsequently selected the existing Edge feed tab at
`https://webcammictest.com/`. Browser observation succeeds there: USB2 Video
(345f:2131) is selected, the video exposes 1920×1080 frames and advancing media
time, and a reviewed 120 ms Circle input visibly returned Settings to the PS4
home screen. Explicit release and disconnect succeeded. Use this pinned Edge tab
for current navigation; native window viewing remains unavailable.

The subsequent remote cycle launched the installed Diagnostics 1.15, retested,
exported logs to `/usb0/ps4java`, and exited visibly to the home screen. FTP evidence
in `artifacts/console-ftp-20261007-071903-645886` matches run
`1791350229019-71-1428472`, confirms successful thread/clock retests and USB export,
and contains the shell exit request. The controller then released and disconnected
with exit code 0. No browser capture image files were saved. This proves remote
execution of the installed app; automated package installation is still unverified.

The 1.15 hardware run `1791344937065-71-1435067` is bound to package SHA256
`0aed0b6f98e14517ce2e09e732047c768c75298220095c3e8936048168226c54`.
The console passed signal delivery, the 64-byte context prefix, executable-range
containment for the saved PC and control function, original handler restoration,
all seven file-I/O checks, and the existing graphics/native component probes.
Module metadata remains rejected: handle 0, `info_size`, returned size 0 versus
expected 352. This rejection no longer changes the independent signal/range results.
Circle returned normally, confirmed by the user and a captured PS4 home screen;
the matching FTP log contains the shell exit request. GoldHEN's home-screen title
overlay still shows 1.14; the application's dashboard and matched run report show
1.15. Java/JNI execution and Minecraft gameplay remain unavailable.

Evidence is in `artifacts/console-launch-1.14.json`,
`artifacts/console-launch-1.15.json`, `artifacts/openjdk-protection-context-console.json`,
and `artifacts/ps4-capture-control-console.json`. Subsequent pairing and bounded
controller verification are recorded in `artifacts/ps4-controller-console.json`.
The source FTP folders retain
run IDs, logs, capability JSON, file hashes, and original data-only outputs.

## Observation

Use the successful Edge feed view, or a successful Computer OBS/SplitCam view.
The controller wrapper defaults to `--source computer`; it does not invoke FFmpeg
in this mode. The ignored local `observation.json` policy also disables saved
captures for the optional `card` and `obs` modes. Do not change that preference
without the user's authorization.

The following FFmpeg commands describe the earlier capture path. Do not run them
under the user's current direct-view preference:

```powershell
python scripts/bootstrap-ps4-capture.py
python scripts/ps4-capture.py inspect
python scripts/ps4-capture.py snapshot
python scripts/ps4-capture.py snapshot --source obs
```

The card is selected by its enumerated USB identity, with 720p/30 MJPEG preferred.
OBS selection is explicit and uses its enumerated filter identity. Current OBS
output is 2560×1440 at 60.0002 FPS; this is the actual exposed mode, not a claimed
720p source. Capture waits for 15 frames and writes a timestamped PNG/hash sidecar.
It rejects duplicate devices, missing devices, unsupported modes, busy devices,
timeouts, almost entirely black frames (99% below the configured luma threshold),
and existing destination files. Black rejection prevents navigation during boot or
lost visible signal; it does not prove a non-black OBS source is not frozen. It
never selects an unrelated webcam.
Avoid saving Add Device PIN screens into diagnostic evidence.

## Controller build and pairing

```powershell
python scripts/build-ps4-remote.py
python scripts/test-ps4-remote.py
python scripts/ps4-remote.py account-check
python scripts/ps4-remote.py pair
python scripts/ps4-remote.py pair --manual-account
python scripts/ps4-remote.py session --source browser --feed-browser BROWSER_ID --feed-tab TAB_ID --feed-url https://webcammictest.com/
```

Use Python 3.12/3.13 and the project's existing LLVM-MinGW, CMake, Ninja, and
nlohmann header dependencies. The build script pins Chiaki-NG 1.10.0 at
`0c4a45df0cae2af2ba2daef84e881850b07038a3`, verifies dependency archive hashes,
builds the upstream protocol library, and records source/binary hashes. It uses
Windows Schannel for curl and OpenSSL for Chiaki protocol cryptography. Source is
AGPL-3.0-only with Chiaki's upstream OpenSSL exception documented in its COPYING;
the separate helper's upstream license is copied alongside the executable.

Pairing reads only the existing PS4 user's eight-byte account ID from a private
file generated by 1.15, then prompts for the temporary Add Device PIN. Credentials
are stored using Windows DPAPI for the current Windows user under ignored
`launcher-data/remote-private/`. PINs/keys/account IDs are excluded from logs, source,
command-line arguments, and standard diagnostic/USB exports.

If the diagnostic API produces no account file, Apollo Save Tool's About page can
independently show the current existing account ID. `pair --manual-account` accepts
that 16-digit hexadecimal display or Chiaki Base64 at a hidden prompt. Hex is
converted as a little-endian uint64, matching the Chiaki account bytes. Invalid,
zero, and all-ones IDs are rejected without echoing them. This option reads an
existing identity; it does not activate or alter PS4 accounts. Account activation
requires a separate decision; this session authorized it only for a new test user.

The original-user API did not produce a usable
non-zero account ID. A read-only OBS view of Apollo 2.3.2's About page independently
confirmed an all-zero Account ID on 2026-10-07. The private screenshot and sidecar
were removed after inspection because the page also displays console identifiers.
The original profile was left untouched. The user subsequently authorized a
separate test profile, completed offline activation and the required reboot, and
restored GoldHEN. Its private eight-byte account file was valid. Local Chiaki
pairing succeeded and credentials are stored through DPAPI. One 120 ms Down press
moved the PS4 Settings selection exactly one row; native press/release, explicit
release, and disconnect acknowledgements succeeded. Launch, retest, export, and
exit were subsequently verified through Edge; automated installation remains
unverified. Keep manual input available
when a reviewed view is unavailable. The current Edge path supplies that view.
FTP remains the diagnostic channel.

### Separate test user setup (completed)

To preserve the current profile, use a separate local `PS4 Java Test` user. Create
and sign into that local user without PSN sign-in or firmware updates. In Apollo,
use User Tools → Activate PS4 Accounts and select only that new test profile.
Apollo's documented flow generates an offline ID; confirm it for the test profile,
exit Apollo, and sign out/in as directed by its usage guide. Check About again to
confirm a non-zero ID before attempting Chiaki registration. Do not activate,
replace, resign saves for, or delete existing profiles. On 2026-10-07 the user
approved creating and offline-activating a separate test user after the read-only
account check. The new `PS4JavaTest` profile was observed selected in Apollo's
activation list; activation and local pairing subsequently succeeded. Existing accounts
remain outside the authorized activation scope.

The saved pairing can be reused without another PIN. Do not re-pair or replace
credentials for routine sessions. The completed one-button test used the earlier
OBS Virtual Camera path; the new direct Computer observation bridge has PC tests
but has not sent a hardware input, because its window view is currently failing.

A browser session pins the exact discovered browser ID, user-authorized tab ID,
and URL through its command-line arguments. Review the visible PS4 frame and
read that tab's video DOM metadata through the browser tool. Supply those values
with `command: observe`, `browser: {family: edge, id, tabId, url}`,
`video: {width, height, readyState, paused, currentTime}`, a unique `screenshotId`
review identifier, the actual observation time, and `reviewed: true`. Browser
views do not expose a native Computer screenshot ID, so their identifiers are
operator-assigned per successful visual review. The wrapper rejects a different
tab/URL, paused/unready video, invalid dimensions, stale review, reused identifiers,
and non-advancing media time across subsequent reviews. Advancing media time alone
does not establish that upstream capture content is unfrozen; inspect the frame
and verify the visible result after every console input. This metadata is an
operator attestation, not independently authenticated video evidence.

A session accepts JSON lines on stdin. In Computer mode, first inspect a successful
Computer window view, then supply its actual window identity, view ID, and capture
time through `observe`:

```json
{"command":"observe","window":{"id":123,"app":"process:C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe"},"screenshotId":"ID_FROM_SUCCESSFUL_COMPUTER_VIEW","observedAt":"ISO_TIMESTAMP_FROM_THAT_VIEW","reviewed":true}
{"command":"press","button":"down","durationMs":120,"approvedObservationId":"ID_FROM_SUCCESSFUL_COMPUTER_VIEW"}
```

These values are placeholders, not valid approvals. Text-only window state and
failed captures cannot approve input. The bridge validates review metadata, OBS
or SplitCam identity, freshness, one-use approval, and replay rejection. It trusts the operator's
assertion that the Computer result was viewed; it cannot independently inspect
Computer's image or detect a frozen OBS source. Re-observe after every input.

Optional FFmpeg modes use `capture` followed by `approvedFrameSha256`; those modes
are disabled by the current local policy. Button duration is 30–500 ms. Review expires in
90 seconds and is consumed by one press. The earlier 30-second window rejected
inputs during capture/view tool round trips; those sessions released and disconnected
without sending the requested button. The 90-second bound accommodates those round
trips and still rejects stale/future frames. Send `release` or `disconnect` to stop.
No sequences are sent blindly. Capture errors, stale approval, malformed replies,
failed release, or disconnection end the orchestrated session. Use this controller
only for the approved project packages; it does not automatically install titles.
Pairing and local connection use upstream APIs, not stock CLI input injection.

## Diagnostic build and checks

The live Edge feed and native Chiaki helper now complete installation, launch,
USB export and clean exit for this project's packages. Diagnostics 1.16 and
1.17 were installed by selecting their exact package rows, confirming replacement
of the existing project title, and inspecting the resulting dashboard version.
All input used fresh reviewed frames and bounded presses. Both sessions released
all buttons and disconnected with helper exit code 0. Version 1.17 passed six
native file-metadata cases, seven descriptor cases and three production module
lookups; Java remains pending. Receipts are in `artifacts/console-launch-1.16.json`
and `artifacts/console-launch-1.17.json`. These two cycles did not retest via Cross;
their component probes ran during startup. The earlier 1.15 cycle retains the
separate Cross thread/clock retest evidence. Current capture/control coverage is
recorded in `artifacts/ps4-capture-control-console.json`, with historical captures
preserved separately. No new image files were saved.

Diagnostics 1.18 subsequently completed a reviewed installation and two launch/
export/exit cycles. The second also verifies Cross platform retest following
the real, blocked JVM startup call. Exactly one JNI creation attempt appears
per run; retest does not retry it. Both helpers released and disconnected with
exit code 0. Evidence is in `artifacts/console-launch-1.18.json` and
`artifacts/console-launch-1.18-retest.json`. No VM or Java execution is claimed.

```powershell
python native/openjdk/build-protection-context-probe.py
python native/openjdk/test-protection-context-reference.py
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/build-ps4.ps1 -JvmProtectionProbe
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts/test-ps4-emulator.ps1 -JvmProtectionProbe -MesaProbe
python scripts/stage-ps4-diagnostic.py --host 192.168.1.15 --port 2121 --jvm-protection-probe --mesa-probe
```

The reference check executes the actual generated probe against 35 injected API
boundary cases. Thirteen PC helper tests check real FFmpeg blank/visible frame rejection,
account conversion/rejection, device isolation, mode parsing,
explicit OBS selection, stale/future/wrong frame rejection, missing credentials,
secret redaction, disabled saved captures, direct Computer review metadata,
one-input/replay behavior without invoking capture, and pinned/live/advancing Edge
metadata rejection. These fixture tests do not
establish working direct Computer video on hardware. Emulator checks passed for the matching build; emulator
signal delivery is unavailable and is not promoted to hardware success. An initial
emulator attempt failed before app entry due to Windows resource exhaustion and
is preserved separately. The final completed run checks real outputs.

References: [FFmpeg DirectShow](https://ffmpeg.org/ffmpeg-devices.html#dshow),
[Chiaki setup](https://github.com/chiaki-ng/chiaki-ng/blob/main/docs/setup/configuration.md),
[Chiaki session API](https://github.com/chiaki-ng/chiaki-ng/blob/v1.10.0/lib/include/chiaki/session.h),
[Apollo's read-only account-ID use](https://github.com/bucanero/apollo-ps4/blob/main/source/settings.c).
Apollo documents the About page and account prerequisites in its
[usage guide](https://github.com/bucanero/apollo-ps4/blob/main/docs/usage.md).
