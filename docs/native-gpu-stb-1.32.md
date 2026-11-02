# GPU1.32: actual Minecraft support-library integration

Accepted baseline: GPU1.31, run1753927, with its original collector rejection
retained and independently corrected bound-only replay. This candidate adds
13 official support JARs and35 assertions after the unchanged41 assertions.
Six groups cover DFU codecs, ICU text, Authlib profile values, in-memory
compression, embedded Netty codec channels, and CLI/URI utilities. No network,
login, ownership, archive extraction, game entry or Fabric execution is tested.

Java17Zero,510 VM members,4347 JNI bindings, the source-built four-module image,
native Zink/RADV GPU, font/image, polling and audio/destruction remain. Heap is
32MiB; Netty diagnostics explicitly disable unsafe/direct buffer preference.
The JVM invocation order and final ELF pointers are independently inspected.
The corrected STB leaf and outer trace framing both use65536-line bounds within
the unchanged2MiB byte cap. Incomplete/malformed evidence still fails closed.

PC evidence is not console success. Package/run UUID, full-file SHA256, raw
logs and cleanup checks must bind a successful hardware result. Private test
fixtures preserve embedded notices; unresolved licensing and historical source
provenance remain explicit. No public binary redistribution clearance, clean
whole-source reproducibility, gameplay, JIT, shader or performance claim.
No remote control and no repeated physical input exercise.
