# GPU1.23 console result

Run1834040, build3148ec97-8ea8-48df-8517-d9cc3dd67f56 passed the strict collector. The uploaded package SHA-256 is56f1bf2c8a80281e42fe6018ccb45cbfaead183e47162b58f3f9d31f285566c8. Raw logs and their exact hashes are retained in [the success record](../artifacts/gpu-window-console-1.23-success.json).

Actual embedded Java17Zero/LWJGL decoded the PNG, built a95-glyph TrueType atlas and rendered both through Mesa Zink/RADV on Liverpool. The STB worker returned511 after355 checks, three acknowledged flips, successful allocation/packing cleanup and guarded pixel comparisons. Earlier native and Java windows retained their five flips each. The exception block was empty. OpenAL submitted72 PCM blocks/18,432 frames, including71 nonzero blocks, then closed its port and joined its workers. JVM destruction returned0. No native fault was recorded.

The user separately reported “Text and tone; returned home”. The untouched formal collector confirms pixels, nonzero audio output and cleanup; [the human observation](../artifacts/audio-font-user-confirmed-gpu-1.23.json) records audibility and normal return. These are package/run associations rather than hardware or installed-executable attestation.

The1.23 package adds the omitted, public OpenJDK-generated BSD security configuration. PC checks reproduced the missing-file failure with both the JDK SHA provider and the unchanged STB worker, and verified recovery with that configuration. The original1.22 console exception was not captured, so its exact exception remains historically unverified. Frozen1.23 candidate and delivery reports retain their original pre-test scope.

Physical keyboard/mouse input through Java and gamepad recognition remain the separately tested Diagnostics1.38 milestone. Integrating that backend with the GPU lifecycle is next. No Minecraft startup, world/save/reload, JIT, performance or shader-pack claim is made; Native Play stays locked.
