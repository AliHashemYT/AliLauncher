This is a genuine OpenAL Soft 1.24.3 playback backend, registered as `orbis` in a
private archive-verified upstream copy. The original pinned source, previous
recipes, console packages and reports stay untouched. The two registration edits
are recorded with original and patched hashes in each build directory.

The `BackendBase` implementation uses the verified public OpenOrbis SYSTEM user
255, MAIN port index 0, 48 kHz stereo S16, 256-frame periods. OpenAL mixes source
audio into a guarded block and the immutable Diagnostics 1.41 PCM adapter copies
it into aligned owned storage. One worker opens, writes, waits, silences and closes
the port. Pause/stop joins the worker; resume obtains a fresh port. Unsupported
device names, capture and a second MAIN owner are rejected.

Output/wait failures disconnect OpenAL and stop further mixing. Close receives one
bounded retry. If both calls fail, the still-owned port allocation is retained
for process lifetime and further acquisition is forbidden. This deliberate
retention avoids freeing memory firmware might still consume; it does not claim
successful cleanup.

Run from the repository root:

```
python native/audio/openal-loopback/orbis-backend/build.py
python native/audio/openal-loopback/orbis-backend/build.py --native
python native/audio/openal-loopback/orbis-backend/link.py
```

The PC reference builds and executes the real registered OpenAL implementation
with supplied typed firmware responses. It checks nonzero mixer PCM, worker
ownership, pending-buffer stability, pause/resume, failed open, failed submit,
failed wait, a successful Close retry, and persistent Close quarantine. It opens
no PC audio device and proves no PS4 or audible output. The native build compiles
the same backend and strict-links a small smoke harness to public SDK imports.
The harness is not packaged or executed; returning normally from its `main` must
not be treated as a verified PS4 application exit procedure.

Console execution of this backend, Java/LWJGL OpenAL integration, audible output,
and Minecraft sound are still pending. The earlier 1.41 native PCM calls returned
success on the console, but the user heard no tone.

OpenAL Soft is pinned by the original `../sources.lock.json`, with archive
SHA-256 `dd733d74c33b106b90f83a0e0e9917b39aa401162ff8da23d7948615dcb92ef7`.
Its `COPYING` (GNU Library GPL v2 or later), `LICENSE-pffft` and per-file notices
remain in every copied source tree. The added backend/factory are offered under
GNU Library GPL v2 or later. Public OpenOrbis interfaces are used; no Sony SDK
headers, binaries or confidential material are required.
