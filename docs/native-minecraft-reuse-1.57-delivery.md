# Minecraft GC startup repair: GPU1.57 delivery

Uploaded and fully readback-verified at `/data/pkg/PS4-Java-GPU-Probe-1.57.pkg`, endpoint192.168.1.18:2121.

PKG 628359168 bytes; SHA256 `de085e49a991e77e786b7e851979cd98d9e9372f82e877902fb46a5dbd4e8771`; build `8d169f0c-d557-4473-b973-6c39d99cf7ea`.

[Crash, implementation and test scope](native-minecraft-reuse-1.57-build.md).156 crashed before Java during a16KB card-table commit.157 fixes the reproduced virtual-page reuse ownership defect and adds bounded failure snapshots. All510 VM members and63 Java payloads are unchanged. This is not a PS4 title result.

Install157 and launch PS4 Java GPU Probe once, then let the automatic test finish, allowing up to15 minutes. Keep keyboard/mouse connected; no input exercise. Report whether the actual Minecraft title appeared, and return/crash outcome. Leave FTP enabled and, on crash, leave that error screen without opening an older probe. No firmware/account/system-DNS changes or remote control.

Use native/gpu/window-delivery-v157/record.py to retrieve the new run. Do not set positive user-outcome flags without actual confirmation. A returned-home outcome alone is not title evidence. Native Play/world/performance/JIT/Fabric remain unverified.
