# GPU1.35: investigate the1.34 logging initialization regression

GPU1.34 returned home but failed logging before its new NIO fixture executed.
This build preserves its VM/image/native implementations and Java JARs. It adds
first-init/exception diagnostics and attempts NIO after EPROTO while restoring
the earlier failure. It is an investigation build, not a claimed repair.
The1.33 accepted baseline,1.34 rejection,15+25 source BSD-provider host checks,
first-failure host reference and5 real-failure rejection checks are retained.
See `docs/nio-regression-1.34-1.35.md`.

The intended full-success gate preserves the accepted1.33 console baseline: all76
official dependency assertions, timezone data, GPU windows/image/font, input
polling and audio. It adds24 filesystem/channel/thread native bindings and an
automatic35-check Java fixture after audio, before DestroyJavaVM. The510-member
HotSpot archive/image remain unchanged; the native lookup table now has4,371
entries. Three exact source security-policy files and one probe JAR are added.

The new gates require the actual native/JNI host references, malformed-output
rejection, all compiled mappings/relocations, source diffs, exact51-file runtime
inventory, source closure/frozen copies, extraction/SFO checks and FTP readback.
These checks do not establish PS4 success. The typed console receiver must
additionally observe mask7/counts7,20,8 and all previous genuine lifecycle gates.

The user installs and runs manually; no remote control or repeated physical
keyboard/mouse exercise. Fixed AES vectors do not establish secure entropy.
Native Play stays locked pending actual game/world integration. JIT, DNS/
sockets/TLS, authentication, Fabric and performance remain open. Private fixture
notice and historical source-reproducibility limits remain. See
`docs/nio-filesystem-stream-1.35.md` for component details and reproduction.
