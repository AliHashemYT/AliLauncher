# GPU1.42: source ZIP filesystem provider

This candidate preserves Minecraft1.20.1/Fabric as the eventual target. It
does not launch Minecraft. It adds the missing JAR filesystem provider observed
in the cached official client host-entry experiment. The previous1.41 combined
workload is retained, with a separate32-assertion ZIP-provider workload after
AudioFormat and before VM destruction. No extra physical input exercise or
remote console control is part of this test.

The source component is native/zipfs-source-v1/build.py. It compiles14
unchanged pinned OpenJDK17 Java files into37 classes, including the module
descriptor. Its host reference exercises the source-built implementation,
not a replacement ZIP algorithm. Public OpenJDK source bundles and their
GPLv2+Classpath notices remain included; no proprietary SDK is required.

native/zipfs-image-v1/build-v2.py adds jdk.zipfs to the platform loader,
preserving the existing six bootstrap modules. Of the three generated loader
classes, only ModuleLoaderMap$Modules changes. The audit preserves9357 old
resources, checks37 added ZIP resources and2 jlink metadata classes, and
compares two independently linked images. Three deliberately invalid variants
are rejected. The image is34453886 bytes, SHA256
19b1f1986ca1472a96fbc1e03959e6f9aa5878ebe3dae54f8887e2113b0b9051.

native/zipfs-image-v1/build-vm.py preserves509 of510 target VM members and
changes the exact image-size constant in one member. This is HotSpot Zero;
JIT compilation is not enabled. The native registry remains4417 mappings.

The actual JNI wrapper has four host cases:32 checks, wrong count31, thrown
exception and missing class. Local frames close, repeated invocation is
rejected and exception messages are excluded. The automatic target fixture
checks provider discovery, module/platform-loader identity and two ZIP create,
write, UTF8, directory, normalization, reopen and close cycles. Test archives
stay in the application temporary directory and are removed on completion.

The current session builder is native/zipfs-diagnostics-v142/build-session.py.
Packaging and collection are in native/gpu/window-delivery-v142:

    python native/gpu/window-delivery-v142/package.py
    python native/gpu/window-delivery-v142/stage-zipfs-v1.py --upload --host 192.168.1.18 --port 2121
    python native/gpu/window-delivery-v142/record.py --host 192.168.1.18 --port 2121 --run ACTUAL_RUN --normal-exit-confirmed

The full stage must hash the actual historical closure; the standalone ZIP
image and metadata-only preflights explicitly do not establish that broader
scope. Its package, extraction, schema, executable call order, frozen input
copies and full FTP readback must pass before manual installation is requested.
Original completed sources, reports and frozen copies remain immutable.

PC checks do not prove target ZIP-provider behavior. A successful hardware
receipt must bind the exact package/build/run, require every previous result
and javaZipfs code0/result32, balanced JNI frames, VM destruction, joined worker
and normal shell exit. Native Play, game worlds, shaders, JIT, performance,
DNS/TLS/entropy and full-stack reproducible/public binary release remain
unverified. The older module preparation notes remain accurate for their
standalone scope: docs/java-zipfs-vm-and-jni-v1.md.
