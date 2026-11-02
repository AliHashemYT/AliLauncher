# C1 1.68: expanded functionality verified on base PS4, firmware 11.00

Run `1722488`, build `165da5a4-0415-4061-8f22-849ac3717243`, package SHA-256 `85db738b619dbf6dd6d93b255831e4e1b291e5374f7e4814542b089d35ae708c`.

The strict receiver accepted all seven phases with no evidence errors: 15 actual C1 methods, 1,069 checks (925 after C1 compilation), numeric conversions, nine exception cases, object/reference operations, native calls, actual young and full GC, an old-to-young barrier tested without full-GC masking, compiled workers across GC and correct native thread identities. The VM was destroyed cleanly and the application returned home. The native BSD divide-exception fix is exercised successfully.

Five rounds of the identical 65,536-iteration loop took **2.064562 ms C1** and **40.562089 ms interpreted** in the same x86 VM: **19.65 times for this workload**. It is not a Minecraft speedup. VM creation took 1.408894 seconds, expanded validation 0.331471 seconds, and destruction 0.000585 seconds.

This evidence covers the 64 MiB heap, 16 MiB code cache and filtered methods used by this test. It does not certify unrestricted compilation, the game's 1 GiB heap, Minecraft loading, world generation, FPS, C2 or the compiled polling-page fault branch. The next integration must measure those separately and retain the original working Zero game build.

Machine-readable outcome: `artifacts/c1-console-1.68-success-v1.json`. Original receipt and raw logs: `D:/PS4-Java-Builds/c1-console-1.68/run-20261022T032953593943Z/receipt.json`. No console remote control was used.
