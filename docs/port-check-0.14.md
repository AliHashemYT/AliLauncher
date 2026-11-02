# Port Check 0.14 â€” surface extent repair and early startup evidence

AliLauncher â€” created and maintained by AliHashemYT.

Physical 0.14 execution is pending. This is an isolated Java25/LWJGL/Vulkan
diagnostic, not Minecraft26.3 or a gameplay/performance result.

## Confirmed 0.13 failure

Both matching console runs failed with `java.lang.AssertionError: real WSI
extent` at `Native25Lwjgl.java:112`. The first exception was preserved; the
completion error was secondary. The JVM was successfully created, selected C1
checks passed (flags31), LWJGL JNI ran, and the SDL window/device setup reached
the surface-capability assertion. No swapchain or triangle was created and
VideoOut reported zero submitted/acknowledged frames.

| Run | Java exception | JVM destruction | Worker join | Home request |
|---|---:|---:|---:|---:|
|2502600184|3.804232s|3.809730s, code0|3.843254s, code0|3.843857s, code0|
|2519083255|3.920440s|3.926022s, code0|3.996905s, code0|3.997524s, code0|

Neither run hit the watchdog or recorded a fatal native fault. Each had two
managed JVM signal observations. This is a failed Java assertion followed by
orderly shutdown, not a native-crash or presentation pass. Native wrapper code92
means EPROTO after the Java exception here; it is not the stable launcher's
15-file preflight error92.

Installed `/system_data/priv/appmeta/ALIP26301/param.sfo` independently reports
APP_VER/VERSION0.13. Its runtime build ID and all image/JAR hash checks match the
delivered0.13 candidate. See [sanitized physical evidence](evidence/port-check-0.13-physical.json).
Raw per-run console logs remain outside Git.

## Repair and diagnostics

The Java translation incorrectly required a fixed1280x720 `currentExtent`.
[Vulkan's surface-capability contract](https://docs.vulkan.org/refpages/latest/refpages/source/VkSurfaceCapabilitiesKHR.html)
allows UINT32_MAX/UINT32_MAX to delegate the size to the application. The working
native helper already supported that case. Numeric0.13 capability values were
not logged, so their exact values are not presented as directly measured.

0.14 uses actual SDL pixel dimensions for the undefined case, validates unsigned
minimum/maximum bounds, respects fixed extents, rejects malformed/mixed sentinels
and keeps this diagnostic strictly at720p. It does not relax swapchain limits or
fake presentation success. Raw current/min/max/chosen extents are now logged.

A new tiny native startup log is created before SystemService/JVM initialization.
It records native entry, service initialization, log opening, worker/hash gates,
JVM creation/destruction and shell exit. Named Java/JNI markers additionally
cover Vulkan instance, surface, physical device, logical device, capability
selection, swapchain, pipeline, first submit/draw/present/VideoOut acknowledgment
and cleanup. Detailed markers are limited to setup and the first frame.

Per-image presentation semaphores, bounded waits, pending-work cleanup deferral
and first-exception preservation from0.13 remain intact. No native drawing helper
is linked; the native bridge observes actual VideoOut acknowledgments.

## Checks and manual test

- PC selector checks:6 accepted +18 rejected cases, including the exact undefined
  extent case rejected by0.13. Tests execute the production Java selector.
- Real Windows Java25/LWJGL Vulkan draw/present and four injected failure paths
  passed. This does not establish Orbis execution or PS4 performance.
- The strict native Orbis compile/link passed. Final committed-source package,
  full payload extraction/hash verification and FTP delivery are recorded in the
  separate candidate receipt when complete.
- The collector is restricted to matching-build Port Check logs; synthetic
  collector/parser checks are distinct from physical PS4 evidence.

Install only the delivered0.14 PKG over the separate **ALIP26301 Port Check app**.
Expect a colored triangle on changing backgrounds for about12seconds, then Home.
Allow up to3minutes total and report triangle/colors, Home, PS4 error or black
screen. Keep FTP enabled. No account sign-in, world loading or input exercise is
needed. A Home return alone does not pass the test.

The working **PSJV00004** launcher, Java17 runtime, accounts, instances, worlds,
mods, saved settings and rescue packages are outside this test. Private local
build inputs remain an inherited developer dependency, not an alpha-ready claim.

## Verified delivery

`/data/pkg/AliLauncher-26.3-Port-Check-0.14.pkg` — 82051072 bytes. Full FTP readback matched
SHA-256 `51bbabf09b05590390684bbb9f44069284bf5a91ce8ec91c0c39d0282b04ad4f`.

Source: `da789ffaa726a5d6f2816117f2cc77e8da1e23dc`, branch `experimental/java25`.
Build: `alilauncher-java25-vulkan014-f4fe895dbcb24fab`. All 176 extracted payload hashes matched.

[Sanitized candidate receipt](evidence/port-check-0.14-candidate.json).
Physical operation is pending; the successful host run is not a PS4 pass.
