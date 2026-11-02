# GPU1.28 candidate

The accepted combined console baseline remains GPU1.25 run2104232. GPU1.27
failed in VM initialization because the generated module loader map assigned
java.management to the application loader, which cannot define java.* packages.
The1.28 candidate corrects the source-built module map and binds the new image
SHA and size to both native preflight and the internal VM image-size gate.

The exact479 management classes and19-check management/JNI fixture are retained.
The other508 enabled VM members are reused by hash; the image-size gate is the
only recompiled VM member. The management/services profile, real JMM interface,
disabled optional attach transport and unsupported thread CPU timing remain.
GPU, input polling, image/font and audio fixtures follow the management test.
No physical keyboard/mouse exercise is requested.

A per-build class-load log supplies optional bounded diagnostic evidence. It
does not replace the strict run-bound trace/summary/fault/driver receipt, and
does not prove successful startup by itself. Fresh ELF, lifecycle, TLS, import,
routing, receiver and package extraction checks bind the actual new candidate.

PC checks are not a console result. Native Java management startup and the full
GPU/input/audio/destruction session require a new hardware run. Minecraft,
Fabric gameplay, performance, JIT and shader packs remain unverified; Native
Play stays locked. Existing source-provenance limitations remain explicit.
