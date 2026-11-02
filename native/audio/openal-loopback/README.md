# Real OpenAL mixer foundation

This is a source-built **PC correctness reference**, separate from the native
PS4 AudioOut adapter and the frozen diagnostic packages. It uses unmodified
OpenAL Soft 1.24.3 at commit `dc7d7054a5b4f3bec1dc23a42fd616a0847af948`.
The exact public archive SHA-256 is recorded in `sources.lock.json`; all 414
upstream files are checked against that archive before compilation.

The static library has its desktop output backends disabled. The real
`ALC_SOFT_loopback` device still performs OpenAL buffer/source processing and
mixing into owned, guarded blocks: 256 frames, stereo S16, 48 kHz. This format
matches the existing native PCM adapter's contract. No AudioOut submission or
Java API integration is performed by this reference.

`artifacts/openal-loopback-reference.json` records 1,193 actual-library checks:
silent output, nonzero bounded tone energy, pause/resume, invalid formats and
sizes, block guards, 24 repeated context lifecycles, and zero remaining owned
sources/buffers/contexts. It rendered 11,776 PCM frames. This proves PC mixing
and cleanup, not console audio, audibility or Minecraft compatibility.

```powershell
python native/audio/openal-loopback/fetch.py
python native/audio/openal-loopback/build.py
```

Each build uses a new directory beneath `D:/PS4-Java-Builds/openal-loopback`.
The report binds the source archive, every upstream file, local recipe/test,
compiler/tools, static library, executable, command logs and license texts.
The complete upstream source retains its original notices and `COPYING`
(GNU Library GPL v2; individual source notices specify applicable versions),
plus the PFFFT notice. Component licenses remain in the source archive.

The same upstream mixer now compiles into an Orbis ELF static archive using
OpenOrbis C++ headers ahead of the C headers and the public compatibility
overlay. The build selects upstream's pthread TLS path because this SDK lacks
the C11 `tss_get` implementation. Cross-configuration feature checks compile
only; they do not establish that a firmware function works. The result is
recorded in `artifacts/openal-orbis-mixer-build.json`.

The loopback reference also strictly links into an Orbis executable with the
public CRT, compatibility overlay, libc++ and SDK import stubs. The import
audit rejects missing strong providers and preserves the existing optional
weak memory query. This result is in `artifacts/openal-orbis-mixer-link.json`.
The executable has not been packaged or run on the PS4; compilation and link
success do not establish runtime ABI, mixing, output or Java compatibility.

```powershell
python native/audio/openal-loopback/build-orbis.py
python native/audio/openal-loopback/link-orbis.py
```

Next: run the mixer on Orbis, implement a genuine OpenAL AudioOut
backend using the already-tested PCM ownership rules, then wire and test the
LWJGL Java function provider. Playback should be tested after a visible frame;
the earlier startup-only tone's missing audibility has not been explained.
Native Play remains locked.
