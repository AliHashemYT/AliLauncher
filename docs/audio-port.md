# Native audio foundation

The target remains a base PS4 on firmware 11.00 with Minecraft 1.20.1/Fabric and Java 17. The new PCM adapter compiles and strictly links against the public OpenOrbis 0.5.4 AudioOut/Sysmodule imports. Its Windows reference executes the production adapter with typed SDK declarations and supplied firmware responses. This establishes API, buffer and lifecycle behavior on PC. Console audio and Minecraft sound remain unverified.

Run `python native/audio/test-pcm.py` from the project root. The latest `artifacts/audio-pcm-reference.json` records 2149 checks, the two Orbis objects, strict link, source/header/tool hashes and the PC formatted report. Runs use new timestamped folders under `D:/PS4-Java-Builds/audio-pcm`; no existing package is modified.

## PCM adapter

`native/audio/orbis_pcm.h` exposes an original sink owned by one thread. Zero-initialize `Ps4JavaPcmDevice`, then use `ps4java_pcm_open`, `ps4java_pcm_write`, `ps4java_pcm_set_muted`, `ps4java_pcm_drain` and `ps4java_pcm_close`. Writes accept 1–256 stereo frames and copy signed 16-bit interleaved PCM into aligned owned storage. Every native submission contains exactly 256 frames at 48000 Hz; short writes have a silent tail. Muting drains previously submitted data and makes subsequent writes silent.

Only the thread that opened the port may operate it. A queued buffer remains unchanged until the native drain acknowledges completion. A failed wait blocks further writes. Failed submit/close paths retain the port or buffer until successful cleanup; callers must keep device storage alive. Close mutes, submits a final silent block when possible, drains and releases the handle. It attempts native Close even when an earlier drain fails. It preserves the first failure and avoids duplicate native Close calls after release.

The adapter submits a bounded amount of data and has no background worker. The synchronous firmware output/wait calls have no cancellation/deadline interface in the public header, so a firmware call that never returns cannot be given a safe application timeout by this adapter. Future streaming integration must respect that ownership limit.

The reference tests cover exact public parameters and handle ownership, padding, source alias rejection, overflow sizes, muting, a real foreign thread, module/init/open failures, uncertain failed submissions, waits that fail before acknowledgement, close failure/retry, canaries and repeated lifecycle. They do not supply prerecorded successful hardware results.

## Automatic console probe interface

`native/audio/audio_probe.h` exposes:

```cpp
int ps4java_audio_probe(int user, Ps4JavaAudioProbeReport* report,
                       void (*trace)(const char*));
int ps4java_audio_probe_format(const Ps4JavaAudioProbeReport* report,
                             char* output, size_t capacity);
```

The probe generates a 440 Hz triangle tone at peak amplitude 2048/32768, with fades at both ends. It submits 96 tone blocks plus leading/trailing silence: 24576 tone frames, 25088 submitted frames, about 0.52 seconds in total. No keyboard, mouse or controller exercise is required. It uses static PCM storage so a failed cleanup cannot leave firmware consuming a returned stack buffer.

Required imports are `libSceAudioOut` and `libSceSysmodule`, plus the existing libc/kernel support. The AudioOut import is new to a future package; it has not been added to the frozen 1.39 package.

Markers, in order:

1. `Audio PCM native open`
2. `Audio PCM tone begin`
3. `Audio PCM tone returned`
4. `Audio PCM native close`
5. `Audio PCM native close returned`

JSON separates API submission from audibility. `audioOutPcmSubmitted` can become true only in the production Orbis build after the exact successful PCM/accounting/cleanup checks. `audibleToneConfirmed` and `javaOpenALVerified` stay false. The reference build is explicitly marked as a PC source and cannot claim hardware submission. Native Play remains locked.

## Public source and license research

Run `python native/audio/audit-sources.py` to reproduce the pinned public research under `artifacts/audio-source-reference.json`. References are saved outside the source tree, rather than vendoring implementations.

- [OpenOrbis audio sample](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/tree/master/samples/audio-wav) and its public AudioOut types establish the main-port 256-frame/48000 Hz/S16-stereo call pattern. Credit belongs to OpenOrbis and its contributors. The installed 0.5.4 SDK headers/sample/build file/license are hash-bound. The toolchain repository license is GPLv3; no Sony SDK or firmware library is copied into this work.
- [OpenAL Soft 1.25.2](https://github.com/kcat/openal-soft/tree/b2c48f7718ef3fcf67921a8b6534c4914e328970) is pinned to `b2c48f7718ef3fcf67921a8b6534c4914e328970` for research. Its README describes LGPL licensing; COPYING contains GNU Library GPL version 2. Its current build requires C++20. A future port must audit per-file terms and satisfy the applicable LGPL distribution/relinking requirements before importing or linking it. It is not yet built or linked here.
- [liborbis audio](https://github.com/orbisdev/liborbis/tree/d0b11bdbd1a5ddab02cf534d145208561407847e/liborbisAudio) is pinned to `d0b11bdbd1a5ddab02cf534d145208561407847e`. Credit: Antonio Jose Ramos Marquez, known as bigboss/psxdev, and contributors. The reviewed root tree has no LICENSE/COPYING file and the audio source/header have attribution without an explicit grant. They are API/research references; no implementation is copied or linked.

The search did not establish a maintained, verified OpenOrbis-native OpenAL Soft port. That absence is a research observation, not a proof that none exists. Emulator-side desktop OpenAL output and PS5 projects do not establish native PS4 compatibility.

## Route to Minecraft sound

The PCM sink is not an OpenAL implementation. Minecraft calls LWJGL 3.3.1's OpenAL/ALC bindings, so the next milestone is a real mixer/context/source/buffer implementation, native symbol provider and Java JNI tests.

OpenAL Soft is the principal upstream candidate. Its loopback extension can first validate mixed stereo 48000 Hz/S16 PCM offline and feed this sink. Normal Minecraft device/context behavior still requires an Orbis playback backend or a carefully tested compatibility layer; merely exposing loopback functions is insufficient. The modern C++20 library support, mixer threads, scheduling, device loss, gain, buffer queues and shutdown must be validated against the Orbis runtime.

After the native tone succeeds on hardware, test OpenAL context creation, buffer upload, playback and queueing from actual LWJGL Java, then audio cleanup with the joined game worker. Keep API submission, an audible hardware observation and actual Java OpenAL execution as separate evidence gates.
