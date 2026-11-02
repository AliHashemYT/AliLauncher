# Minecraft socket startup repair: GPU1.58 delivery

Uploaded and fully readback-verified at `/data/pkg/PS4-Java-GPU-Probe-1.58.pkg`, endpoint192.168.1.18:2121.

PKG 630587392 bytes; SHA256 `596904026f50e61bd3141721ab2765731dd2958ac893f02e0a9824d46c09c2e2`; build `52c49a44-8055-4537-87f3-6db8adc67fff`.

[Implementation and regression scope](native-minecraft-socket-1.58-build.md).157 now runs original Minecraft Main and datafixer initialization, but its missing Net.available native crashes Java during TLS cleanup.158 adds that real native binding and35 Socket/SSLSocket assertions before repeating full original game startup. All510 VM members, the module image and old63 Java payloads are unchanged.

An additional host reference reproduces the exact empty-trust precursor recorded in157 class logs. Standard SSLSocket rejects it as SSLException and closes its peer, allowing ordinary caller error handling. No production trust anchor or verification bypass is added. This remains a host reference; external HTTPS/auth are not established.

Install158 and launch PS4 Java GPU Probe once, then let the automatic run finish, allowing up to15 minutes. Keyboard/mouse remain connected; no input exercise. Report actual title visibility separately from home/crash outcome. Leave FTP enabled. On crash leave its error screen without opening an older probe. No remote control, firmware/account/system-DNS changes.

Receiver: native/gpu/window-delivery-v158/record.py. Set positive user flags only after actual confirmation. A normal home return alone is not a title or normal Minecraft exit result. Native Play/world/performance/JIT/Fabric remain unverified.
