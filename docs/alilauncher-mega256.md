# AliLauncher Mega Dev 2.56

AliLauncher — created and maintained by AliHashemYT.

## Physical evidence from 2.55

Minecraft 26.3 run j25-2886181163 finished resource loading and started the accessibility onboarding screen. Minecraft's render thread failed inside FormattedBidiReorder, reached through ClientLanguage.getVisualOrder. ICU tried to resolve java.awt.font.TextAttribute, which the target runtime image lacked. This was the exception behind the return to AliLauncher with code -1. The title screen was not verified.

C2 run 1795289554939824 bound the static module-image reader, opened the runtime image and read its VM options. The run stopped during configured option processing. Its per-run GC log existed and was empty. The fatal signal file contained no fault address. A standalone compiler test cannot establish game stability.

## Repairs and coverage

The 26.3 image now contains the genuine pinned OpenJDK 25 bidirectional-text and numeric-shaping classes, their shared-access implementation, and the JavaBeans dependencies used by shipped libraries. The host regression uses the game's ClientLanguage text layout with left-to-right and right-to-left input, exercises ICU numeric shaping and fires an indexed JavaBeans property event. The target image is extracted and its compiled desktop implementation classes are compared byte for byte. Package validation scans references in the supplied ICU, Commons Compress, Commons Lang, Log4j Core and Authlib JARs against the extracted image. The scope is the headless client text and bean APIs. Desktop GUI operation, physical rendering and gameplay require other evidence.

The embedded C2 runtime inherited adapters for raw 120-byte kernel stat records. Its linked POSIX provider already translates successful stat and fstat calls to the 128-byte OpenOrbis header layout. The 2.55 executable shows the path adapter reserving 120 bytes adjacent to its saved RBX, while the provider writes through offset 127. This also misinterprets fields when it converts the record again. The VM's file-logging path checks an existing file using this adapter. This is a verified binary incompatibility and a strong diagnosis for this run. The precise fault instruction was not recorded.

Both HotSpot translation units that use these adapters now pass the SDK structure directly to the corresponding POSIX routine. Compile-time checks cover record size, file size offset and birth-time offset. The build disassembles the linked path adapter to verify direct delegation. Existing C2 compiler, Parallel GC and heap options are retained. Startup records each option's ordinal and the start of final validation, without recording argument values.

## Physical test

Install 2.56 as an AliLauncher upgrade. First start Minecraft 26.3 Vanilla. If the accessibility screen opens, continue to the actual title and quit normally. Then start Vanilla 1.20.1 - C2 Parallel GC. For this test the title and normal Quit Game are sufficient. Leave a freeze or PS4 error visible with FTP enabled. World loading and performance benchmarking can follow once startup passes.

Rollback package: /data/pkg/AliLauncher-Mega-Dev-2.55.pkg. Private development candidate using the retained build environment.
