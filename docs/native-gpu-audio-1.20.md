# Native GPU and Java audio1.20

GPU1.19 produced the native and Java GPU patterns and a user-reported quiet tone, then crashed. Two source-associated traces reached63/67 successful real PCM writes but neither reached PCM close, Java audio return, or JVM destruction. The actual failing function remains unknown.

This candidate preserves the real Java fixture, OpenAL Soft backend, AudioOut adapter, VM and working GPU paths. A private copy of the static OpenAL provider redirects19 specifically named AL/ALC addresses through typed, transparent entry/return wrappers. All other addresses and unknown-name behavior remain delegated to the original OpenAL resolver. The real alGetProcAddress path also returns these typed wrappers; no desktop fallback or fabricated success is used.

PC verification runs the exact new provider and observers through genuine LWJGL Java calls and source-built OpenAL Soft, with explicit typed firmware responses. Successful PC cases exercise all19 wrapped functions,33 calls each; the failed-native-open case exercises cleanup. This establishes observer routing and PC behavior only.

Native Play stays locked. No Minecraft world, sustained playback, performance or full OpenGL conformance is established. The package is experimental; install and launch manually, with FTP used only for delivery and logs.
