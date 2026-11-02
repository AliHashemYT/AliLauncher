# ZIP filesystem VM and JNI preparation

This is PC preparation for a future console candidate. It is separate from
GPU 1.41, which contains the AudioFormat subset and the six-module image.
No PS4 ZIP-provider execution or Minecraft startup is established here.

The actual cached Minecraft 1.20.1 client reaches a missing JAR-filesystem
provider on a restricted host launch. See
[the entry experiment](minecraft-main-host-entry-and-zipfs-v1.md).
The pinned OpenJDK source implementation is compiled unchanged in
[the source component report](../artifacts/java-zipfs-source-v1.json).
The [image audit](java-zipfs-image-v2.md) preserves the six existing bootstrap
modules and puts the added `jdk.zipfs` module in the platform loader, following
the pinned upstream loader policy. This preserves Minecraft 1.20.1 as the target.

`native/zipfs-image-v1/build-vm.py` completed
[the exact-image VM build](../artifacts/hotspot-zipfs-vm-v1.json).
Of 510 actual target members, 509 are preserved. The single member change is
the image-size gate, now 34,453,886 bytes. Its strict link uses the current
1.41 native registry and GPU/input/audio stack. The report's inherited
feature-build registry counts describe an older component; the actual combined
1.41 session has 4,417 mappings. This is still HotSpot Zero, with no JIT.

`native/zipfs-source-v1/test-session.py` completed
[the actual JNI wrapper reference](../artifacts/zipfs-java-session-reference-v1.json).
Its four host cases exercise the 32-check Java fixture, a wrong return value
of 31, a thrown exception and a missing class. Local JNI frames close, repeat
invocations are rejected, and exception messages are excluded from reports.
It executes the actual source-built Java classes on the host, with the module
explicitly enabled and test files confined to a temporary build directory.

The future combined console session must add the ZIP fixture JAR and new image,
use the matching VM archive, retain the previous workloads, and record a separate
`javaZipfs` result. Its collector must reject malformed, missing, partial and
wrong-count results and bind the result to the exact package and run. Full
staging must verify the historical source closure: the standalone ZIP image
component explicitly does not claim that broader revalidation. No installation
or additional physical input exercise is requested by this preparation.
