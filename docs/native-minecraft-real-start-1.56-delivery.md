# Full Minecraft1.20.1 demo startup: GPU1.56 delivery

Uploaded and verified by full FTP readback at `/data/pkg/PS4-Java-GPU-Probe-1.56.pkg`, endpoint192.168.1.18:2121.

PKG 626262016 bytes, SHA256 `ad53ec88ff9e3c71d6d3aa95fcfe8168f475bce2999270857f4c4120e3832653`; build `ae429f3d-abe7-4dc2-8026-819f4322e478`.

See [build scope](native-minecraft-direct-1.56-build.md). This is a complete actual-game startup candidate, not a console title result. GPU154 remains the accepted411-assertion baseline.155 stays held and was not uploaded.

Manual test: install156 and launch PS4 Java GPU Probe once. Keep keyboard/mouse connected; no input exercise. Let the automatic run finish, allowing up to15 minutes. The real demo title should remain visible briefly and then exit automatically. Report the actual screen and return/crash result. Leave FTP enabled; if it crashes, leave the error screen without opening an older probe. Firmware/accounts/system DNS remain unchanged; no remote control.

Read `native/gpu/window-delivery-v156/record.py` after the run. Do not pass --user-saw-title or --normal-exit-confirmed without the corresponding actual user report. A returned-home result does not establish title/gameplay. The JNI exit record deliberately does not claim worker join or DestroyJavaVM. Native Play, world loading, JIT, performance, Fabric and controller-mod gameplay remain unverified.
