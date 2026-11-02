# OrbisCraft 2.04 candidate

Final native build v9. Targets physical 2.03 saved-chunk mapping overhead, byte-at-a-time diagnostic logging and render-thread blocking mesh updates. Adds bounded mapping caches, safe batched token-redacted output, two automatic Sodium mesh workers and deferred ordinary nearby updates while retaining explicit immediate barriers. No terrain/save/heap/distance/resolution changes.

Read H:/JAVA PS4/docs/native-launcher-2.04.md. One 62-minute 2.03 session exited normally with zero GPU allocation failures; block micro-freezes remain user-reported without individual action timestamps. Bounded block/chunk/frame correlation and three isolated readback-verified benchmark copies support a controlled test. Genuine FO49/Controlify, active-controller FPS/DS4 repair, driver, C1, audio, network, worlds and rescue are preserved. Physical 2.04 gains remain pending.
