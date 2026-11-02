# GPU/OpenAL/STB runtime 1.22

Run `python native/gpu/stb-runtime-v122/build.py`, then
`python native/gpu/stb-runtime-v122/test.py` from the workspace root.

This builder derives from the **actual audio runtime referenced by GPU 1.21**.
It preserves all 4,057 mappings and adds 215 generated STB JNI exports plus its
JNI 1.8 OnLoad alias. The 4,273-entry table uses an 8,192-entry registry. Only
the private JVM archive's registry member changes; 503 members stay identical.
The STB archive, generated implementations and namespaced allocators are the
existing source-pinned LWJGL 3.3.1 build.

The report includes the actual old/new core JARs, per-entry SHA comparison,
STB API JAR, upstream/license provenance and a verified complete input closure.
Only `org/lwjgl/system/Library.class` changes in the core JAR. All other baseline
entries, including upstream resources/notices, are byte-identical. The STB API
JAR retains its upstream notices and raw Orbis built-in library route.

The full strict-link ELF preserves GPU 1.21's bootstrap and is a link check,
not a 1.22 package or STB worker. The integrating builder must replace the
baseline JVM archive/table object with the reported ones, add nativeStbArchive,
replace **every** core-JAR identity/preflight with coreJar, and add stbJar to the
classpath/package. New worker invocation and package/receipt checks are separate.
No FTP operation, physical-input retest, hardware, font, or gameplay result is
claimed. Outputs are private and existing 1.21/history files remain untouched.
